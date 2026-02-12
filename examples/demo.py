#!/usr/bin/env python3
"""
Demo script showing Chamber GPU Cost Calculator capabilities.

Run with: python examples/demo.py
"""

from chamber_cost import CostCalculator, ROICalculator
from chamber_cost.calculator import Provider, GPUType, PricingModel
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


def demo_cost_calculation():
    """Demo: Calculate cost for a specific configuration."""
    console.print("\n[bold cyan]═══ Demo 1: Cost Calculation ═══[/bold cyan]\n")
    
    calculator = CostCalculator()
    
    # Calculate cost for 8x H100 GPUs on AWS for 100 hours
    result = calculator.calculate_cost(
        provider=Provider.AWS,
        gpu_type=GPUType.H100,
        num_gpus=8,
        duration_hours=100,
        pricing_model=PricingModel.ON_DEMAND,
    )
    
    console.print(f"Configuration: {result.num_gpus}x {result.gpu_type} on {result.provider.upper()}")
    console.print(f"Instance: {result.instance_type} ({result.gpus_per_instance} GPUs/instance)")
    console.print(f"Duration: {result.duration_hours} hours")
    console.print(f"Pricing: {result.pricing_model.replace('_', ' ').title()}\n")
    console.print(f"[bold green]Total Cost: ${result.total_cost:,.2f}[/bold green]")
    console.print(f"Cost per GPU-hour: ${result.cost_per_gpu_hour:.2f}")


def demo_comparison():
    """Demo: Compare across all providers and pricing models."""
    console.print("\n\n[bold cyan]═══ Demo 2: Cost Comparison ═══[/bold cyan]\n")
    
    calculator = CostCalculator()
    
    # Compare all options for H100 training job
    comparison = calculator.compare_all(
        gpu_type=GPUType.H100,
        num_gpus=8,
        duration_hours=100,
    )
    
    # Find cheapest option
    cheapest = comparison.get_cheapest()
    
    # Create comparison table
    table = Table(title=f"Cost Comparison: {comparison.gpu_type} ({comparison.num_gpus} GPUs × {comparison.duration_hours}h)")
    table.add_column("Provider", style="cyan")
    table.add_column("Pricing Model", style="yellow")
    table.add_column("Total Cost", style="green", justify="right")
    table.add_column("Savings", style="magenta", justify="right")
    
    # Sort by cost
    for result in sorted(comparison.results, key=lambda x: x.total_cost)[:10]:  # Top 10
        savings = ((result.total_cost - cheapest.total_cost) / result.total_cost * 100) if result.total_cost > 0 else 0
        savings_str = "BEST" if result == cheapest else f"+{savings:.1f}%"
        
        style = "bold green" if result == cheapest else ""
        table.add_row(
            result.provider.upper(),
            result.pricing_model.replace("_", " ").title(),
            f"${result.total_cost:,.2f}",
            savings_str,
            style=style,
        )
    
    console.print(table)
    console.print(f"\n[bold green]💰 Best: {cheapest.provider.upper()} {cheapest.pricing_model.replace('_', ' ').title()} "
                 f"at ${cheapest.total_cost:,.2f}[/bold green]")


def demo_roi_analysis():
    """Demo: Calculate ROI from Chamber optimization."""
    console.print("\n\n[bold cyan]═══ Demo 3: Chamber ROI Analysis ═══[/bold cyan]\n")
    
    roi_calc = ROICalculator()
    
    # Enterprise scenario: $500K/month GPU spend
    roi = roi_calc.calculate_roi(
        current_monthly_spend=500000,
        current_utilization=40.0,  # Industry average
        target_utilization=80.0,   # Chamber optimization
        chamber_fee_percent=15.0,
    )
    
    # Create ROI panel
    roi_text = f"""
[bold]Current State:[/bold]
  Monthly GPU Spend: ${roi.current_monthly_spend:,.0f}
  GPU Utilization: {roi.current_utilization:.0f}%

[bold]With Chamber:[/bold]
  Target Utilization: {roi.target_utilization:.0f}%
  Monthly Savings: ${roi.monthly_savings:,.0f}
  
[bold]Chamber Pricing:[/bold]
  Monthly Fee: ${roi.chamber_monthly_fee:,.0f} ({roi.chamber_fee_percent:.0f}% of savings)

[bold green]Net Benefit:[/bold green]
  [bold]Net Monthly Savings: ${roi.net_monthly_savings:,.0f}[/bold]
  [bold]Net Annual Savings: ${roi.net_annual_savings:,.0f}[/bold]
  [bold]ROI: {roi.roi_percent:.0f}%[/bold]
"""
    
    console.print(Panel(roi_text, title="Enterprise ROI Analysis", border_style="green"))


def demo_roi_tiers():
    """Demo: ROI across different spending tiers."""
    console.print("\n\n[bold cyan]═══ Demo 4: ROI by Spending Tier ═══[/bold cyan]\n")
    
    roi_calc = ROICalculator()
    
    # Generate ROI for common spending tiers
    tiers = roi_calc.generate_roi_tiers()
    
    # Create tier table
    table = Table(title="Chamber Savings by Spending Tier")
    table.add_column("Monthly Spend", style="cyan", justify="right")
    table.add_column("Monthly Savings", style="yellow", justify="right")
    table.add_column("Chamber Fee", style="red", justify="right")
    table.add_column("Net Monthly", style="bold green", justify="right")
    table.add_column("Annual Savings", style="bold green", justify="right")
    
    for tier_label, tier_roi in tiers.items():
        table.add_row(
            tier_label,
            f"${tier_roi.monthly_savings:,.0f}",
            f"${tier_roi.chamber_monthly_fee:,.0f}",
            f"${tier_roi.net_monthly_savings:,.0f}",
            f"${tier_roi.net_annual_savings:,.0f}",
        )
    
    console.print(table)
    console.print("\n[italic]💡 \"If you spend $X/month on GPUs, Chamber saves you $Y\"[/italic]")


def demo_gpu_comparison():
    """Demo: Compare different GPU types."""
    console.print("\n\n[bold cyan]═══ Demo 5: GPU Type Comparison ═══[/bold cyan]\n")
    
    calculator = CostCalculator()
    
    # Compare cost for different GPU types on AWS
    table = Table(title="GPU Type Comparison (AWS, On-Demand, 8 GPUs × 100h)")
    table.add_column("GPU Type", style="cyan")
    table.add_column("Memory", style="yellow")
    table.add_column("Instance", style="white")
    table.add_column("Total Cost", style="green", justify="right")
    table.add_column("Cost/GPU-hr", style="magenta", justify="right")
    
    for gpu_type in [GPUType.A100, GPUType.H100, GPUType.H200, GPUType.B200]:
        result = calculator.calculate_cost(
            provider=Provider.AWS,
            gpu_type=gpu_type,
            num_gpus=8,
            duration_hours=100,
            pricing_model=PricingModel.ON_DEMAND,
        )
        
        # Get GPU memory from pricing data
        gpu_memory = calculator.PRICING_DATA[Provider.AWS][gpu_type.value]["gpu_memory"]
        
        table.add_row(
            gpu_type.value,
            gpu_memory,
            result.instance_type,
            f"${result.total_cost:,.2f}",
            f"${result.cost_per_gpu_hour:.2f}",
        )
    
    console.print(table)


def main():
    """Run all demos."""
    console.print("\n[bold magenta]╔═══════════════════════════════════════════════════════╗[/bold magenta]")
    console.print("[bold magenta]║                                                       ║[/bold magenta]")
    console.print("[bold magenta]║        Chamber GPU Cost Calculator Demo              ║[/bold magenta]")
    console.print("[bold magenta]║        YC W26 - Autopilot for AI Infrastructure      ║[/bold magenta]")
    console.print("[bold magenta]║                                                       ║[/bold magenta]")
    console.print("[bold magenta]╚═══════════════════════════════════════════════════════╝[/bold magenta]")
    
    demo_cost_calculation()
    demo_comparison()
    demo_roi_analysis()
    demo_roi_tiers()
    demo_gpu_comparison()
    
    console.print("\n\n[bold green]✨ Demo complete! Visit https://usechamber.io to learn more.[/bold green]\n")


if __name__ == "__main__":
    main()
