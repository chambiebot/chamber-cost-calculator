"""Tests for FastAPI REST API."""

import pytest
from fastapi.testclient import TestClient

from chamber_cost.api import app

client = TestClient(app)


class TestAPI:
    """Test suite for FastAPI endpoints."""
    
    def test_root_endpoint(self):
        """Test root endpoint returns API info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "endpoints" in data
    
    def test_health_check(self):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_calculate_cost_endpoint(self):
        """Test cost calculation endpoint."""
        payload = {
            "provider": "aws",
            "gpu_type": "H100",
            "num_gpus": 8,
            "duration_hours": 100,
            "pricing_model": "on_demand",
        }
        
        response = client.post("/api/v1/calculate", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["provider"] == "aws"
        assert data["gpu_type"] == "H100"
        assert data["num_gpus"] == 8
        assert "total_cost" in data
        assert data["total_cost"] > 0
    
    def test_calculate_cost_invalid_gpu_count(self):
        """Test cost calculation with invalid GPU count."""
        payload = {
            "provider": "aws",
            "gpu_type": "H100",
            "num_gpus": 0,  # Invalid
            "duration_hours": 100,
            "pricing_model": "on_demand",
        }
        
        response = client.post("/api/v1/calculate", json=payload)
        assert response.status_code == 422  # Validation error
    
    def test_compare_costs_endpoint(self):
        """Test cost comparison endpoint."""
        payload = {
            "gpu_type": "A100",
            "num_gpus": 8,
            "duration_hours": 50,
        }
        
        response = client.post("/api/v1/compare", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["gpu_type"] == "A100"
        assert data["num_gpus"] == 8
        assert "results" in data
        assert len(data["results"]) > 0
        assert "cheapest" in data
        assert data["cheapest"] is not None
    
    def test_compare_with_filters(self):
        """Test comparison with provider and pricing model filters."""
        payload = {
            "gpu_type": "H100",
            "num_gpus": 8,
            "duration_hours": 100,
            "providers": ["aws", "gcp"],
            "pricing_models": ["on_demand", "spot_avg"],
        }
        
        response = client.post("/api/v1/compare", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        # Should only have results for 2 providers × 2 pricing models = 4 results
        assert len(data["results"]) == 4
    
    def test_roi_endpoint(self):
        """Test ROI calculation endpoint."""
        payload = {
            "current_monthly_spend": 100000,
            "current_utilization": 40.0,
            "target_utilization": 80.0,
            "chamber_fee_percent": 15.0,
        }
        
        response = client.post("/api/v1/roi", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["current_monthly_spend"] == 100000
        assert "monthly_savings" in data
        assert "net_monthly_savings" in data
        assert data["monthly_savings"] > 0
    
    def test_roi_detailed_endpoint(self):
        """Test detailed ROI calculation endpoint."""
        payload = {
            "provider": "gcp",
            "gpu_type": "H100",
            "num_gpus": 8,
            "pricing_model": "on_demand",
            "current_utilization": 40.0,
            "target_utilization": 80.0,
            "chamber_fee_percent": 15.0,
        }
        
        response = client.post("/api/v1/roi/detailed", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["gpu_type"] == "H100"
        assert data["provider"] == "gcp"
        assert "current_monthly_spend" in data
        assert data["current_monthly_spend"] > 0
    
    def test_roi_tiers_endpoint(self):
        """Test ROI tiers endpoint."""
        response = client.get("/api/v1/roi/tiers")
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, dict)
        assert len(data) == 5  # Default 5 tiers
        
        # Check that each tier has proper structure
        for tier_label, tier_data in data.items():
            assert "monthly_savings" in tier_data
            assert "net_monthly_savings" in tier_data
            assert tier_data["monthly_savings"] > 0
    
    def test_roi_tiers_with_params(self):
        """Test ROI tiers with custom parameters."""
        response = client.get(
            "/api/v1/roi/tiers",
            params={
                "current_utilization": 35.0,
                "target_utilization": 75.0,
                "chamber_fee_percent": 12.0,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5
    
    def test_generate_report_json(self):
        """Test report generation in JSON format."""
        payload = {
            "gpu_type": "H100",
            "num_gpus": 8,
            "duration_hours": 100,
        }
        
        response = client.post(
            "/api/v1/report",
            json=payload,
            params={"format": "json"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
    
    def test_generate_report_csv(self):
        """Test report generation in CSV format."""
        payload = {
            "gpu_type": "A100",
            "num_gpus": 8,
            "duration_hours": 50,
        }
        
        response = client.post(
            "/api/v1/report",
            json=payload,
            params={"format": "csv"},
        )
        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]
        
        # Check CSV content
        content = response.text
        assert "Provider,GPU Type" in content
        assert "aws" in content.lower()
    
    def test_generate_report_markdown(self):
        """Test report generation in Markdown format."""
        payload = {
            "gpu_type": "H200",
            "num_gpus": 8,
            "duration_hours": 100,
        }
        
        response = client.post(
            "/api/v1/report",
            json=payload,
            params={"format": "markdown"},
        )
        assert response.status_code == 200
        assert "text/markdown" in response.headers["content-type"]
        
        # Check Markdown content
        content = response.text
        assert "# GPU Cost Comparison" in content
        assert "H200" in content
    
    def test_get_pricing_data(self):
        """Test pricing data endpoint."""
        response = client.get("/api/v1/pricing")
        assert response.status_code == 200
        data = response.json()
        
        assert "aws" in data
        assert "gcp" in data
        assert "azure" in data
        
        # Check structure
        assert "H100" in data["aws"]
        assert "on_demand" in data["aws"]["H100"]
    
    def test_get_pricing_data_filtered(self):
        """Test filtered pricing data endpoint."""
        response = client.get(
            "/api/v1/pricing",
            params={"provider": "aws", "gpu_type": "H100"},
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "aws" in data
        assert "H100" in data["aws"]
        assert "gcp" not in data  # Filtered out
    
    def test_openapi_docs_available(self):
        """Test that OpenAPI docs are accessible."""
        response = client.get("/docs")
        assert response.status_code == 200
    
    def test_invalid_endpoint(self):
        """Test invalid endpoint returns 404."""
        response = client.get("/api/v1/invalid")
        assert response.status_code == 404
    
    def test_validation_errors(self):
        """Test that validation errors are properly returned."""
        # Missing required fields
        payload = {
            "gpu_type": "H100",
            # Missing num_gpus and duration_hours
        }
        
        response = client.post("/api/v1/compare", json=payload)
        assert response.status_code == 422
    
    def test_invalid_enum_values(self):
        """Test invalid enum values return validation errors."""
        payload = {
            "provider": "invalid_provider",
            "gpu_type": "H100",
            "num_gpus": 8,
            "duration_hours": 100,
        }
        
        response = client.post("/api/v1/calculate", json=payload)
        assert response.status_code == 422
