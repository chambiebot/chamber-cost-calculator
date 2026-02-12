"""Tests for new features: charts, utilization metrics, multi-job estimation."""

import pytest
from fastapi.testclient import TestClient

from chamber_cost.calculator import CostCalculator, GPUType, Provider, PricingModel
from chamber_cost.roi import ROICalculator
from chamber_cost.charts import bar_chart, comparison_chart
from chamber_cost.api import app

client = TestClient(app)


class TestASCIICharts:
    """Test ASCII bar chart generation."""

    def test_bar_chart_basic(self):
        items = [("AWS", 1000), ("GCP", 800), ("Azure", 1200)]
        output = bar_chart(items, width=20)
        assert "AWS" in output
        assert "GCP" in output
        assert "Azure" in output

    def test_bar_chart_with_title(self):
        items = [("A", 10), ("B", 20)]
        output = bar_chart(items, width=20, title="Test Chart")
        assert "Test Chart" in output

    def test_bar_chart_empty(self):
        assert bar_chart([]) == ""

    def test_comparison_chart(self):
        calc = CostCalculator()
        comparison = calc.compare_all(
            gpu_type=GPUType.H100, num_gpus=8, duration_hours=10,
        )
        output = comparison_chart(comparison)
        assert "H100" in output
        assert "AWS" in output or "GCP" in output

    def test_bar_chart_single_item(self):
        items = [("Only", 500)]
        output = bar_chart(items, width=20)
        assert "Only" in output
        assert "$500" in output


class TestChamberUtilizationMetrics:
    """Test Chamber-specific utilization metrics."""

    def setup_method(self):
        self.roi_calc = ROICalculator()

    def test_default_40_to_80(self):
        metrics = self.roi_calc.chamber_utilization_metrics(
            current_monthly_spend=100000,
        )
        assert metrics["current_utilization_pct"] == 40.0
        assert metrics["target_utilization_pct"] == 80.0
        assert metrics["utilization_improvement_pct"] == 40.0
        assert metrics["effective_gpu_multiplier"] == 2.0
        assert metrics["gpus_saved_pct"] == 50.0

    def test_wasted_spend(self):
        metrics = self.roi_calc.chamber_utilization_metrics(
            current_monthly_spend=100000,
            current_utilization=40.0,
            target_utilization=80.0,
        )
        assert metrics["monthly_wasted_spend"] == 50000.0

    def test_idle_cost_per_hour(self):
        metrics = self.roi_calc.chamber_utilization_metrics(
            current_monthly_spend=73000,  # $100/hr
            current_utilization=40.0,
        )
        # idle 60% of $100/hr = $60/hr
        assert abs(metrics["idle_cost_per_hour"] - 60.0) < 0.1

    def test_custom_utilization(self):
        metrics = self.roi_calc.chamber_utilization_metrics(
            current_monthly_spend=100000,
            current_utilization=20.0,
            target_utilization=60.0,
        )
        assert metrics["utilization_improvement_pct"] == 40.0
        expected_mult = 60.0 / 20.0
        assert metrics["effective_gpu_multiplier"] == expected_mult


class TestMultiJobEstimation:
    """Test multi-job cost estimation."""

    def setup_method(self):
        self.calculator = CostCalculator()

    def test_single_job(self):
        jobs = [{"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10}]
        result = self.calculator.estimate_multi_job(jobs)
        assert result["num_jobs"] == 1
        assert result["total_cost"] > 0
        assert len(result["jobs"]) == 1

    def test_multiple_jobs(self):
        jobs = [
            {"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10},
            {"provider": "gcp", "gpu_type": "A100", "num_gpus": 16, "duration_hours": 24},
        ]
        result = self.calculator.estimate_multi_job(jobs)
        assert result["num_jobs"] == 2
        assert result["total_cost"] == round(
            sum(j["total_cost"] for j in result["jobs"]), 2
        )

    def test_job_with_pricing_model(self):
        jobs = [
            {
                "provider": "azure",
                "gpu_type": "H200",
                "num_gpus": 8,
                "duration_hours": 5,
                "pricing_model": "spot_avg",
            }
        ]
        result = self.calculator.estimate_multi_job(jobs)
        assert result["jobs"][0]["pricing_model"] == "spot_avg"

    def test_empty_jobs(self):
        result = self.calculator.estimate_multi_job([])
        assert result["num_jobs"] == 0
        assert result["total_cost"] == 0.0


class TestNewAPIEndpoints:
    """Test new API endpoints."""

    def test_multi_job_endpoint(self):
        payload = {
            "jobs": [
                {"provider": "aws", "gpu_type": "H100", "num_gpus": 8, "duration_hours": 10},
                {"provider": "gcp", "gpu_type": "A100", "num_gpus": 8, "duration_hours": 24},
            ]
        }
        response = client.post("/api/v1/multi-job", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["num_jobs"] == 2
        assert data["total_cost"] > 0

    def test_utilization_metrics_endpoint(self):
        payload = {
            "current_monthly_spend": 100000,
            "current_utilization": 40.0,
            "target_utilization": 80.0,
        }
        response = client.post("/api/v1/utilization-metrics", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["effective_gpu_multiplier"] == 2.0
        assert data["gpus_saved_pct"] == 50.0
