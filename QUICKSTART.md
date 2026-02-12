# Chamber GPU Cost Calculator - Quick Start

## Installation

```bash
cd /Users/chambie/.openclaw/workspace/chamber-cost-calculator

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install package
pip install -e ".[dev]"
```

## Run Tests

```bash
# All tests with coverage
pytest -v

# Quick test
pytest
```

**Test Results:** ✅ 55/55 tests passing

## Try the Demo

```bash
python examples/demo.py
```

The demo showcases:
- Cost calculation for specific GPU configurations
- Comparison across providers and pricing models
- ROI analysis for Chamber optimization
- Savings by spending tier
- GPU type comparison

## CLI Examples

```bash
# Calculate cost
chamber-cost calculate --provider aws --gpu H100 --num-gpus 8 --hours 100

# Compare all options
chamber-cost compare --gpu H100 --num-gpus 8 --hours 100

# Calculate ROI
chamber-cost roi --spend 100000 --current-util 40 --target-util 80

# Show ROI tiers
chamber-cost roi-tiers

# Generate report
chamber-cost report --gpu H100 --num-gpus 8 --hours 100 --format markdown
```

## API Server

```bash
# Start API server
uvicorn chamber_cost.api:app --reload

# Visit docs
open http://localhost:8000/docs
```

## Python Usage

```python
from chamber_cost import CostCalculator, ROICalculator
from chamber_cost.calculator import Provider, GPUType, PricingModel

# Calculate cost
calc = CostCalculator()
result = calc.calculate_cost(
    provider=Provider.AWS,
    gpu_type=GPUType.H100,
    num_gpus=8,
    duration_hours=100,
    pricing_model=PricingModel.ON_DEMAND,
)
print(f"Cost: ${result.total_cost:,.2f}")

# Calculate ROI
roi_calc = ROICalculator()
roi = roi_calc.calculate_roi(
    current_monthly_spend=100000,
    current_utilization=40.0,
    target_utilization=80.0,
)
print(f"Monthly savings: ${roi.net_monthly_savings:,.2f}")
```

## Key Features

✅ Multi-cloud support (AWS, GCP, Azure)  
✅ Latest GPUs (A100, H100, H200, B200)  
✅ All pricing models (on-demand, reserved, spot)  
✅ ROI calculator (40% → 80% utilization)  
✅ CLI + REST API + Python library  
✅ Report generation (JSON, CSV, Markdown)  
✅ Production-quality (96%+ test coverage)  
✅ Real pricing data (Feb 2026)  

## What's Included

```
chamber-cost-calculator/
├── src/chamber_cost/        # Core package
│   ├── calculator.py         # Cost calculation engine
│   ├── roi.py               # ROI calculator
│   ├── cli.py               # CLI interface
│   ├── api.py               # REST API
│   ├── reports.py           # Report generation
│   └── pricing/             # Cloud pricing data
├── tests/                   # 55 comprehensive tests
├── examples/                # Demo scripts
├── README.md                # Full documentation
└── pyproject.toml          # Project config
```

## Next Steps

1. ✅ **Tests pass** - All 55 tests passing
2. ✅ **Demo works** - Try `python examples/demo.py`
3. ✅ **CLI works** - Try `chamber-cost --help`
4. 📝 **Customize** - Update pricing data in `src/chamber_cost/pricing/`
5. 🚀 **Deploy** - Package with `python -m build` or deploy API

---

**Chamber (YC W26)** - Autopilot for AI Infrastructure  
https://usechamber.io
