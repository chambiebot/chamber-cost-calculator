"""Savings leaderboard — rank teams by savings achieved."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .tracker import GPUHourTracker, TrackedJob


@dataclass
class TeamRanking:
    """A single team's ranking on the leaderboard."""
    rank: int
    team: str
    total_estimated_cost: float
    total_actual_cost: float
    total_savings: float          # estimated - actual (positive = saved money)
    savings_pct: float            # savings / estimated * 100
    completed_jobs: int
    avg_savings_per_job: float

    def to_dict(self) -> Dict:
        return {
            "rank": self.rank,
            "team": self.team,
            "total_estimated_cost": round(self.total_estimated_cost, 2),
            "total_actual_cost": round(self.total_actual_cost, 2),
            "total_savings": round(self.total_savings, 2),
            "savings_pct": round(self.savings_pct, 1),
            "completed_jobs": self.completed_jobs,
            "avg_savings_per_job": round(self.avg_savings_per_job, 2),
        }


class SavingsLeaderboard:
    """Rank teams by total savings (estimated cost minus actual cost)."""

    def __init__(self, tracker: Optional[GPUHourTracker] = None):
        self.tracker = tracker or GPUHourTracker()

    def rankings(self, top_n: Optional[int] = None) -> List[TeamRanking]:
        """Compute team rankings sorted by total savings descending.

        Args:
            top_n: Limit to top N teams (None = all).
        """
        # Group completed jobs by team
        teams: Dict[str, List[TrackedJob]] = {}
        for job in self.tracker.list_jobs(status="completed"):
            teams.setdefault(job.team, []).append(job)

        rankings: List[TeamRanking] = []
        for team_name, jobs in teams.items():
            total_est = sum(j.estimated_cost for j in jobs)
            total_act = sum(j.actual_cost for j in jobs)
            total_savings = total_est - total_act
            savings_pct = (total_savings / total_est * 100) if total_est > 0 else 0.0
            avg_savings = total_savings / len(jobs) if jobs else 0.0

            rankings.append(TeamRanking(
                rank=0,  # set below
                team=team_name,
                total_estimated_cost=total_est,
                total_actual_cost=total_act,
                total_savings=total_savings,
                savings_pct=savings_pct,
                completed_jobs=len(jobs),
                avg_savings_per_job=avg_savings,
            ))

        # Sort by total savings descending
        rankings.sort(key=lambda r: r.total_savings, reverse=True)

        # Assign ranks
        for i, r in enumerate(rankings, 1):
            r.rank = i

        if top_n is not None:
            rankings = rankings[:top_n]

        return rankings

    def to_dict(self, top_n: Optional[int] = None) -> Dict:
        """Return leaderboard as a serialisable dict."""
        ranks = self.rankings(top_n=top_n)
        total_savings_all = sum(r.total_savings for r in ranks)
        return {
            "leaderboard": [r.to_dict() for r in ranks],
            "total_teams": len(ranks),
            "total_savings_all_teams": round(total_savings_all, 2),
        }
