"""Core cost calculation engine for GPU training costs."""

from enum import Enum
from typing import Optional, Dict, List
from dataclasses import dataclass, field

from .pricing import AWS_PRICING, GCP_PRICING, AZURE_PRICING


class Provider(str, Enum):
    """Cloud provider options."""
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"


class PricingModel(str, Enum):
    """Pricing model options."""
    ON_DEMAND = "on_demand"
    RESERVED_1YR = "reserved_1yr"
    RESERVED_3YR = "reserved_3yr"
    SPOT = "spot_avg"


class GPUType(str, Enum):
    """Supported GPU types."""
    A100 = "A100"
    H100 = "H100"
    H200 = "H200"
    B200 = "B200"


@dataclass
class CostBreakdown:
    """Detailed cost breakdown for a GPU training job."""
    
    provider: str
    gpu_type: str
    instance_type: str
    pricing_model: str
    
    # Job parameters
    num_gpus: int
    duration_hours: float
    
    # Pricing details
    hourly_rate_per_instance: float
    instances_needed: int
    gpus_per_instance: int
    
    # Costs
    total_cost: float
    cost_per_gpu_hour: float
    
    # Optional: spot price range
    spot_price_range: Optional[List[float]] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        return {
            "provider": self.provider,
            "gpu_type": self.gpu_type,
            "instance_type": self.instance_type,
            "pricing_model": self.pricing_model,
            "num_gpus": self.num_gpus,
            "duration_hours": self.duration_hours,
            "hourly_rate_per_instance": round(self.hourly_rate_per_instance, 2),
            "instances_needed": self.instances_needed,
            "gpus_per_instance": self.gpus_per_instance,
            "total_cost": round(self.total_cost, 2),
            "cost_per_gpu_hour": round(self.cost_per_gpu_hour, 2),
            "spot_price_range": self.spot_price_range,
        }


@dataclass
class ComparisonResult:
    """Comparison results across providers and pricing models."""
    
    gpu_type: str
    num_gpus: int
    duration_hours: float
    results: List[CostBreakdown] = field(default_factory=list)
    
    def add_result(self, breakdown: CostBreakdown):
        """Add a cost breakdown to comparison."""
        self.results.append(breakdown)
    
    def get_cheapest(self) -> Optional[CostBreakdown]:
        """Get the cheapest option."""
        if not self.results:
            return None
        return min(self.results, key=lambda x: x.total_cost)
    
    def get_by_provider(self, provider: str) -> List[CostBreakdown]:
        """Filter results by provider."""
        return [r for r in self.results if r.provider == provider]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        cheapest = self.get_cheapest()
        return {
            "gpu_type": self.gpu_type,
            "num_gpus": self.num_gpus,
            "duration_hours": self.duration_hours,
            "results": [r.to_dict() for r in self.results],
            "cheapest": cheapest.to_dict() if cheapest else None,
        }


class CostCalculator:
    """Calculate GPU training costs across cloud providers."""
    
    PRICING_DATA = {
        Provider.AWS: AWS_PRICING,
        Provider.GCP: GCP_PRICING,
        Provider.AZURE: AZURE_PRICING,
    }
    
    def calculate_cost(
        self,
        provider: Provider,
        gpu_type: GPUType,
        num_gpus: int,
        duration_hours: float,
        pricing_model: PricingModel = PricingModel.ON_DEMAND,
    ) -> CostBreakdown:
        """
        Calculate cost for a specific configuration.
        
        Args:
            provider: Cloud provider (AWS, GCP, Azure)
            gpu_type: GPU type (A100, H100, H200, B200)
            num_gpus: Number of GPUs needed
            duration_hours: Training duration in hours
            pricing_model: Pricing model (on-demand, reserved, spot)
        
        Returns:
            CostBreakdown with detailed cost information
        """
        # Get pricing data
        provider_pricing = self.PRICING_DATA[provider]
        gpu_pricing = provider_pricing[gpu_type.value]
        
        # Calculate instances needed
        gpus_per_instance = gpu_pricing["gpus_per_instance"]
        instances_needed = (num_gpus + gpus_per_instance - 1) // gpus_per_instance
        
        # Get hourly rate
        hourly_rate = gpu_pricing[pricing_model.value]
        
        # Calculate total cost
        total_cost = hourly_rate * instances_needed * duration_hours
        cost_per_gpu_hour = total_cost / (num_gpus * duration_hours)
        
        # Get spot price range if applicable
        spot_range = None
        if pricing_model == PricingModel.SPOT:
            spot_range = gpu_pricing.get("spot_range")
        
        return CostBreakdown(
            provider=provider.value,
            gpu_type=gpu_type.value,
            instance_type=gpu_pricing["instance_type"],
            pricing_model=pricing_model.value,
            num_gpus=num_gpus,
            duration_hours=duration_hours,
            hourly_rate_per_instance=hourly_rate,
            instances_needed=instances_needed,
            gpus_per_instance=gpus_per_instance,
            total_cost=total_cost,
            cost_per_gpu_hour=cost_per_gpu_hour,
            spot_price_range=spot_range,
        )
    
    def compare_all(
        self,
        gpu_type: GPUType,
        num_gpus: int,
        duration_hours: float,
        providers: Optional[List[Provider]] = None,
        pricing_models: Optional[List[PricingModel]] = None,
    ) -> ComparisonResult:
        """
        Compare costs across all providers and pricing models.
        
        Args:
            gpu_type: GPU type to compare
            num_gpus: Number of GPUs needed
            duration_hours: Training duration in hours
            providers: List of providers to compare (default: all)
            pricing_models: List of pricing models to compare (default: all)
        
        Returns:
            ComparisonResult with all calculated costs
        """
        if providers is None:
            providers = list(Provider)
        if pricing_models is None:
            pricing_models = list(PricingModel)
        
        comparison = ComparisonResult(
            gpu_type=gpu_type.value,
            num_gpus=num_gpus,
            duration_hours=duration_hours,
        )
        
        for provider in providers:
            for pricing_model in pricing_models:
                try:
                    breakdown = self.calculate_cost(
                        provider=provider,
                        gpu_type=gpu_type,
                        num_gpus=num_gpus,
                        duration_hours=duration_hours,
                        pricing_model=pricing_model,
                    )
                    comparison.add_result(breakdown)
                except KeyError:
                    # Skip if pricing not available for this combination
                    continue
        
        return comparison
    
    def calculate_monthly_cost(
        self,
        provider: Provider,
        gpu_type: GPUType,
        num_gpus: int,
        utilization_percent: float = 100.0,
        pricing_model: PricingModel = PricingModel.ON_DEMAND,
    ) -> float:
        """
        Calculate monthly cost for continuous GPU usage.
        
        Args:
            provider: Cloud provider
            gpu_type: GPU type
            num_gpus: Number of GPUs
            utilization_percent: GPU utilization percentage (0-100)
            pricing_model: Pricing model
        
        Returns:
            Monthly cost in USD
        """
        hours_per_month = 730  # Average hours per month (365.25 * 24 / 12)
        effective_hours = hours_per_month * (utilization_percent / 100.0)
        
        breakdown = self.calculate_cost(
            provider=provider,
            gpu_type=gpu_type,
            num_gpus=num_gpus,
            duration_hours=effective_hours,
            pricing_model=pricing_model,
        )
        
        return breakdown.total_cost

    def estimate_multi_job(
        self,
        jobs: List[Dict],
    ) -> Dict:
        """
        Estimate total cost for multiple concurrent/sequential training jobs.

        Each job dict should contain: provider, gpu_type, num_gpus, duration_hours,
        and optionally pricing_model.

        Returns a summary with per-job breakdowns and aggregate totals.
        """
        breakdowns = []
        total = 0.0
        for job in jobs:
            bd = self.calculate_cost(
                provider=Provider(job["provider"]),
                gpu_type=GPUType(job["gpu_type"]),
                num_gpus=job["num_gpus"],
                duration_hours=job["duration_hours"],
                pricing_model=PricingModel(job.get("pricing_model", "on_demand")),
            )
            breakdowns.append(bd)
            total += bd.total_cost

        return {
            "jobs": [b.to_dict() for b in breakdowns],
            "num_jobs": len(breakdowns),
            "total_cost": round(total, 2),
        }
