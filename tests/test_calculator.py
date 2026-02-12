"""Tests for cost calculator module."""

import pytest
from chamber_cost.calculator import (
    CostCalculator,
    Provider,
    GPUType,
    PricingModel,
    CostBreakdown,
    ComparisonResult,
)


class TestCostCalculator:
    """Test suite for CostCalculator class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.calculator = CostCalculator()
    
    def test_calculate_cost_basic(self):
        """Test basic cost calculation."""
        result = self.calculator.calculate_cost(
            provider=Provider.AWS,
            gpu_type=GPUType.H100,
            num_gpus=8,
            duration_hours=100,
            pricing_model=PricingModel.ON_DEMAND,
        )
        
        assert isinstance(result, CostBreakdown)
        assert result.provider == "aws"
        assert result.gpu_type == "H100"
        assert result.num_gpus == 8
        assert result.duration_hours == 100
        assert result.total_cost > 0
        assert result.instances_needed == 1  # 8 GPUs fit in 1 p5.48xlarge
    
    def test_calculate_cost_multiple_instances(self):
        """Test cost calculation requiring multiple instances."""
        result = self.calculator.calculate_cost(
            provider=Provider.AWS,
            gpu_type=GPUType.H100,
            num_gpus=16,  # Need 2 instances
            duration_hours=50,
            pricing_model=PricingModel.ON_DEMAND,
        )
        
        assert result.instances_needed == 2
        assert result.total_cost == result.hourly_rate_per_instance * 2 * 50
    
    def test_calculate_cost_spot_pricing(self):
        """Test spot pricing calculation includes price range."""
        result = self.calculator.calculate_cost(
            provider=Provider.GCP,
            gpu_type=GPUType.A100,
            num_gpus=8,
            duration_hours=24,
            pricing_model=PricingModel.SPOT,
        )
        
        assert result.pricing_model == "spot_avg"
        assert result.spot_price_range is not None
        assert len(result.spot_price_range) == 2
        assert result.spot_price_range[0] < result.spot_price_range[1]
    
    def test_reserved_pricing_cheaper_than_on_demand(self):
        """Test that reserved pricing is cheaper than on-demand."""
        on_demand = self.calculator.calculate_cost(
            provider=Provider.AWS,
            gpu_type=GPUType.A100,
            num_gpus=8,
            duration_hours=100,
            pricing_model=PricingModel.ON_DEMAND,
        )
        
        reserved_1yr = self.calculator.calculate_cost(
            provider=Provider.AWS,
            gpu_type=GPUType.A100,
            num_gpus=8,
            duration_hours=100,
            pricing_model=PricingModel.RESERVED_1YR,
        )
        
        reserved_3yr = self.calculator.calculate_cost(
            provider=Provider.AWS,
            gpu_type=GPUType.A100,
            num_gpus=8,
            duration_hours=100,
            pricing_model=PricingModel.RESERVED_3YR,
        )
        
        assert reserved_1yr.total_cost < on_demand.total_cost
        assert reserved_3yr.total_cost < reserved_1yr.total_cost
    
    def test_compare_all(self):
        """Test comparison across all providers and pricing models."""
        comparison = self.calculator.compare_all(
            gpu_type=GPUType.H100,
            num_gpus=8,
            duration_hours=100,
        )
        
        assert isinstance(comparison, ComparisonResult)
        assert len(comparison.results) > 0
        assert comparison.gpu_type == "H100"
        assert comparison.num_gpus == 8
        
        # Should have results for all 3 providers × 4 pricing models = 12 results
        assert len(comparison.results) == 12
    
    def test_get_cheapest(self):
        """Test finding the cheapest option."""
        comparison = self.calculator.compare_all(
            gpu_type=GPUType.A100,
            num_gpus=8,
            duration_hours=100,
        )
        
        cheapest = comparison.get_cheapest()
        assert cheapest is not None
        
        # Verify it's actually the cheapest
        for result in comparison.results:
            assert cheapest.total_cost <= result.total_cost
    
    def test_get_by_provider(self):
        """Test filtering results by provider."""
        comparison = self.calculator.compare_all(
            gpu_type=GPUType.H100,
            num_gpus=8,
            duration_hours=100,
        )
        
        aws_results = comparison.get_by_provider("aws")
        assert all(r.provider == "aws" for r in aws_results)
        assert len(aws_results) == 4  # 4 pricing models
    
    def test_calculate_monthly_cost(self):
        """Test monthly cost calculation."""
        monthly_cost = self.calculator.calculate_monthly_cost(
            provider=Provider.AWS,
            gpu_type=GPUType.H100,
            num_gpus=8,
            utilization_percent=100.0,
            pricing_model=PricingModel.ON_DEMAND,
        )
        
        assert monthly_cost > 0
        
        # Verify 50% utilization costs half as much
        half_util_cost = self.calculator.calculate_monthly_cost(
            provider=Provider.AWS,
            gpu_type=GPUType.H100,
            num_gpus=8,
            utilization_percent=50.0,
            pricing_model=PricingModel.ON_DEMAND,
        )
        
        assert abs(half_util_cost - monthly_cost / 2) < 1.0  # Allow small rounding error
    
    def test_to_dict_serialization(self):
        """Test conversion to dictionary."""
        result = self.calculator.calculate_cost(
            provider=Provider.GCP,
            gpu_type=GPUType.H200,
            num_gpus=8,
            duration_hours=50,
            pricing_model=PricingModel.RESERVED_1YR,
        )
        
        data = result.to_dict()
        assert isinstance(data, dict)
        assert data["provider"] == "gcp"
        assert data["gpu_type"] == "H200"
        assert data["num_gpus"] == 8
        assert "total_cost" in data
        assert "cost_per_gpu_hour" in data
    
    def test_all_gpu_types_available(self):
        """Test that all GPU types have pricing data."""
        for gpu_type in GPUType:
            for provider in Provider:
                try:
                    result = self.calculator.calculate_cost(
                        provider=provider,
                        gpu_type=gpu_type,
                        num_gpus=8,
                        duration_hours=1,
                        pricing_model=PricingModel.ON_DEMAND,
                    )
                    assert result.total_cost > 0
                except KeyError:
                    pytest.fail(f"Missing pricing data for {provider.value} {gpu_type.value}")
    
    def test_cost_per_gpu_hour_calculation(self):
        """Test cost per GPU-hour calculation."""
        result = self.calculator.calculate_cost(
            provider=Provider.AWS,
            gpu_type=GPUType.H100,
            num_gpus=16,
            duration_hours=10,
            pricing_model=PricingModel.ON_DEMAND,
        )
        
        expected_cost_per_gpu_hour = result.total_cost / (16 * 10)
        assert abs(result.cost_per_gpu_hour - expected_cost_per_gpu_hour) < 0.01
