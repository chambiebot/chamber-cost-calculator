"""Batch job estimation — paste a list of jobs, get total cost."""

from __future__ import annotations

import csv
import json
from io import StringIO
from typing import Dict, List, Optional

from .calculator import CostCalculator, CostBreakdown, Provider, GPUType, PricingModel


def _normalise_key(key: str) -> str:
    """Normalise a column/key name to snake_case."""
    return key.strip().lower().replace(" ", "_").replace("-", "_")


def parse_jobs_text(text: str) -> List[Dict]:
    """Parse a pasted block of jobs (JSON array or CSV) into job dicts.

    Accepted formats:
    * JSON array of objects
    * CSV with header row (provider,gpu_type,num_gpus,duration_hours[,pricing_model])

    Returns a list of normalised job dicts ready for ``CostCalculator.estimate_multi_job``.
    """
    stripped = text.strip()

    # Try JSON first
    if stripped.startswith("["):
        raw = json.loads(stripped)
        return [{_normalise_key(k): v for k, v in job.items()} for job in raw]

    # Fall back to CSV
    reader = csv.DictReader(StringIO(stripped))
    jobs: List[Dict] = []
    for row in reader:
        normalised = {_normalise_key(k): v for k, v in row.items()}
        # Coerce numeric fields
        if "num_gpus" in normalised:
            normalised["num_gpus"] = int(normalised["num_gpus"])
        if "duration_hours" in normalised:
            normalised["duration_hours"] = float(normalised["duration_hours"])
        jobs.append(normalised)
    return jobs


class BatchEstimator:
    """Estimate costs for a batch of training jobs."""

    def __init__(self, calculator: Optional[CostCalculator] = None):
        self.calculator = calculator or CostCalculator()

    def estimate(self, jobs: List[Dict]) -> Dict:
        """Estimate total cost for a list of job dicts.

        Each job dict must contain: provider, gpu_type, num_gpus, duration_hours.
        Optional: pricing_model (defaults to on_demand), job_name.
        """
        return self.calculator.estimate_multi_job(jobs)

    def estimate_from_text(self, text: str) -> Dict:
        """Parse a text block (JSON or CSV) and estimate total cost."""
        jobs = parse_jobs_text(text)
        return self.estimate(jobs)

    def estimate_with_comparison(self, jobs: List[Dict]) -> Dict:
        """Estimate cost and include per-job cheapest-provider comparison.

        For each job, computes the submitted cost *and* the cheapest
        alternative across all providers/pricing models.
        """
        result = self.estimate(jobs)
        savings_opportunities: List[Dict] = []

        for i, job in enumerate(jobs):
            gpu_type = GPUType(job["gpu_type"])
            num_gpus = job["num_gpus"]
            duration_hours = job["duration_hours"]

            comparison = self.calculator.compare_all(
                gpu_type=gpu_type,
                num_gpus=num_gpus,
                duration_hours=duration_hours,
            )
            cheapest = comparison.get_cheapest()
            submitted_cost = result["jobs"][i]["total_cost"]

            savings_opportunities.append({
                "job_index": i,
                "job_name": job.get("job_name", f"job-{i}"),
                "submitted_cost": submitted_cost,
                "cheapest_provider": cheapest.provider if cheapest else None,
                "cheapest_pricing": cheapest.pricing_model if cheapest else None,
                "cheapest_cost": round(cheapest.total_cost, 2) if cheapest else None,
                "potential_savings": round(submitted_cost - cheapest.total_cost, 2) if cheapest else 0.0,
            })

        total_potential_savings = sum(s["potential_savings"] for s in savings_opportunities)
        result["savings_opportunities"] = savings_opportunities
        result["total_potential_savings"] = round(total_potential_savings, 2)
        return result
