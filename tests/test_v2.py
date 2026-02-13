"""Tests for v2 features: batch estimation, GPU hour tracker, anomaly detector, leaderboard."""

import json
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from chamber_cost.batch import BatchEstimator, parse_jobs_text
from chamber_cost.tracker import GPUHourTracker, TrackedJob
from chamber_cost.anomaly import CostAnomalyDetector, Anomaly
from chamber_cost.leaderboard import SavingsLeaderboard, TeamRanking
from chamber_cost.calculator import CostCalculator
from chamber_cost.api import app

client = TestClient(app)


# ── Batch Estimation ─────────────────────────────────────────────────

class TestParseJobsText:
    """Test the text parser for batch jobs."""

    def test_parse_json_array(self):
        text = json.dumps([
            {"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10},
            {"provider": "gcp", "gpu_type": "A100", "num_gpus": 4, "duration_hours": 24},
        ])
        jobs = parse_jobs_text(text)
        assert len(jobs) == 2
        assert jobs[0]["provider"] == "aws"
        assert jobs[1]["num_gpus"] == 4

    def test_parse_csv(self):
        text = "provider,gpu_type,num_gpus,duration_hours\naws,H100,8,10\ngcp,A100,4,24\n"
        jobs = parse_jobs_text(text)
        assert len(jobs) == 2
        assert jobs[0]["provider"] == "aws"
        assert jobs[0]["num_gpus"] == 8
        assert isinstance(jobs[0]["num_gpus"], int)
        assert isinstance(jobs[0]["duration_hours"], float)

    def test_parse_csv_with_pricing_model(self):
        text = "provider,gpu_type,num_gpus,duration_hours,pricing_model\naws,H100,8,10,spot_avg\n"
        jobs = parse_jobs_text(text)
        assert len(jobs) == 1
        assert jobs[0]["pricing_model"] == "spot_avg"

    def test_parse_normalises_keys(self):
        text = json.dumps([{"Provider": "aws", "GPU Type": "H100", "Num-GPUs": 8, "Duration Hours": 5}])
        jobs = parse_jobs_text(text)
        assert "provider" in jobs[0]
        assert "gpu_type" in jobs[0]
        assert "num_gpus" in jobs[0]
        assert "duration_hours" in jobs[0]


class TestBatchEstimator:
    """Test BatchEstimator class."""

    def setup_method(self):
        self.estimator = BatchEstimator()

    def test_estimate_single_job(self):
        jobs = [{"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10}]
        result = self.estimator.estimate(jobs)
        assert result["num_jobs"] == 1
        assert result["total_cost"] > 0

    def test_estimate_multiple_jobs(self):
        jobs = [
            {"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10},
            {"provider": "gcp", "gpu_type": "A100", "num_gpus": 16, "duration_hours": 24},
            {"provider": "azure", "gpu_type": "H200", "num_gpus": 8, "duration_hours": 5},
        ]
        result = self.estimator.estimate(jobs)
        assert result["num_jobs"] == 3
        per_job_total = sum(j["total_cost"] for j in result["jobs"])
        assert abs(result["total_cost"] - round(per_job_total, 2)) < 0.02

    def test_estimate_from_text_json(self):
        text = json.dumps([
            {"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10},
        ])
        result = self.estimator.estimate_from_text(text)
        assert result["num_jobs"] == 1
        assert result["total_cost"] > 0

    def test_estimate_from_text_csv(self):
        text = "provider,gpu_type,num_gpus,duration_hours\naws,H100,8,10\ngcp,A100,4,24\n"
        result = self.estimator.estimate_from_text(text)
        assert result["num_jobs"] == 2

    def test_estimate_with_comparison(self):
        jobs = [
            {"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10},
        ]
        result = self.estimator.estimate_with_comparison(jobs)
        assert "savings_opportunities" in result
        assert "total_potential_savings" in result
        assert len(result["savings_opportunities"]) == 1
        opp = result["savings_opportunities"][0]
        assert "cheapest_provider" in opp
        assert "potential_savings" in opp

    def test_estimate_empty(self):
        result = self.estimator.estimate([])
        assert result["num_jobs"] == 0
        assert result["total_cost"] == 0.0


# ── GPU Hour Tracker ─────────────────────────────────────────────────

class TestGPUHourTracker:
    """Test GPU hour tracking."""

    def setup_method(self):
        self.tracker = GPUHourTracker()

    def test_add_job(self):
        job = self.tracker.add_job(
            job_id="j1", job_name="Train LLM", team="ml-team",
            estimated_gpu_hours=100, estimated_cost=5000,
            gpu_type="H100", provider="aws", num_gpus=8,
        )
        assert job.job_id == "j1"
        assert job.status == "pending"
        assert job.estimated_gpu_hours == 100

    def test_start_job(self):
        self.tracker.add_job("j1", "Test", "team-a", 50, 2500)
        job = self.tracker.start_job("j1")
        assert job.status == "running"

    def test_complete_job(self):
        self.tracker.add_job("j1", "Test", "team-a", 50, 2500)
        self.tracker.start_job("j1")
        job = self.tracker.complete_job("j1", actual_gpu_hours=55, actual_cost=2750)
        assert job.status == "completed"
        assert job.actual_gpu_hours == 55
        assert job.actual_cost == 2750
        assert job.completed_at is not None

    def test_hours_variance(self):
        self.tracker.add_job("j1", "Test", "team-a", 50, 2500)
        job = self.tracker.complete_job("j1", actual_gpu_hours=60, actual_cost=3000)
        assert job.hours_variance == 10
        assert job.cost_variance == 500

    def test_hours_accuracy_pct(self):
        self.tracker.add_job("j1", "Test", "team-a", 100, 5000)
        job = self.tracker.complete_job("j1", actual_gpu_hours=80, actual_cost=4000)
        assert job.hours_accuracy_pct == 80.0

    def test_list_jobs_filter_team(self):
        self.tracker.add_job("j1", "Test1", "team-a", 50, 2500)
        self.tracker.add_job("j2", "Test2", "team-b", 50, 2500)
        team_a = self.tracker.list_jobs(team="team-a")
        assert len(team_a) == 1
        assert team_a[0].team == "team-a"

    def test_list_jobs_filter_status(self):
        self.tracker.add_job("j1", "Test1", "team-a", 50, 2500)
        self.tracker.add_job("j2", "Test2", "team-a", 50, 2500)
        self.tracker.complete_job("j1", 55, 2750)
        completed = self.tracker.list_jobs(status="completed")
        assert len(completed) == 1

    def test_summary_no_jobs(self):
        summary = self.tracker.summary()
        assert summary["total_jobs"] == 0

    def test_summary_with_jobs(self):
        self.tracker.add_job("j1", "Test1", "team-a", 100, 5000)
        self.tracker.add_job("j2", "Test2", "team-a", 200, 10000)
        self.tracker.complete_job("j1", 90, 4500)
        self.tracker.complete_job("j2", 220, 11000)
        summary = self.tracker.summary()
        assert summary["total_jobs"] == 2
        assert summary["total_estimated_hours"] == 300
        assert summary["total_actual_hours"] == 310
        assert summary["overrun_count"] == 1
        assert summary["underrun_count"] == 1

    def test_summary_filter_team(self):
        self.tracker.add_job("j1", "T1", "team-a", 100, 5000)
        self.tracker.add_job("j2", "T2", "team-b", 200, 10000)
        self.tracker.complete_job("j1", 90, 4500)
        self.tracker.complete_job("j2", 220, 11000)
        summary = self.tracker.summary(team="team-a")
        assert summary["total_jobs"] == 1

    def test_team_comparison(self):
        self.tracker.add_job("j1", "T1", "alpha", 100, 5000)
        self.tracker.add_job("j2", "T2", "beta", 200, 10000)
        self.tracker.complete_job("j1", 95, 4750)
        self.tracker.complete_job("j2", 210, 10500)
        rows = self.tracker.team_comparison()
        assert len(rows) == 2
        assert all("team" in r for r in rows)

    def test_get_job_not_found(self):
        with pytest.raises(KeyError):
            self.tracker.get_job("nonexistent")

    def test_to_dict(self):
        self.tracker.add_job("j1", "Test", "team-a", 100, 5000)
        self.tracker.complete_job("j1", 90, 4500)
        job = self.tracker.get_job("j1")
        d = job.to_dict()
        assert d["hours_variance"] == -10
        assert d["cost_variance"] == -500
        assert d["hours_accuracy_pct"] == 90.0

    def test_persistence(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name
        try:
            tracker1 = GPUHourTracker(store_path=path)
            tracker1.add_job("j1", "Test", "team-a", 100, 5000)
            tracker1.complete_job("j1", 90, 4500)

            # Load from disk
            tracker2 = GPUHourTracker(store_path=path)
            job = tracker2.get_job("j1")
            assert job.status == "completed"
            assert job.actual_gpu_hours == 90
        finally:
            Path(path).unlink(missing_ok=True)


# ── Cost Anomaly Detector ────────────────────────────────────────────

class TestCostAnomalyDetector:
    """Test cost anomaly detection."""

    def setup_method(self):
        self.tracker = GPUHourTracker()
        self.detector = CostAnomalyDetector(self.tracker)

    def _add_completed(self, job_id, est_h, act_h, est_c, act_c, team="team-a"):
        self.tracker.add_job(job_id, f"Job {job_id}", team, est_h, est_c)
        self.tracker.complete_job(job_id, act_h, act_c)

    def test_no_anomalies_within_threshold(self):
        self._add_completed("j1", 100, 110, 5000, 5500)  # 10% over
        anomalies = self.detector.detect()
        assert len(anomalies) == 0

    def test_low_anomaly(self):
        self._add_completed("j1", 100, 125, 5000, 6250)  # 25% over
        anomalies = self.detector.detect()
        assert len(anomalies) == 2  # hours + cost
        assert all(a.severity == "low" for a in anomalies)

    def test_medium_anomaly(self):
        self._add_completed("j1", 100, 160, 5000, 8000)  # 60% over
        anomalies = self.detector.detect(min_severity="medium")
        assert len(anomalies) == 2
        assert all(a.severity == "medium" for a in anomalies)

    def test_high_anomaly(self):
        self._add_completed("j1", 100, 250, 5000, 12500)  # 150% over
        anomalies = self.detector.detect(min_severity="high")
        assert len(anomalies) == 2
        assert all(a.severity == "high" for a in anomalies)

    def test_underrun_anomaly(self):
        self._add_completed("j1", 100, 40, 5000, 2000)  # 60% under
        anomalies = self.detector.detect()
        assert any(a.anomaly_type == "underrun" for a in anomalies)

    def test_filter_by_team(self):
        self._add_completed("j1", 100, 250, 5000, 12500, team="alpha")
        self._add_completed("j2", 100, 250, 5000, 12500, team="beta")
        anomalies = self.detector.detect(team="alpha")
        assert all(a.team == "alpha" for a in anomalies)

    def test_filter_min_severity(self):
        self._add_completed("j1", 100, 125, 5000, 6250)  # low (25%)
        self._add_completed("j2", 100, 250, 5000, 12500)  # high (150%)
        anomalies = self.detector.detect(min_severity="high")
        assert all(a.severity == "high" for a in anomalies)

    def test_anomaly_to_dict(self):
        self._add_completed("j1", 100, 250, 5000, 12500)
        anomalies = self.detector.detect()
        d = anomalies[0].to_dict()
        assert "job_id" in d
        assert "severity" in d
        assert "deviation_pct" in d

    def test_summary(self):
        self._add_completed("j1", 100, 125, 5000, 6250)  # low
        self._add_completed("j2", 100, 250, 5000, 12500)  # high
        summary = self.detector.summary()
        assert summary["total_anomalies"] > 0
        assert "high" in summary
        assert "medium" in summary
        assert "low" in summary

    def test_detect_from_jobs(self):
        self.tracker.add_job("j1", "Test", "team-a", 100, 5000)
        self.tracker.complete_job("j1", 250, 12500)
        jobs = self.tracker.list_jobs(status="completed")
        anomalies = self.detector.detect_from_jobs(jobs)
        assert len(anomalies) > 0

    def test_no_completed_jobs(self):
        self.tracker.add_job("j1", "Test", "team-a", 100, 5000)  # pending
        anomalies = self.detector.detect()
        assert len(anomalies) == 0


# ── Savings Leaderboard ──────────────────────────────────────────────

class TestSavingsLeaderboard:
    """Test savings leaderboard."""

    def setup_method(self):
        self.tracker = GPUHourTracker()
        self.leaderboard = SavingsLeaderboard(self.tracker)

    def _add_completed(self, job_id, team, est_c, act_c):
        self.tracker.add_job(job_id, f"Job {job_id}", team, 100, est_c)
        self.tracker.complete_job(job_id, 100, act_c)

    def test_empty_leaderboard(self):
        rankings = self.leaderboard.rankings()
        assert len(rankings) == 0

    def test_single_team(self):
        self._add_completed("j1", "alpha", 5000, 4000)
        rankings = self.leaderboard.rankings()
        assert len(rankings) == 1
        assert rankings[0].team == "alpha"
        assert rankings[0].total_savings == 1000
        assert rankings[0].rank == 1

    def test_multiple_teams_ranked(self):
        self._add_completed("j1", "alpha", 5000, 4000)   # saves 1000
        self._add_completed("j2", "beta", 10000, 7000)   # saves 3000
        self._add_completed("j3", "gamma", 8000, 7500)   # saves 500
        rankings = self.leaderboard.rankings()
        assert len(rankings) == 3
        assert rankings[0].team == "beta"   # most savings
        assert rankings[1].team == "alpha"
        assert rankings[2].team == "gamma"
        assert rankings[0].rank == 1
        assert rankings[1].rank == 2
        assert rankings[2].rank == 3

    def test_top_n(self):
        self._add_completed("j1", "alpha", 5000, 4000)
        self._add_completed("j2", "beta", 10000, 7000)
        self._add_completed("j3", "gamma", 8000, 7500)
        rankings = self.leaderboard.rankings(top_n=2)
        assert len(rankings) == 2

    def test_negative_savings(self):
        """Teams that spend more than estimated get negative savings."""
        self._add_completed("j1", "alpha", 5000, 6000)  # -1000 savings
        rankings = self.leaderboard.rankings()
        assert rankings[0].total_savings == -1000

    def test_savings_pct(self):
        self._add_completed("j1", "alpha", 10000, 5000)  # 50% savings
        rankings = self.leaderboard.rankings()
        assert rankings[0].savings_pct == 50.0

    def test_avg_savings_per_job(self):
        self._add_completed("j1", "alpha", 10000, 8000)  # saves 2000
        self._add_completed("j2", "alpha", 6000, 5000)   # saves 1000
        rankings = self.leaderboard.rankings()
        assert rankings[0].avg_savings_per_job == 1500

    def test_to_dict(self):
        self._add_completed("j1", "alpha", 5000, 4000)
        self._add_completed("j2", "beta", 10000, 7000)
        result = self.leaderboard.to_dict()
        assert "leaderboard" in result
        assert "total_teams" in result
        assert "total_savings_all_teams" in result
        assert result["total_teams"] == 2
        assert result["total_savings_all_teams"] == 4000

    def test_team_ranking_to_dict(self):
        self._add_completed("j1", "alpha", 5000, 4000)
        rankings = self.leaderboard.rankings()
        d = rankings[0].to_dict()
        assert d["rank"] == 1
        assert d["team"] == "alpha"
        assert "total_savings" in d
        assert "savings_pct" in d


# ── v2 API Endpoints ─────────────────────────────────────────────────

class TestV2APIBatch:
    """Test v2 batch API endpoints."""

    def test_batch_estimate(self):
        payload = {"jobs": [
            {"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10},
            {"provider": "gcp", "gpu_type": "A100", "num_gpus": 4, "duration_hours": 24},
        ]}
        resp = client.post("/api/v2/batch/estimate", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["num_jobs"] == 2
        assert data["total_cost"] > 0

    def test_batch_estimate_text_json(self):
        jobs_text = json.dumps([
            {"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10},
        ])
        resp = client.post("/api/v2/batch/estimate-text", json={"text": jobs_text})
        assert resp.status_code == 200
        data = resp.json()
        assert data["num_jobs"] == 1

    def test_batch_estimate_text_csv(self):
        csv_text = "provider,gpu_type,num_gpus,duration_hours\naws,H100,8,10\n"
        resp = client.post("/api/v2/batch/estimate-text", json={"text": csv_text})
        assert resp.status_code == 200
        data = resp.json()
        assert data["num_jobs"] == 1

    def test_batch_estimate_compare(self):
        payload = {"jobs": [
            {"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10},
        ]}
        resp = client.post("/api/v2/batch/estimate-compare", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert "savings_opportunities" in data
        assert "total_potential_savings" in data


class TestV2APITracker:
    """Test v2 tracker API endpoints."""

    def test_track_and_complete_flow(self):
        # Create
        payload = {
            "job_id": "api-j1",
            "job_name": "API Test",
            "team": "api-team",
            "estimated_gpu_hours": 100,
            "estimated_cost": 5000,
        }
        resp = client.post("/api/v2/tracker/jobs", json=payload)
        assert resp.status_code == 200
        assert resp.json()["status"] == "pending"

        # Start
        resp = client.post("/api/v2/tracker/jobs/api-j1/start")
        assert resp.status_code == 200
        assert resp.json()["status"] == "running"

        # Complete
        resp = client.post("/api/v2/tracker/jobs/api-j1/complete", json={
            "actual_gpu_hours": 90,
            "actual_cost": 4500,
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"

    def test_list_tracked_jobs(self):
        resp = client.get("/api/v2/tracker/jobs")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_tracker_summary(self):
        resp = client.get("/api/v2/tracker/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_jobs" in data

    def test_tracker_teams(self):
        resp = client.get("/api/v2/tracker/teams")
        assert resp.status_code == 200

    def test_start_nonexistent_job(self):
        resp = client.post("/api/v2/tracker/jobs/nonexistent/start")
        assert resp.status_code == 404


class TestV2APIAnomalies:
    """Test v2 anomaly API endpoints."""

    def test_anomalies_endpoint(self):
        resp = client.get("/api/v2/anomalies")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_anomalies_summary(self):
        resp = client.get("/api/v2/anomalies/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_anomalies" in data


class TestV2APILeaderboard:
    """Test v2 leaderboard API endpoint."""

    def test_leaderboard(self):
        resp = client.get("/api/v2/leaderboard")
        assert resp.status_code == 200
        data = resp.json()
        assert "leaderboard" in data
        assert "total_teams" in data

    def test_leaderboard_top_n(self):
        resp = client.get("/api/v2/leaderboard", params={"top_n": 1})
        assert resp.status_code == 200
