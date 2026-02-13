"""FastAPI REST API for Chamber GPU Cost Calculator."""

from typing import Optional, List
from enum import Enum

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

from .calculator import CostCalculator, Provider, GPUType, PricingModel, ComparisonResult
from .roi import ROICalculator
from .reports import ReportGenerator
from .batch import BatchEstimator
from .tracker import GPUHourTracker
from .anomaly import CostAnomalyDetector
from .leaderboard import SavingsLeaderboard

# API Models
class CostRequest(BaseModel):
    """Request model for cost calculation."""
    provider: Provider
    gpu_type: GPUType
    num_gpus: int = Field(gt=0, description="Number of GPUs")
    duration_hours: float = Field(gt=0, description="Training duration in hours")
    pricing_model: PricingModel = PricingModel.ON_DEMAND


class CompareRequest(BaseModel):
    """Request model for cost comparison."""
    gpu_type: GPUType
    num_gpus: int = Field(gt=0, description="Number of GPUs")
    duration_hours: float = Field(gt=0, description="Training duration in hours")
    providers: Optional[List[Provider]] = None
    pricing_models: Optional[List[PricingModel]] = None


class ROIRequest(BaseModel):
    """Request model for ROI calculation."""
    current_monthly_spend: float = Field(gt=0, description="Current monthly GPU spend")
    current_utilization: float = Field(default=40.0, ge=0, le=100, description="Current utilization %")
    target_utilization: float = Field(default=80.0, ge=0, le=100, description="Target utilization %")
    chamber_fee_percent: float = Field(default=15.0, ge=0, le=100, description="Chamber fee %")
    gpu_type: Optional[str] = None
    provider: Optional[str] = None


class ROIDetailedRequest(BaseModel):
    """Request model for detailed ROI calculation."""
    provider: Provider
    gpu_type: GPUType
    num_gpus: int = Field(gt=0, description="Number of GPUs")
    pricing_model: PricingModel = PricingModel.ON_DEMAND
    current_utilization: float = Field(default=40.0, ge=0, le=100, description="Current utilization %")
    target_utilization: float = Field(default=80.0, ge=0, le=100, description="Target utilization %")
    chamber_fee_percent: float = Field(default=15.0, ge=0, le=100, description="Chamber fee %")


class MultiJobRequest(BaseModel):
    """Request model for multi-job cost estimation."""
    jobs: List[dict] = Field(description="List of job dicts with provider, gpu_type, num_gpus, duration_hours")


class UtilizationRequest(BaseModel):
    """Request model for Chamber utilization metrics."""
    current_monthly_spend: float = Field(gt=0)
    current_utilization: float = Field(default=40.0, ge=0, le=100)
    target_utilization: float = Field(default=80.0, ge=0, le=100)


class ReportFormat(str, Enum):
    """Report format options."""
    JSON = "json"
    CSV = "csv"
    MARKDOWN = "markdown"


# Initialize FastAPI app
app = FastAPI(
    title="Chamber GPU Cost Calculator API",
    description="Calculate GPU training costs and ROI for Chamber's optimization platform",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# v2 request models

class BatchEstimateRequest(BaseModel):
    """Request model for batch job estimation from text."""
    text: str = Field(description="JSON array or CSV text of jobs")


class TrackJobRequest(BaseModel):
    """Request model for tracking a new job."""
    job_id: str
    job_name: str
    team: str
    estimated_gpu_hours: float = Field(gt=0)
    estimated_cost: float = Field(gt=0)
    gpu_type: Optional[str] = ""
    provider: Optional[str] = ""
    num_gpus: Optional[int] = 0


class CompleteJobRequest(BaseModel):
    """Request model for completing a tracked job."""
    actual_gpu_hours: float = Field(gt=0)
    actual_cost: float = Field(gt=0)


class LeaderboardRequest(BaseModel):
    """Request model for leaderboard query."""
    top_n: Optional[int] = Field(default=None, ge=1)


# Initialize calculators
cost_calculator = CostCalculator()
roi_calculator = ROICalculator()
report_generator = ReportGenerator()
batch_estimator = BatchEstimator(cost_calculator)
gpu_tracker = GPUHourTracker()
anomaly_detector = CostAnomalyDetector(gpu_tracker)
savings_leaderboard = SavingsLeaderboard(gpu_tracker)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Chamber GPU Cost Calculator API",
        "version": "2.0.0",
        "docs": "/docs",
        "endpoints": {
            "calculate": "/api/v1/calculate",
            "compare": "/api/v1/compare",
            "roi": "/api/v1/roi",
            "roi_detailed": "/api/v1/roi/detailed",
            "roi_tiers": "/api/v1/roi/tiers",
            "report": "/api/v1/report",
            "pricing": "/api/v1/pricing",
            "batch_estimate": "/api/v2/batch/estimate",
            "batch_estimate_text": "/api/v2/batch/estimate-text",
            "batch_estimate_compare": "/api/v2/batch/estimate-compare",
            "tracker_jobs": "/api/v2/tracker/jobs",
            "tracker_summary": "/api/v2/tracker/summary",
            "anomalies": "/api/v2/anomalies",
            "leaderboard": "/api/v2/leaderboard",
        },
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/api/v1/calculate")
async def calculate_cost(request: CostRequest):
    """
    Calculate GPU training cost for a specific configuration.
    
    Returns detailed cost breakdown including total cost, hourly rates, and instance information.
    """
    try:
        result = cost_calculator.calculate_cost(
            provider=request.provider,
            gpu_type=request.gpu_type,
            num_gpus=request.num_gpus,
            duration_hours=request.duration_hours,
            pricing_model=request.pricing_model,
        )
        return result.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/compare")
async def compare_costs(request: CompareRequest):
    """
    Compare GPU costs across providers and pricing models.
    
    Returns comprehensive comparison with best option highlighted.
    """
    try:
        comparison = cost_calculator.compare_all(
            gpu_type=request.gpu_type,
            num_gpus=request.num_gpus,
            duration_hours=request.duration_hours,
            providers=request.providers,
            pricing_models=request.pricing_models,
        )
        return comparison.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/roi")
async def calculate_roi(request: ROIRequest):
    """
    Calculate ROI from Chamber's GPU utilization optimization.
    
    Shows potential savings from improving utilization (typically 40% → 80%).
    """
    try:
        result = roi_calculator.calculate_roi(
            current_monthly_spend=request.current_monthly_spend,
            current_utilization=request.current_utilization,
            target_utilization=request.target_utilization,
            chamber_fee_percent=request.chamber_fee_percent,
            gpu_type=request.gpu_type,
            provider=request.provider,
        )
        return result.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/roi/detailed")
async def calculate_roi_detailed(request: ROIDetailedRequest):
    """
    Calculate detailed ROI with specific GPU configuration.
    
    Provides ROI analysis based on actual GPU pricing and configuration.
    """
    try:
        result = roi_calculator.calculate_roi_detailed(
            provider=request.provider,
            gpu_type=request.gpu_type,
            num_gpus=request.num_gpus,
            pricing_model=request.pricing_model,
            current_utilization=request.current_utilization,
            target_utilization=request.target_utilization,
            chamber_fee_percent=request.chamber_fee_percent,
        )
        return result.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/v1/roi/tiers")
async def get_roi_tiers(
    current_utilization: float = Query(40.0, ge=0, le=100),
    target_utilization: float = Query(80.0, ge=0, le=100),
    chamber_fee_percent: float = Query(15.0, ge=0, le=100),
):
    """
    Get ROI analysis for different spending tiers.
    
    Shows savings potential across common spending levels ($10K, $50K, $100K, $500K, $1M/month).
    """
    try:
        results = roi_calculator.generate_roi_tiers(
            current_utilization=current_utilization,
            target_utilization=target_utilization,
            chamber_fee_percent=chamber_fee_percent,
        )
        return {tier: roi.to_dict() for tier, roi in results.items()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/report")
async def generate_report(
    request: CompareRequest,
    format: ReportFormat = Query(ReportFormat.JSON, description="Report format"),
):
    """
    Generate a cost comparison report in specified format.
    
    Supports JSON, CSV, and Markdown formats.
    """
    try:
        comparison = cost_calculator.compare_all(
            gpu_type=request.gpu_type,
            num_gpus=request.num_gpus,
            duration_hours=request.duration_hours,
            providers=request.providers,
            pricing_models=request.pricing_models,
        )
        
        if format == ReportFormat.JSON:
            return JSONResponse(content=comparison.to_dict())
        elif format == ReportFormat.CSV:
            content = report_generator.generate_csv(comparison)
            return PlainTextResponse(content=content, media_type="text/csv")
        elif format == ReportFormat.MARKDOWN:
            content = report_generator.generate_markdown(comparison)
            return PlainTextResponse(content=content, media_type="text/markdown")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/v1/pricing")
async def get_pricing_data(
    provider: Optional[Provider] = Query(None, description="Filter by provider"),
    gpu_type: Optional[GPUType] = Query(None, description="Filter by GPU type"),
):
    """
    Get raw pricing data from the calculator.
    
    Useful for building custom calculations or integrations.
    """
    try:
        pricing_data = {}
        
        providers = [provider] if provider else list(Provider)
        
        for p in providers:
            provider_data = cost_calculator.PRICING_DATA[p]
            
            if gpu_type:
                pricing_data[p.value] = {gpu_type.value: provider_data[gpu_type.value]}
            else:
                pricing_data[p.value] = provider_data
        
        return pricing_data
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/multi-job")
async def estimate_multi_job(request: MultiJobRequest):
    """Estimate total cost for multiple training jobs."""
    try:
        return cost_calculator.estimate_multi_job(request.jobs)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/utilization-metrics")
async def utilization_metrics(request: UtilizationRequest):
    """Get Chamber-specific utilization improvement metrics."""
    try:
        return roi_calculator.chamber_utilization_metrics(
            current_monthly_spend=request.current_monthly_spend,
            current_utilization=request.current_utilization,
            target_utilization=request.target_utilization,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── v2 endpoints ─────────────────────────────────────────────────────

@app.post("/api/v2/batch/estimate")
async def batch_estimate(request: MultiJobRequest):
    """Estimate cost for a batch of jobs (JSON list)."""
    try:
        return batch_estimator.estimate(request.jobs)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v2/batch/estimate-text")
async def batch_estimate_text(request: BatchEstimateRequest):
    """Parse pasted text (JSON or CSV) and estimate batch cost."""
    try:
        return batch_estimator.estimate_from_text(request.text)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v2/batch/estimate-compare")
async def batch_estimate_compare(request: MultiJobRequest):
    """Batch estimate with cheapest-provider comparison per job."""
    try:
        return batch_estimator.estimate_with_comparison(request.jobs)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v2/tracker/jobs")
async def track_job(request: TrackJobRequest):
    """Register a new job for GPU hour tracking."""
    try:
        job = gpu_tracker.add_job(
            job_id=request.job_id,
            job_name=request.job_name,
            team=request.team,
            estimated_gpu_hours=request.estimated_gpu_hours,
            estimated_cost=request.estimated_cost,
            gpu_type=request.gpu_type or "",
            provider=request.provider or "",
            num_gpus=request.num_gpus or 0,
        )
        return job.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v2/tracker/jobs/{job_id}/start")
async def start_tracked_job(job_id: str):
    """Mark a tracked job as running."""
    try:
        job = gpu_tracker.start_job(job_id)
        return job.to_dict()
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")


@app.post("/api/v2/tracker/jobs/{job_id}/complete")
async def complete_tracked_job(job_id: str, request: CompleteJobRequest):
    """Record actual hours/cost when a job completes."""
    try:
        job = gpu_tracker.complete_job(
            job_id=job_id,
            actual_gpu_hours=request.actual_gpu_hours,
            actual_cost=request.actual_cost,
        )
        return job.to_dict()
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")


@app.get("/api/v2/tracker/jobs")
async def list_tracked_jobs(
    team: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
):
    """List tracked jobs with optional team/status filter."""
    jobs = gpu_tracker.list_jobs(team=team, status=status)
    return [j.to_dict() for j in jobs]


@app.get("/api/v2/tracker/summary")
async def tracker_summary(team: Optional[str] = Query(None)):
    """Get summary statistics for tracked jobs."""
    return gpu_tracker.summary(team=team)


@app.get("/api/v2/tracker/teams")
async def tracker_team_comparison():
    """Compare estimation accuracy across teams."""
    return gpu_tracker.team_comparison()


@app.get("/api/v2/anomalies")
async def detect_anomalies(
    team: Optional[str] = Query(None),
    min_severity: str = Query("low"),
):
    """Detect cost anomalies in completed jobs."""
    anomalies = anomaly_detector.detect(team=team, min_severity=min_severity)
    return [a.to_dict() for a in anomalies]


@app.get("/api/v2/anomalies/summary")
async def anomaly_summary(team: Optional[str] = Query(None)):
    """Get anomaly summary counts by severity."""
    return anomaly_detector.summary(team=team)


@app.get("/api/v2/leaderboard")
async def get_leaderboard(top_n: Optional[int] = Query(None, ge=1)):
    """Get savings leaderboard ranking teams by savings achieved."""
    return savings_leaderboard.to_dict(top_n=top_n)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
