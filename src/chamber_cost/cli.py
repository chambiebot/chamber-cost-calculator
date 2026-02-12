"""CLI interface for Chamber GPU Cost Calculator."""

import json
import sys
from typing import Optional
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich import box

from .calculator import CostCalculator, Provider, GPUType, PricingModel
from .roi import ROICalculator
from .reports import ReportGenerator
from .charts import comparison_chart

app = typer.Typer(
    name="chamber-cost",
    help="Chamber GPU Cost Calculator - Optimize your AI infrastructure costs",
    add_completion=False,
)
console = Console()


@app.command()
def calculate(
    provider: Provider = typer.Option(..., "--provider", "-p", help="Cloud provider"),
    gpu_type: GPUType = typer.Option(..., "--gpu", "-g", help="GPU type"),
    num_gpus: int = typer.Option(..., "--num-gpus", "-n", help="Number of GPUs"),
    duration_hours: float = typer.Option(..., "--hours", "-h", help="Training duration in hours"),
    pricing_model: PricingModel = typer.Option(
        PricingModel.ON_DEMAND, "--pricing", help="Pricing model"
    ),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Calculate GPU training cost for a specific configuration."""
    calculator = CostCalculator()
    
    try:
        result = calculator.calculate_cost(
            provider=provider,
            gpu_type=gpu_type,
            num_gpus=num_gpus,
            duration_hours=duration_hours,
            pricing_model=pricing_model,
        )
        
        if json_output:
            console.print_json(data=result.to_dict())
        else:
            _display_cost_breakdown(result)
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def compare(
    gpu_type: GPUType = typer.Option(..., "--gpu", "-g", help="GPU type"),
    num_gpus: int = typer.Option(..., "--num-gpus", "-n", help="Number of GPUs"),
    duration_hours: float = typer.Option(..., "--hours", "-h", help="Training duration in hours"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Compare costs across all providers and pricing models."""
    calculator = CostCalculator()
    
    try:
        comparison = calculator.compare_all(
            gpu_type=gpu_type,
            num_gpus=num_gpus,
            duration_hours=duration_hours,
        )
        
        if json_output:
            console.print_json(data=comparison.to_dict())
        else:
            _display_comparison(comparison)
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def roi(
    monthly_spend: float = typer.Option(..., "--spend", "-s", help="Current monthly GPU spend"),
    current_util: float = typer.Option(40.0, "--current-util", help="Current utilization %"),
    target_util: float = typer.Option(80.0, "--target-util", help="Target utilization %"),
    chamber_fee: float = typer.Option(15.0, "--chamber-fee", help="Chamber fee %"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Calculate ROI from Chamber's optimization."""
    roi_calc = ROICalculator()
    
    try:
        result = roi_calc.calculate_roi(
            current_monthly_spend=monthly_spend,
            current_utilization=current_util,
            target_utilization=target_util,
            chamber_fee_percent=chamber_fee,
        )
        
        if json_output:
            console.print_json(data=result.to_dict())
        else:
            _display_roi(result)
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def roi_tiers(
    current_util: float = typer.Option(40.0, "--current-util", help="Current utilization %"),
    target_util: float = typer.Option(80.0, "--target-util", help="Target utilization %"),
    chamber_fee: float = typer.Option(15.0, "--chamber-fee", help="Chamber fee %"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Generate ROI analysis for different spending tiers."""
    roi_calc = ROICalculator()
    
    try:
        results = roi_calc.generate_roi_tiers(
            current_utilization=current_util,
            target_utilization=target_util,
            chamber_fee_percent=chamber_fee,
        )
        
        if json_output:
            console.print_json(data={k: v.to_dict() for k, v in results.items()})
        else:
            _display_roi_tiers(results)
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def report(
    gpu_type: GPUType = typer.Option(..., "--gpu", "-g", help="GPU type"),
    num_gpus: int = typer.Option(..., "--num-gpus", "-n", help="Number of GPUs"),
    duration_hours: float = typer.Option(..., "--hours", "-h", help="Training duration in hours"),
    format: str = typer.Option("markdown", "--format", "-f", help="Report format (json/csv/markdown)"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file path"),
):
    """Generate a cost comparison report."""
    calculator = CostCalculator()
    report_gen = ReportGenerator()
    
    try:
        comparison = calculator.compare_all(
            gpu_type=gpu_type,
            num_gpus=num_gpus,
            duration_hours=duration_hours,
        )
        
        if format == "json":
            content = report_gen.generate_json(comparison)
        elif format == "csv":
            content = report_gen.generate_csv(comparison)
        elif format == "markdown":
            content = report_gen.generate_markdown(comparison)
        else:
            console.print(f"[red]Unsupported format: {format}[/red]")
            raise typer.Exit(1)
        
        if output:
            output.write_text(content)
            console.print(f"[green]Report saved to {output}[/green]")
        else:
            console.print(content)
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def chart(
    gpu_type: GPUType = typer.Option(..., "--gpu", "-g", help="GPU type"),
    num_gpus: int = typer.Option(..., "--num-gpus", "-n", help="Number of GPUs"),
    duration_hours: float = typer.Option(..., "--hours", "-h", help="Training duration in hours"),
):
    """Display an ASCII bar chart comparing costs across providers."""
    calculator = CostCalculator()
    try:
        comparison = calculator.compare_all(
            gpu_type=gpu_type, num_gpus=num_gpus, duration_hours=duration_hours,
        )
        console.print()
        console.print(comparison_chart(comparison))
        console.print()
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def utilization(
    monthly_spend: float = typer.Option(..., "--spend", "-s", help="Current monthly GPU spend"),
    current_util: float = typer.Option(40.0, "--current-util", help="Current utilization %"),
    target_util: float = typer.Option(80.0, "--target-util", help="Target utilization %"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Show Chamber-specific utilization improvement metrics (40% -> 80%)."""
    roi_calc = ROICalculator()
    try:
        metrics = roi_calc.chamber_utilization_metrics(
            current_monthly_spend=monthly_spend,
            current_utilization=current_util,
            target_utilization=target_util,
        )
        if json_output:
            console.print_json(data=metrics)
        else:
            _display_utilization_metrics(metrics, monthly_spend)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def multi_job(
    jobs_json: str = typer.Option(..., "--jobs", help='JSON array of jobs'),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Estimate total cost for multiple training jobs."""
    import json as _json
    calculator = CostCalculator()
    try:
        jobs = _json.loads(jobs_json)
        result = calculator.estimate_multi_job(jobs)
        if json_output:
            console.print_json(data=result)
        else:
            _display_multi_job(result)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


def _display_utilization_metrics(metrics, monthly_spend):
    """Display Chamber utilization metrics."""
    console.print("\n[bold cyan]Chamber Utilization Metrics[/bold cyan]\n")
    table = Table(box=box.ROUNDED, show_header=False)
    table.add_column("Metric", style="cyan", width=35)
    table.add_column("Value", style="green")
    table.add_row("Current Utilization", f"{metrics['current_utilization_pct']}%")
    table.add_row("Target Utilization (Chamber)", f"{metrics['target_utilization_pct']}%")
    table.add_row("Utilization Improvement", f"+{metrics['utilization_improvement_pct']}pp")
    table.add_row("Effective GPU Multiplier", f"{metrics['effective_gpu_multiplier']}x")
    table.add_row("GPUs Saved", f"{metrics['gpus_saved_pct']}%")
    table.add_row("Monthly Wasted Spend", f"${metrics['monthly_wasted_spend']:,.2f}")
    table.add_row("Idle Cost per Hour", f"${metrics['idle_cost_per_hour']:,.2f}")
    console.print(table)


def _display_multi_job(result):
    """Display multi-job cost estimation."""
    console.print("\n[bold cyan]Multi-Job Cost Estimation[/bold cyan]\n")
    table = Table(box=box.ROUNDED)
    table.add_column("#", style="dim")
    table.add_column("Provider", style="cyan")
    table.add_column("GPU", style="yellow")
    table.add_column("GPUs", justify="right")
    table.add_column("Hours", justify="right")
    table.add_column("Cost", style="green", justify="right")
    for i, job in enumerate(result["jobs"], 1):
        table.add_row(
            str(i), job["provider"].upper(), job["gpu_type"],
            str(job["num_gpus"]), f"{job['duration_hours']:.1f}",
            f"${job['total_cost']:,.2f}",
        )
    console.print(table)
    console.print(f"\n[bold green]Total: ${result['total_cost']:,.2f} across {result['num_jobs']} jobs[/bold green]")


def _display_cost_breakdown(breakdown):
    """Display cost breakdown in a formatted table."""
    console.print("\n[bold cyan]Cost Breakdown[/bold cyan]\n")
    
    table = Table(box=box.ROUNDED)
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    
    table.add_row("Provider", breakdown.provider.upper())
    table.add_row("GPU Type", breakdown.gpu_type)
    table.add_row("Instance Type", breakdown.instance_type)
    table.add_row("Pricing Model", breakdown.pricing_model.replace("_", " ").title())
    table.add_row("", "")
    table.add_row("Number of GPUs", str(breakdown.num_gpus))
    table.add_row("GPUs per Instance", str(breakdown.gpus_per_instance))
    table.add_row("Instances Needed", str(breakdown.instances_needed))
    table.add_row("Duration (hours)", f"{breakdown.duration_hours:.2f}")
    table.add_row("", "")
    table.add_row("Hourly Rate/Instance", f"${breakdown.hourly_rate_per_instance:.2f}")
    table.add_row("Cost per GPU-Hour", f"${breakdown.cost_per_gpu_hour:.2f}")
    table.add_row("[bold]Total Cost[/bold]", f"[bold]${breakdown.total_cost:,.2f}[/bold]")
    
    if breakdown.spot_price_range:
        min_cost = breakdown.spot_price_range[0] * breakdown.instances_needed * breakdown.duration_hours
        max_cost = breakdown.spot_price_range[1] * breakdown.instances_needed * breakdown.duration_hours
        table.add_row("Spot Price Range", f"${min_cost:,.2f} - ${max_cost:,.2f}")
    
    console.print(table)


def _display_comparison(comparison):
    """Display comparison results in a formatted table."""
    console.print(f"\n[bold cyan]Cost Comparison: {comparison.gpu_type}[/bold cyan]")
    console.print(f"GPUs: {comparison.num_gpus} | Duration: {comparison.duration_hours}h\n")
    
    table = Table(box=box.ROUNDED)
    table.add_column("Provider", style="cyan")
    table.add_column("Pricing Model", style="yellow")
    table.add_column("Hourly Rate", style="white", justify="right")
    table.add_column("Total Cost", style="green", justify="right")
    table.add_column("Savings", style="magenta", justify="right")
    
    cheapest = comparison.get_cheapest()
    cheapest_cost = cheapest.total_cost if cheapest else 0
    
    # Sort by total cost
    sorted_results = sorted(comparison.results, key=lambda x: x.total_cost)
    
    for result in sorted_results:
        savings = ((result.total_cost - cheapest_cost) / result.total_cost * 100) if result.total_cost > 0 else 0
        savings_str = "BEST" if result == cheapest else f"+{savings:.1f}%"
        
        style = "bold green" if result == cheapest else ""
        table.add_row(
            result.provider.upper(),
            result.pricing_model.replace("_", " ").title(),
            f"${result.hourly_rate_per_instance:.2f}",
            f"${result.total_cost:,.2f}",
            savings_str,
            style=style,
        )
    
    console.print(table)
    
    if cheapest:
        console.print(f"\n[bold green]💰 Best Option: {cheapest.provider.upper()} "
                     f"{cheapest.pricing_model.replace('_', ' ').title()} "
                     f"at ${cheapest.total_cost:,.2f}[/bold green]")


def _display_roi(roi):
    """Display ROI analysis in a formatted view."""
    console.print("\n[bold cyan]Chamber ROI Analysis[/bold cyan]\n")
    
    table = Table(box=box.ROUNDED, show_header=False)
    table.add_column("Property", style="cyan", width=30)
    table.add_column("Value", style="green")
    
    # Current state
    table.add_row("[bold]Current State[/bold]", "")
    table.add_row("Monthly GPU Spend", f"${roi.current_monthly_spend:,.2f}")
    table.add_row("Current Utilization", f"{roi.current_utilization:.1f}%")
    table.add_row("", "")
    
    # With Chamber
    table.add_row("[bold]With Chamber[/bold]", "")
    table.add_row("Target Utilization", f"{roi.target_utilization:.1f}%")
    table.add_row("Monthly Savings", f"${roi.monthly_savings:,.2f}")
    table.add_row("Annual Savings", f"${roi.annual_savings:,.2f}")
    table.add_row("", "")
    
    # Chamber pricing
    table.add_row("[bold]Chamber Pricing[/bold]", "")
    table.add_row("Monthly Fee", f"${roi.chamber_monthly_fee:,.2f} ({roi.chamber_fee_percent:.1f}% of savings)")
    table.add_row("", "")
    
    # Net benefit
    table.add_row("[bold]Net Benefit[/bold]", "")
    table.add_row("Net Monthly Savings", f"[bold]${roi.net_monthly_savings:,.2f}[/bold]")
    table.add_row("Net Annual Savings", f"[bold]${roi.net_annual_savings:,.2f}[/bold]")
    table.add_row("ROI", f"[bold]{roi.roi_percent:.1f}%[/bold]")
    
    console.print(table)
    
    console.print(f"\n[bold green]💡 Chamber saves you ${roi.net_monthly_savings:,.2f}/month "
                 f"(${roi.net_annual_savings:,.2f}/year)[/bold green]")


def _display_roi_tiers(tiers):
    """Display ROI tiers in a formatted table."""
    console.print("\n[bold cyan]Chamber ROI by Spending Tier[/bold cyan]\n")
    
    table = Table(box=box.ROUNDED)
    table.add_column("Monthly Spend", style="cyan", justify="right")
    table.add_column("Monthly Savings", style="green", justify="right")
    table.add_column("Annual Savings", style="green", justify="right")
    table.add_column("Chamber Fee", style="yellow", justify="right")
    table.add_column("Net Monthly", style="bold green", justify="right")
    table.add_column("ROI", style="magenta", justify="right")
    
    for tier_label, roi in tiers.items():
        table.add_row(
            tier_label,
            f"${roi.monthly_savings:,.0f}",
            f"${roi.annual_savings:,.0f}",
            f"${roi.chamber_monthly_fee:,.0f}",
            f"${roi.net_monthly_savings:,.0f}",
            f"{roi.roi_percent:.0f}%",
        )
    
    console.print(table)


if __name__ == "__main__":
    app()
