# Chamber GPU Cost Calculator

**Production-ready GPU cost calculator and ROI estimator for Chamber's AI infrastructure optimization platform.**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Chamber (YC W26) provides autopilot for AI infrastructure, helping enterprises maximize GPU utilization. This tool calculates GPU training costs across cloud providers and demonstrates the ROI from Chamber's optimization.

## 🚀 Features

- **Multi-Cloud Support**: Compare costs across AWS, GCP, and Azure
- **Latest GPU Types**: A100, H100, H200, B200 pricing data
- **Flexible Pricing Models**: On-demand, reserved (1yr/3yr), and spot pricing
- **ROI Calculator**: Show savings from improved GPU utilization (40% → 80%)
- **Multiple Interfaces**: CLI, REST API, and Python library
- **Report Generation**: Export as JSON, CSV, or Markdown
- **Production Ready**: Comprehensive test coverage, type hints, documentation

## 📦 Installation

```bash
# Install from source
pip install -e .

# Install with dev dependencies
pip install -e ".[dev]"

# Or install from PyPI (once published)
pip install chamber-cost-calculator
```

## 🎯 Quick Start

### CLI Usage

```bash
# Calculate cost for specific configuration
chamber-cost calculate \
  --provider aws \
  --gpu H100 \
  --num-gpus 8 \
  --hours 100 \
  --pricing on_demand

# Compare all providers and pricing models
chamber-cost compare \
  --gpu H100 \
  --num-gpus 8 \
  --hours 100

# Calculate ROI from Chamber optimization
chamber-cost roi \
  --spend 100000 \
  --current-util 40 \
  --target-util 80

# Generate ROI tiers for sales demos
chamber-cost roi-tiers

# Generate report
chamber-cost report \
  --gpu H100 \
  --num-gpus 8 \
  --hours 100 \
  --format markdown \
  --output report.md
```

### Python Library

```python
from chamber_cost import CostCalculator, ROICalculator
from chamber_cost.calculator import Provider, GPUType, PricingModel

# Calculate specific cost
calculator = CostCalculator()
result = calculator.calculate_cost(
    provider=Provider.AWS,
    gpu_type=GPUType.H100,
    num_gpus=8,
    duration_hours=100,
    pricing_model=PricingModel.ON_DEMAND,
)
print(f"Total cost: ${result.total_cost:,.2f}")

# Compare across all providers
comparison = calculator.compare_all(
    gpu_type=GPUType.H100,
    num_gpus=8,
    duration_hours=100,
)
cheapest = comparison.get_cheapest()
print(f"Best option: {cheapest.provider} @ ${cheapest.total_cost:,.2f}")

# Calculate ROI
roi_calc = ROICalculator()
roi = roi_calc.calculate_roi(
    current_monthly_spend=100000,
    current_utilization=40.0,
    target_utilization=80.0,
)
print(f"Monthly savings: ${roi.net_monthly_savings:,.2f}")
print(f"Annual savings: ${roi.net_annual_savings:,.2f}")
```

### REST API

Start the API server:

```bash
# Run with uvicorn
uvicorn chamber_cost.api:app --reload

# Or use the Python module
python -m chamber_cost.api
```

Example API calls:

```bash
# Calculate cost
curl -X POST "http://localhost:8000/api/v1/calculate" \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "aws",
    "gpu_type": "H100",
    "num_gpus": 8,
    "duration_hours": 100,
    "pricing_model": "on_demand"
  }'

# Compare costs
curl -X POST "http://localhost:8000/api/v1/compare" \
  -H "Content-Type: application/json" \
  -d '{
    "gpu_type": "H100",
    "num_gpus": 8,
    "duration_hours": 100
  }'

# Calculate ROI
curl -X POST "http://localhost:8000/api/v1/roi" \
  -H "Content-Type: application/json" \
  -d '{
    "current_monthly_spend": 100000,
    "current_utilization": 40,
    "target_utilization": 80
  }'

# Get ROI tiers
curl "http://localhost:8000/api/v1/roi/tiers"

# Generate report
curl -X POST "http://localhost:8000/api/v1/report?format=markdown" \
  -H "Content-Type: application/json" \
  -d '{
    "gpu_type": "H100",
    "num_gpus": 8,
    "duration_hours": 100
  }'
```

API documentation available at: http://localhost:8000/docs

## 💰 GPU Pricing Data

Current pricing includes (as of Feb 2026):

| GPU Type | Memory | AWS Instance | GCP Instance | Azure Instance |
|----------|--------|--------------|--------------|----------------|
| A100 | 40GB | p4d.24xlarge | a2-ultragpu-8g | Standard_ND96asr_v4 |
| H100 | 80GB | p5.48xlarge | a3-highgpu-8g | Standard_ND96isr_H100_v5 |
| H200 | 141GB | p5e.48xlarge | a3-megagpu-8g | Standard_ND96isr_H200_v5 |
| B200 | 192GB | p6.48xlarge | a4-ultragpu-8g | Standard_ND96isr_B200_v6 |

All instances configured with 8 GPUs per instance.

## 📊 ROI Analysis

Chamber improves GPU utilization from industry average (~40%) to optimized levels (~80%), effectively doubling the value of your GPU infrastructure.

### Example ROI Calculation

**Current State:**
- Monthly GPU spend: $100,000
- GPU utilization: 40%

**With Chamber:**
- Target utilization: 80%
- Monthly savings: $50,000
- Chamber fee (15%): $7,500
- **Net monthly savings: $42,500**
- **Annual savings: $510,000**
- **ROI: 567%**

### ROI by Spending Tier

| Monthly Spend | Monthly Savings | Chamber Fee | Net Savings | Annual Savings |
|--------------|-----------------|-------------|-------------|----------------|
| $10,000 | $5,000 | $750 | $4,250 | $51,000 |
| $50,000 | $25,000 | $3,750 | $21,250 | $255,000 |
| $100,000 | $50,000 | $7,500 | $42,500 | $510,000 |
| $500,000 | $250,000 | $37,500 | $212,500 | $2,550,000 |
| $1,000,000 | $500,000 | $75,000 | $425,000 | $5,100,000 |

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=chamber_cost --cov-report=html

# Run specific test file
pytest tests/test_calculator.py

# Run with verbose output
pytest -v
```

All tests are production-quality with comprehensive edge case coverage.

## 📁 Project Structure

```
chamber-cost-calculator/
├── src/chamber_cost/
│   ├── __init__.py          # Package initialization
│   ├── calculator.py        # Cost calculation engine
│   ├── roi.py              # ROI calculator
│   ├── cli.py              # CLI interface (Typer)
│   ├── api.py              # REST API (FastAPI)
│   ├── reports.py          # Report generation
│   └── pricing/            # Cloud provider pricing data
│       ├── __init__.py
│       ├── aws.py
│       ├── gcp.py
│       └── azure.py
├── tests/                   # Comprehensive test suite
│   ├── test_calculator.py
│   ├── test_roi.py
│   ├── test_api.py
│   └── test_reports.py
├── pyproject.toml          # Project configuration
└── README.md               # This file
```

## 🔧 Development

```bash
# Install in development mode
pip install -e ".[dev]"

# Format code
black src tests

# Lint code
ruff check src tests

# Type checking
mypy src

# Run tests with coverage
pytest --cov=chamber_cost --cov-report=term-missing
```

## 📚 API Reference

### CostCalculator

Calculate GPU training costs across cloud providers.

```python
calculator = CostCalculator()

# Single calculation
result = calculator.calculate_cost(
    provider=Provider.AWS,
    gpu_type=GPUType.H100,
    num_gpus=8,
    duration_hours=100,
    pricing_model=PricingModel.ON_DEMAND,
)

# Compare all options
comparison = calculator.compare_all(
    gpu_type=GPUType.H100,
    num_gpus=8,
    duration_hours=100,
)

# Calculate monthly cost
monthly_cost = calculator.calculate_monthly_cost(
    provider=Provider.AWS,
    gpu_type=GPUType.H100,
    num_gpus=8,
    utilization_percent=80.0,
)
```

### ROICalculator

Calculate ROI from Chamber's optimization.

```python
roi_calc = ROICalculator()

# Basic ROI calculation
roi = roi_calc.calculate_roi(
    current_monthly_spend=100000,
    current_utilization=40.0,
    target_utilization=80.0,
    chamber_fee_percent=15.0,
)

# Detailed ROI with specific GPU config
roi = roi_calc.calculate_roi_detailed(
    provider=Provider.AWS,
    gpu_type=GPUType.H100,
    num_gpus=8,
    pricing_model=PricingModel.ON_DEMAND,
)

# Generate ROI tiers
tiers = roi_calc.generate_roi_tiers()
```

### ReportGenerator

Generate reports in various formats.

```python
from chamber_cost.reports import ReportGenerator

report_gen = ReportGenerator()

# Generate reports
json_report = report_gen.generate_json(comparison)
csv_report = report_gen.generate_csv(comparison)
md_report = report_gen.generate_markdown(comparison)
```

## 🌐 REST API Endpoints

- `GET /` - API information
- `GET /health` - Health check
- `POST /api/v1/calculate` - Calculate cost
- `POST /api/v1/compare` - Compare costs
- `POST /api/v1/roi` - Calculate ROI
- `POST /api/v1/roi/detailed` - Detailed ROI
- `GET /api/v1/roi/tiers` - ROI tiers
- `POST /api/v1/report` - Generate report
- `GET /api/v1/pricing` - Get pricing data

Full API documentation: http://localhost:8000/docs

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`pytest`)
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## 📄 License

MIT License - see LICENSE file for details

## 🔗 Links

- **Chamber Website**: https://usechamber.io
- **Documentation**: https://docs.usechamber.io
- **YC Profile**: https://www.ycombinator.com/companies/chamber

## 💬 Support

- Email: hello@usechamber.io
- Twitter: @usechamber
- Discord: https://discord.gg/chamber

---

**Built with ❤️ by Chamber (YC W26)**

*Autopilot for AI Infrastructure - Maximize Your GPU Utilization*
