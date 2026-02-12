"""Tests for ROI calculator module."""

import pytest
from chamber_cost.roi import ROICalculator, ROIAnalysis
from chamber_cost.calculator import Provider, GPUType, PricingModel


class TestROICalculator:
    """Test suite for ROICalculator class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.roi_calc = ROICalculator()
    
    def test_calculate_roi_basic(self):
        """Test basic ROI calculation."""
        result = self.roi_calc.calculate_roi(
            current_monthly_spend=100000,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        assert isinstance(result, ROIAnalysis)
        assert result.current_monthly_spend == 100000
        assert result.current_utilization == 40.0
        assert result.target_utilization == 80.0
        assert result.monthly_savings > 0
        assert result.net_monthly_savings > 0
    
    def test_utilization_improvement_savings(self):
        """Test that doubling utilization roughly halves costs."""
        result = self.roi_calc.calculate_roi(
            current_monthly_spend=100000,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=0.0,  # No fee for this test
        )
        
        # Going from 40% to 80% utilization should save about 50%
        expected_savings = 100000 * 0.5
        assert abs(result.monthly_savings - expected_savings) < 100
    
    def test_chamber_fee_calculation(self):
        """Test Chamber fee calculation."""
        result = self.roi_calc.calculate_roi(
            current_monthly_spend=100000,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        expected_fee = result.monthly_savings * 0.15
        assert abs(result.chamber_monthly_fee - expected_fee) < 0.01
    
    def test_net_savings_after_fee(self):
        """Test net savings calculation after Chamber fee."""
        result = self.roi_calc.calculate_roi(
            current_monthly_spend=100000,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        expected_net = result.monthly_savings - result.chamber_monthly_fee
        assert abs(result.net_monthly_savings - expected_net) < 0.01
    
    def test_annual_savings_calculation(self):
        """Test annual savings calculation."""
        result = self.roi_calc.calculate_roi(
            current_monthly_spend=100000,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        expected_annual = result.net_monthly_savings * 12
        assert abs(result.net_annual_savings - expected_annual) < 0.01
    
    def test_roi_percent_calculation(self):
        """Test ROI percentage calculation."""
        result = self.roi_calc.calculate_roi(
            current_monthly_spend=100000,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        # ROI should be positive and significant
        assert result.roi_percent > 0
        
        # With 15% fee and 50% savings, ROI should be around 567%
        # (net savings of 42.5K / fee of 7.5K = 567%)
        expected_roi = (result.net_monthly_savings / result.chamber_monthly_fee) * 100
        assert abs(result.roi_percent - expected_roi) < 0.1
    
    def test_calculate_roi_detailed(self):
        """Test detailed ROI calculation with specific GPU config."""
        result = self.roi_calc.calculate_roi_detailed(
            provider=Provider.AWS,
            gpu_type=GPUType.H100,
            num_gpus=8,
            pricing_model=PricingModel.ON_DEMAND,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        assert isinstance(result, ROIAnalysis)
        assert result.gpu_type == "H100"
        assert result.provider == "aws"
        assert result.current_monthly_spend > 0
        assert result.monthly_savings > 0
    
    def test_generate_roi_tiers(self):
        """Test ROI tier generation."""
        results = self.roi_calc.generate_roi_tiers(
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        assert isinstance(results, dict)
        assert len(results) == 5  # Default 5 tiers
        
        # Check that each tier is valid
        for tier_label, roi in results.items():
            assert isinstance(roi, ROIAnalysis)
            assert roi.monthly_savings > 0
            assert roi.net_monthly_savings > 0
    
    def test_roi_tiers_scale_correctly(self):
        """Test that ROI tiers scale proportionally."""
        results = self.roi_calc.generate_roi_tiers(
            monthly_spend_tiers=[10000, 20000, 40000],
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        tiers = list(results.values())
        
        # Savings should scale proportionally
        ratio_1_to_2 = tiers[1].monthly_savings / tiers[0].monthly_savings
        ratio_2_to_3 = tiers[2].monthly_savings / tiers[1].monthly_savings
        
        assert abs(ratio_1_to_2 - 2.0) < 0.01
        assert abs(ratio_2_to_3 - 2.0) < 0.01
    
    def test_different_utilization_scenarios(self):
        """Test various utilization improvement scenarios."""
        base_spend = 100000
        
        # Scenario 1: 20% to 60% utilization (3x improvement)
        result1 = self.roi_calc.calculate_roi(
            current_monthly_spend=base_spend,
            current_utilization=20.0,
            target_utilization=60.0,
            chamber_fee_percent=15.0,
        )
        
        # Scenario 2: 40% to 80% utilization (2x improvement)
        result2 = self.roi_calc.calculate_roi(
            current_monthly_spend=base_spend,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        # Scenario 3: 50% to 90% utilization (1.8x improvement)
        result3 = self.roi_calc.calculate_roi(
            current_monthly_spend=base_spend,
            current_utilization=50.0,
            target_utilization=90.0,
            chamber_fee_percent=15.0,
        )
        
        # Larger utilization improvements should yield larger savings
        assert result1.monthly_savings > result2.monthly_savings
        assert result2.monthly_savings > result3.monthly_savings
    
    def test_zero_chamber_fee(self):
        """Test calculation with zero Chamber fee."""
        result = self.roi_calc.calculate_roi(
            current_monthly_spend=100000,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=0.0,
        )
        
        assert result.chamber_monthly_fee == 0.0
        assert result.net_monthly_savings == result.monthly_savings
        assert result.roi_percent == 0.0  # Undefined ROI when fee is 0
    
    def test_to_dict_serialization(self):
        """Test conversion to dictionary."""
        result = self.roi_calc.calculate_roi(
            current_monthly_spend=100000,
            current_utilization=40.0,
            target_utilization=80.0,
            chamber_fee_percent=15.0,
        )
        
        data = result.to_dict()
        assert isinstance(data, dict)
        assert "current_monthly_spend" in data
        assert "monthly_savings" in data
        assert "net_monthly_savings" in data
        assert "roi_percent" in data
        
        # All values should be rounded appropriately
        assert isinstance(data["current_monthly_spend"], (int, float))
        assert isinstance(data["roi_percent"], (int, float))
    
    def test_realistic_enterprise_scenario(self):
        """Test realistic enterprise scenario."""
        # Large enterprise: $500K/month, 35% utilization → 75% utilization
        result = self.roi_calc.calculate_roi(
            current_monthly_spend=500000,
            current_utilization=35.0,
            target_utilization=75.0,
            chamber_fee_percent=15.0,
        )
        
        # Should save over $200K/month
        assert result.monthly_savings > 200000
        
        # Net savings should be significant even after 15% fee
        assert result.net_monthly_savings > 170000
        
        # Annual savings should be over $2M
        assert result.net_annual_savings > 2000000
        
        # ROI should be strong
        assert result.roi_percent > 400
