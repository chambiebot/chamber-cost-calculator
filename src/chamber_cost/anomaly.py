"""Cost anomaly detector — flag jobs with unusual cost patterns."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional

from .tracker import GPUHourTracker, TrackedJob


@dataclass
class Anomaly:
    """A detected cost anomaly."""
    job_id: str
    job_name: str
    team: str
    anomaly_type: str          # overrun | underrun | cost_spike | duration_spike
    severity: str              # low | medium | high
    description: str
    expected_value: float
    actual_value: float
    deviation_pct: float       # how far off (positive = over)

    def to_dict(self) -> Dict:
        return {
            "job_id": self.job_id,
            "job_name": self.job_name,
            "team": self.team,
            "anomaly_type": self.anomaly_type,
            "severity": self.severity,
            "description": self.description,
            "expected_value": round(self.expected_value, 2),
            "actual_value": round(self.actual_value, 2),
            "deviation_pct": round(self.deviation_pct, 1),
        }


class CostAnomalyDetector:
    """Detect anomalies in GPU job costs and durations.

    Thresholds (percentage deviation from estimate):
        low:    > 20%
        medium: > 50%
        high:   > 100%
    """

    THRESHOLD_LOW = 20.0
    THRESHOLD_MEDIUM = 50.0
    THRESHOLD_HIGH = 100.0

    def __init__(self, tracker: Optional[GPUHourTracker] = None):
        self.tracker = tracker or GPUHourTracker()

    def _severity(self, deviation_pct: float) -> Optional[str]:
        abs_dev = abs(deviation_pct)
        if abs_dev >= self.THRESHOLD_HIGH:
            return "high"
        if abs_dev >= self.THRESHOLD_MEDIUM:
            return "medium"
        if abs_dev >= self.THRESHOLD_LOW:
            return "low"
        return None

    def detect(
        self,
        team: Optional[str] = None,
        min_severity: str = "low",
    ) -> List[Anomaly]:
        """Scan completed jobs for anomalies.

        Args:
            team: Filter to a specific team (None = all).
            min_severity: Minimum severity to include (low | medium | high).
        """
        severity_order = {"low": 0, "medium": 1, "high": 2}
        min_sev_rank = severity_order.get(min_severity, 0)

        completed = self.tracker.list_jobs(team=team, status="completed")
        anomalies: List[Anomaly] = []

        for job in completed:
            anomalies.extend(self._check_job(job))

        # Filter by minimum severity
        anomalies = [a for a in anomalies if severity_order.get(a.severity, 0) >= min_sev_rank]

        # Sort by severity descending, then deviation
        anomalies.sort(
            key=lambda a: (-severity_order.get(a.severity, 0), -abs(a.deviation_pct)),
        )
        return anomalies

    def detect_from_jobs(self, jobs: List[TrackedJob], min_severity: str = "low") -> List[Anomaly]:
        """Detect anomalies from an explicit list of TrackedJob objects."""
        severity_order = {"low": 0, "medium": 1, "high": 2}
        min_sev_rank = severity_order.get(min_severity, 0)

        anomalies: List[Anomaly] = []
        for job in jobs:
            if job.status == "completed":
                anomalies.extend(self._check_job(job))

        anomalies = [a for a in anomalies if severity_order.get(a.severity, 0) >= min_sev_rank]
        anomalies.sort(
            key=lambda a: (-severity_order.get(a.severity, 0), -abs(a.deviation_pct)),
        )
        return anomalies

    def _check_job(self, job: TrackedJob) -> List[Anomaly]:
        """Check a single completed job for anomalies."""
        anomalies: List[Anomaly] = []

        # Duration anomaly
        if job.estimated_gpu_hours > 0 and job.actual_gpu_hours is not None:
            dev_pct = ((job.actual_gpu_hours - job.estimated_gpu_hours) / job.estimated_gpu_hours) * 100
            sev = self._severity(dev_pct)
            if sev:
                atype = "duration_spike" if dev_pct > 0 else "underrun"
                anomalies.append(Anomaly(
                    job_id=job.job_id,
                    job_name=job.job_name,
                    team=job.team,
                    anomaly_type=atype,
                    severity=sev,
                    description=(
                        f"GPU hours {'exceeded' if dev_pct > 0 else 'below'} estimate by "
                        f"{abs(dev_pct):.1f}% ({job.actual_gpu_hours:.1f}h vs "
                        f"{job.estimated_gpu_hours:.1f}h estimated)"
                    ),
                    expected_value=job.estimated_gpu_hours,
                    actual_value=job.actual_gpu_hours,
                    deviation_pct=round(dev_pct, 1),
                ))

        # Cost anomaly
        if job.estimated_cost > 0 and job.actual_cost is not None:
            dev_pct = ((job.actual_cost - job.estimated_cost) / job.estimated_cost) * 100
            sev = self._severity(dev_pct)
            if sev:
                atype = "cost_spike" if dev_pct > 0 else "underrun"
                anomalies.append(Anomaly(
                    job_id=job.job_id,
                    job_name=job.job_name,
                    team=job.team,
                    anomaly_type=atype,
                    severity=sev,
                    description=(
                        f"Cost {'exceeded' if dev_pct > 0 else 'below'} estimate by "
                        f"{abs(dev_pct):.1f}% (${job.actual_cost:,.2f} vs "
                        f"${job.estimated_cost:,.2f} estimated)"
                    ),
                    expected_value=job.estimated_cost,
                    actual_value=job.actual_cost,
                    deviation_pct=round(dev_pct, 1),
                ))

        return anomalies

    def summary(self, team: Optional[str] = None) -> Dict:
        """Anomaly summary counts by severity."""
        all_anomalies = self.detect(team=team, min_severity="low")
        return {
            "total_anomalies": len(all_anomalies),
            "high": sum(1 for a in all_anomalies if a.severity == "high"),
            "medium": sum(1 for a in all_anomalies if a.severity == "medium"),
            "low": sum(1 for a in all_anomalies if a.severity == "low"),
            "anomalies": [a.to_dict() for a in all_anomalies],
        }
