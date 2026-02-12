"""ROI calculator for Chamber's GPU utilization optimization."""

from typing import Dict, Optional
from dataclasses import dataclass

from .calculator import CostCalculator, Provider, GPUType, PricingModel


@dataclass
class ROIAnalysis:
    """ROI analysis results for Chamber optimization."""
    
    # Input parameters
    current_monthly_spend: float
    current_utilization: float
    target_utilization: float
    gpu_type: Optional[str] = None
    provider: Optional[str] = None
    
    # Calculated values
    effective_cost_reduction: float = 0.0
    monthly_savings: float = 0.0
    annual_savings: float = 0.0
    payback_period_months: float = 0.0
    
    # Chamber pricing (assuming a monthly fee model)
    chamber_monthly_fee: float = 0.0
    chamber_fee_percent: float = 15.0  # 15% of savings
    
    # Net savings after Chamber fee
    net_monthly_savings: float = 0.0
    net_annual_savings: float = 0.0
    roi_percent: float = 0.0
    
    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        return {
            "current_monthly_spend": round(self.current_monthly_spend, 2),
            "current_utilization": round(self.current_utilization, 1),
            "target_utilization": round(self.target_utilization, 1),
            "gpu_type": self.gpu_type,
            "provider": self.provider,
            "effective_cost_reduction": round(self.effective_cost_reduction, 2),
            "monthly_savings": round(self.monthly_savings, 2),
            "annual_savings": round(self.annual_savings, 2),
            "chamber_monthly_fee": round(self.chamber_monthly_fee, 2),
            "chamber_fee_percent": round(self.chamber_fee_percent, 1),
            "net_monthly_savings": round(self.net_monthly_savings, 2),
            "net_annual_savings": round(self.net_annual_savings, 2),
            "roi_percent": round(self.roi_percent, 1),
            "payback_period_months": round(self.payback_period_months, 2),
        }


class ROICalculator:
    """Calculate ROI from Chamber's GPU utilization optimization."""
    
    # Default utilization values
    DEFAULT_BASELINE_UTILIZATION = 40.0  # Industry average: 40% utilization
    DEFAULT_CHAMBER_UTILIZATION = 80.0   # Chamber target: 80% utilization
    
    def __init__(self):
        self.cost_calculator = CostCalculator()
    
    def calculate_roi(
        self,
        current_monthly_spend: float,
        current_utilization: float = DEFAULT_BASELINE_UTILIZATION,
        target_utilization: float = DEFAULT_CHAMBER_UTILIZATION,
        chamber_fee_percent: float = 15.0,
        gpu_type: Optional[str] = None,
        provider: Optional[str] = None,
    ) -> ROIAnalysis:
        """
        Calculate ROI from Chamber's optimization.
        
        The key insight: If you increase utilization from 40% to 80%, you can
        handle the same workload with half the GPUs, or 2x the workload with
        the same GPUs. This translates to significant cost savings.
        
        Args:
            current_monthly_spend: Current monthly GPU spend in USD
            current_utilization: Current GPU utilization percentage (0-100)
            target_utilization: Target utilization with Chamber (0-100)
            chamber_fee_percent: Chamber's fee as percentage of savings (default 15%)
            gpu_type: Optional GPU type for detailed analysis
            provider: Optional provider for detailed analysis
        
        Returns:
            ROIAnalysis with detailed savings breakdown
        """
        # Calculate effective cost reduction from improved utilization
        # If utilization goes from 40% to 80%, you need 50% fewer GPUs for same workload
        utilization_ratio = current_utilization / target_utilization
        
        # Cost reduction is the difference between current spend and optimized spend
        optimized_spend = current_monthly_spend * utilization_ratio
        monthly_savings = current_monthly_spend - optimized_spend
        annual_savings = monthly_savings * 12
        
        # Calculate Chamber fee (percentage of savings)
        chamber_monthly_fee = monthly_savings * (chamber_fee_percent / 100.0)
        
        # Net savings after Chamber fee
        net_monthly_savings = monthly_savings - chamber_monthly_fee
        net_annual_savings = net_monthly_savings * 12
        
        # ROI calculation (return on investment)
        # ROI = (Net Savings / Chamber Fee) * 100
        roi_percent = (net_monthly_savings / chamber_monthly_fee * 100) if chamber_monthly_fee > 0 else 0
        
        # Payback period (typically immediate for SaaS model)
        payback_period_months = 1.0  # Immediate savings with monthly subscription
        
        return ROIAnalysis(
            current_monthly_spend=current_monthly_spend,
            current_utilization=current_utilization,
            target_utilization=target_utilization,
            gpu_type=gpu_type,
            provider=provider,
            effective_cost_reduction=monthly_savings,
            monthly_savings=monthly_savings,
            annual_savings=annual_savings,
            chamber_monthly_fee=chamber_monthly_fee,
            chamber_fee_percent=chamber_fee_percent,
            net_monthly_savings=net_monthly_savings,
            net_annual_savings=net_annual_savings,
            roi_percent=roi_percent,
            payback_period_months=payback_period_months,
        )
    
    def calculate_roi_detailed(
        self,
        provider: Provider,
        gpu_type: GPUType,
        num_gpus: int,
        pricing_model: PricingModel = PricingModel.ON_DEMAND,
        current_utilization: float = DEFAULT_BASELINE_UTILIZATION,
        target_utilization: float = DEFAULT_CHAMBER_UTILIZATION,
        chamber_fee_percent: float = 15.0,
    ) -> ROIAnalysis:
        """
        Calculate ROI with specific GPU configuration details.
        
        Args:
            provider: Cloud provider
            gpu_type: GPU type
            num_gpus: Number of GPUs in current setup
            pricing_model: Pricing model being used
            current_utilization: Current utilization percentage
            target_utilization: Target utilization with Chamber
            chamber_fee_percent: Chamber's fee as percentage of savings
        
        Returns:
            ROIAnalysis with detailed breakdown
        """
        # Calculate current monthly spend
        current_monthly_spend = self.cost_calculator.calculate_monthly_cost(
            provider=provider,
            gpu_type=gpu_type,
            num_gpus=num_gpus,
            utilization_percent=100.0,  # Full capacity pricing
            pricing_model=pricing_model,
        )
        
        # Calculate ROI
        return self.calculate_roi(
            current_monthly_spend=current_monthly_spend,
            current_utilization=current_utilization,
            target_utilization=target_utilization,
            chamber_fee_percent=chamber_fee_percent,
            gpu_type=gpu_type.value,
            provider=provider.value,
        )
    
    def generate_roi_tiers(
        self,
        monthly_spend_tiers: list = None,
        current_utilization: float = DEFAULT_BASELINE_UTILIZATION,
        target_utilization: float = DEFAULT_CHAMBER_UTILIZATION,
        chamber_fee_percent: float = 15.0,
    ) -> Dict[str, ROIAnalysis]:
        """
        Generate ROI analysis for different spending tiers.
        
        Useful for sales/marketing: "If you spend $X/month, Chamber saves you $Y"
        
        Args:
            monthly_spend_tiers: List of monthly spending amounts to analyze
            current_utilization: Current utilization percentage
            target_utilization: Target utilization with Chamber
            chamber_fee_percent: Chamber's fee percentage
        
        Returns:
            Dictionary mapping spending tier to ROI analysis
        """
        if monthly_spend_tiers is None:
            monthly_spend_tiers = [
                10000,    # $10K/month
                50000,    # $50K/month
                100000,   # $100K/month
                500000,   # $500K/month
                1000000,  # $1M/month
            ]
        
        results = {}
        for spend in monthly_spend_tiers:
            tier_label = f"${spend:,}/month"
            roi = self.calculate_roi(
                current_monthly_spend=spend,
                current_utilization=current_utilization,
                target_utilization=target_utilization,
                chamber_fee_percent=chamber_fee_percent,
            )
            results[tier_label] = roi

        return results

    def chamber_utilization_metrics(
        self,
        current_monthly_spend: float,
        current_utilization: float = DEFAULT_BASELINE_UTILIZATION,
        target_utilization: float = DEFAULT_CHAMBER_UTILIZATION,
    ) -> Dict:
        """
        Compute Chamber-specific utilization improvement metrics.

        Shows how going from industry-average 40% utilization to Chamber's
        80% target translates into concrete GPU and cost savings.
        """
        utilization_ratio = current_utilization / target_utilization
        gpus_saved_pct = (1.0 - utilization_ratio) * 100.0
        effective_gpu_multiplier = target_utilization / current_utilization
        wasted_spend = current_monthly_spend * (1.0 - utilization_ratio)
        idle_cost_per_hour = (current_monthly_spend / 730.0) * (
            1.0 - current_utilization / 100.0
        )

        return {
            "current_utilization_pct": round(current_utilization, 1),
            "target_utilization_pct": round(target_utilization, 1),
            "utilization_improvement_pct": round(
                target_utilization - current_utilization, 1
            ),
            "effective_gpu_multiplier": round(effective_gpu_multiplier, 2),
            "gpus_saved_pct": round(gpus_saved_pct, 1),
            "monthly_wasted_spend": round(wasted_spend, 2),
            "idle_cost_per_hour": round(idle_cost_per_hour, 2),
        }
