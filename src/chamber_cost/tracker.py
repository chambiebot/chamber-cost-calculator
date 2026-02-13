"""GPU hour tracker — track actual vs estimated hours and costs."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class TrackedJob:
    """A single tracked GPU job."""
    job_id: str
    job_name: str
    team: str

    # Estimate
    estimated_gpu_hours: float
    estimated_cost: float

    # Actuals (filled in when job completes)
    actual_gpu_hours: Optional[float] = None
    actual_cost: Optional[float] = None

    # Metadata
    gpu_type: str = ""
    provider: str = ""
    num_gpus: int = 0
    status: str = "pending"  # pending | running | completed
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None

    @property
    def hours_variance(self) -> Optional[float]:
        """Actual - estimated hours (positive = over-estimate)."""
        if self.actual_gpu_hours is None:
            return None
        return self.actual_gpu_hours - self.estimated_gpu_hours

    @property
    def cost_variance(self) -> Optional[float]:
        """Actual - estimated cost (positive = over-estimate)."""
        if self.actual_cost is None:
            return None
        return self.actual_cost - self.estimated_cost

    @property
    def hours_accuracy_pct(self) -> Optional[float]:
        """How accurate the estimate was as a percentage (100 = perfect)."""
        if self.actual_gpu_hours is None or self.estimated_gpu_hours == 0:
            return None
        return round((self.actual_gpu_hours / self.estimated_gpu_hours) * 100, 1)

    def to_dict(self) -> Dict:
        d = asdict(self)
        d["hours_variance"] = self.hours_variance
        d["cost_variance"] = self.cost_variance
        d["hours_accuracy_pct"] = self.hours_accuracy_pct
        return d


class GPUHourTracker:
    """Track actual vs estimated GPU hours across jobs and teams."""

    def __init__(self, store_path: Optional[str] = None):
        self._jobs: Dict[str, TrackedJob] = {}
        self._store_path = Path(store_path) if store_path else None
        if self._store_path and self._store_path.exists() and self._store_path.stat().st_size > 0:
            self._load()

    # ── CRUD ──────────────────────────────────────────────────────────

    def add_job(
        self,
        job_id: str,
        job_name: str,
        team: str,
        estimated_gpu_hours: float,
        estimated_cost: float,
        gpu_type: str = "",
        provider: str = "",
        num_gpus: int = 0,
    ) -> TrackedJob:
        """Register a new job with its estimate."""
        job = TrackedJob(
            job_id=job_id,
            job_name=job_name,
            team=team,
            estimated_gpu_hours=estimated_gpu_hours,
            estimated_cost=estimated_cost,
            gpu_type=gpu_type,
            provider=provider,
            num_gpus=num_gpus,
            status="pending",
        )
        self._jobs[job_id] = job
        self._save()
        return job

    def start_job(self, job_id: str) -> TrackedJob:
        """Mark a job as running."""
        job = self._get(job_id)
        job.status = "running"
        self._save()
        return job

    def complete_job(
        self,
        job_id: str,
        actual_gpu_hours: float,
        actual_cost: float,
    ) -> TrackedJob:
        """Record actual GPU hours and cost when a job completes."""
        job = self._get(job_id)
        job.actual_gpu_hours = actual_gpu_hours
        job.actual_cost = actual_cost
        job.status = "completed"
        job.completed_at = time.time()
        self._save()
        return job

    def get_job(self, job_id: str) -> TrackedJob:
        return self._get(job_id)

    def list_jobs(self, team: Optional[str] = None, status: Optional[str] = None) -> List[TrackedJob]:
        jobs = list(self._jobs.values())
        if team:
            jobs = [j for j in jobs if j.team == team]
        if status:
            jobs = [j for j in jobs if j.status == status]
        return jobs

    # ── Analytics ─────────────────────────────────────────────────────

    def summary(self, team: Optional[str] = None) -> Dict:
        """Summary statistics for completed jobs."""
        completed = self.list_jobs(team=team, status="completed")
        if not completed:
            return {
                "total_jobs": 0,
                "total_estimated_hours": 0.0,
                "total_actual_hours": 0.0,
                "total_estimated_cost": 0.0,
                "total_actual_cost": 0.0,
                "avg_hours_accuracy_pct": None,
                "total_cost_variance": 0.0,
                "overrun_count": 0,
                "underrun_count": 0,
            }

        total_est_h = sum(j.estimated_gpu_hours for j in completed)
        total_act_h = sum(j.actual_gpu_hours for j in completed)
        total_est_c = sum(j.estimated_cost for j in completed)
        total_act_c = sum(j.actual_cost for j in completed)

        accuracies = [j.hours_accuracy_pct for j in completed if j.hours_accuracy_pct is not None]
        avg_accuracy = round(sum(accuracies) / len(accuracies), 1) if accuracies else None

        overruns = sum(1 for j in completed if j.hours_variance and j.hours_variance > 0)
        underruns = sum(1 for j in completed if j.hours_variance and j.hours_variance < 0)

        return {
            "total_jobs": len(completed),
            "total_estimated_hours": round(total_est_h, 2),
            "total_actual_hours": round(total_act_h, 2),
            "total_estimated_cost": round(total_est_c, 2),
            "total_actual_cost": round(total_act_c, 2),
            "avg_hours_accuracy_pct": avg_accuracy,
            "total_cost_variance": round(total_act_c - total_est_c, 2),
            "overrun_count": overruns,
            "underrun_count": underruns,
        }

    def team_comparison(self) -> List[Dict]:
        """Compare estimation accuracy across teams."""
        teams: Dict[str, List[TrackedJob]] = {}
        for job in self._jobs.values():
            if job.status == "completed":
                teams.setdefault(job.team, []).append(job)

        rows: List[Dict] = []
        for team_name, jobs in sorted(teams.items()):
            accuracies = [j.hours_accuracy_pct for j in jobs if j.hours_accuracy_pct is not None]
            avg_acc = round(sum(accuracies) / len(accuracies), 1) if accuracies else None
            total_var = sum(j.cost_variance for j in jobs if j.cost_variance is not None)
            rows.append({
                "team": team_name,
                "completed_jobs": len(jobs),
                "avg_hours_accuracy_pct": avg_acc,
                "total_cost_variance": round(total_var, 2),
            })
        return rows

    # ── Internal ──────────────────────────────────────────────────────

    def _get(self, job_id: str) -> TrackedJob:
        if job_id not in self._jobs:
            raise KeyError(f"Job not found: {job_id}")
        return self._jobs[job_id]

    def _save(self) -> None:
        if not self._store_path:
            return
        self._store_path.parent.mkdir(parents=True, exist_ok=True)
        data = {jid: j.to_dict() for jid, j in self._jobs.items()}
        self._store_path.write_text(json.dumps(data, indent=2))

    def _load(self) -> None:
        raw = json.loads(self._store_path.read_text())
        for jid, d in raw.items():
            # Strip computed fields before constructing
            d.pop("hours_variance", None)
            d.pop("cost_variance", None)
            d.pop("hours_accuracy_pct", None)
            self._jobs[jid] = TrackedJob(**d)
