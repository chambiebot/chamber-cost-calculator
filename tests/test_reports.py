"""Tests for report generator module."""

import json
import csv
from io import StringIO

import pytest
from chamber_cost.reports import ReportGenerator
from chamber_cost.calculator import CostCalculator, GPUType


class TestReportGenerator:
    """Test suite for ReportGenerator class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.report_gen = ReportGenerator()
        self.calculator = CostCalculator()
        
        # Create a sample comparison for testing
        self.comparison = self.calculator.compare_all(
            gpu_type=GPUType.H100,
            num_gpus=8,
            duration_hours=100,
        )
    
    def test_generate_json(self):
        """Test JSON report generation."""
        report = self.report_gen.generate_json(self.comparison)
        
        assert isinstance(report, str)
        
        # Verify it's valid JSON
        data = json.loads(report)
        assert "results" in data
        assert "gpu_type" in data
        assert data["gpu_type"] == "H100"
    
    def test_json_report_structure(self):
        """Test JSON report has correct structure."""
        report = self.report_gen.generate_json(self.comparison)
        data = json.loads(report)
        
        assert "results" in data
        assert len(data["results"]) > 0
        
        # Check first result structure
        result = data["results"][0]
        assert "provider" in result
        assert "gpu_type" in result
        assert "total_cost" in result
        assert "pricing_model" in result
    
    def test_generate_csv(self):
        """Test CSV report generation."""
        report = self.report_gen.generate_csv(self.comparison)
        
        assert isinstance(report, str)
        assert "Provider" in report  # Header
        assert "Total Cost" in report  # Header
        
        # Verify it's valid CSV
        reader = csv.reader(StringIO(report))
        rows = list(reader)
        assert len(rows) > 1  # Header + data rows
    
    def test_csv_report_columns(self):
        """Test CSV report has all required columns."""
        report = self.report_gen.generate_csv(self.comparison)
        reader = csv.reader(StringIO(report))
        rows = list(reader)
        
        header = rows[0]
        expected_columns = [
            "Provider",
            "GPU Type",
            "Instance Type",
            "Pricing Model",
            "Num GPUs",
            "Duration Hours",
            "Hourly Rate",
            "Instances Needed",
            "GPUs per Instance",
            "Total Cost",
            "Cost per GPU-Hour",
        ]
        
        assert header == expected_columns
    
    def test_csv_report_data(self):
        """Test CSV report contains correct data."""
        report = self.report_gen.generate_csv(self.comparison)
        reader = csv.reader(StringIO(report))
        rows = list(reader)
        
        # Check data rows (skip header)
        data_rows = rows[1:]
        assert len(data_rows) == len(self.comparison.results)
        
        # Verify first data row
        first_row = data_rows[0]
        assert first_row[0] in ["aws", "gcp", "azure"]  # Provider
        assert first_row[1] == "H100"  # GPU Type
    
    def test_generate_markdown(self):
        """Test Markdown report generation."""
        report = self.report_gen.generate_markdown(self.comparison)
        
        assert isinstance(report, str)
        assert "# GPU Cost Comparison" in report
        assert "H100" in report
        assert "Best Option" in report
    
    def test_markdown_report_structure(self):
        """Test Markdown report has proper structure."""
        report = self.report_gen.generate_markdown(self.comparison)
        
        # Check for main sections
        assert "# GPU Cost Comparison" in report
        assert "## 💰 Best Option" in report
        assert "## Cost Comparison" in report
        assert "## Detailed Breakdown" in report
        
        # Check for table format
        assert "|" in report  # Markdown table
        assert "---" in report  # Table separator
    
    def test_markdown_best_option_highlighted(self):
        """Test that best option is highlighted in Markdown."""
        report = self.report_gen.generate_markdown(self.comparison)
        
        cheapest = self.comparison.get_cheapest()
        if cheapest:
            assert "**BEST**" in report
            assert f"${cheapest.total_cost:,.2f}" in report
    
    def test_markdown_footer(self):
        """Test Markdown report has proper footer."""
        report = self.report_gen.generate_markdown(self.comparison)
        
        assert "Chamber GPU Cost Calculator" in report
        assert "usechamber.io" in report
    
    def test_all_formats_include_all_results(self):
        """Test that all formats include all comparison results."""
        json_report = self.report_gen.generate_json(self.comparison)
        csv_report = self.report_gen.generate_csv(self.comparison)
        md_report = self.report_gen.generate_markdown(self.comparison)
        
        num_results = len(self.comparison.results)
        
        # JSON should have all results
        json_data = json.loads(json_report)
        assert len(json_data["results"]) == num_results
        
        # CSV should have all results (+ header row)
        csv_rows = list(csv.reader(StringIO(csv_report)))
        assert len(csv_rows) == num_results + 1
        
        # Markdown should mention all providers
        for result in self.comparison.results[:3]:  # Check first few
            assert result.provider.upper() in md_report
    
    def test_report_with_single_result(self):
        """Test report generation with single result."""
        from chamber_cost.calculator import Provider, PricingModel, ComparisonResult
        
        # Create comparison with single result
        single_result = self.calculator.calculate_cost(
            provider=Provider.AWS,
            gpu_type=GPUType.H100,
            num_gpus=8,
            duration_hours=100,
            pricing_model=PricingModel.ON_DEMAND,
        )
        
        comparison = ComparisonResult(
            gpu_type="H100",
            num_gpus=8,
            duration_hours=100,
        )
        comparison.add_result(single_result)
        
        # All formats should handle single result
        json_report = self.report_gen.generate_json(comparison)
        csv_report = self.report_gen.generate_csv(comparison)
        md_report = self.report_gen.generate_markdown(comparison)
        
        assert len(json.loads(json_report)["results"]) == 1
        assert len(list(csv.reader(StringIO(csv_report)))) == 2  # Header + 1 data row
        assert "AWS" in md_report
    
    def test_cost_formatting(self):
        """Test that costs are properly formatted in reports."""
        md_report = self.report_gen.generate_markdown(self.comparison)
        
        # Should have currency formatting
        assert "$" in md_report
        
        # Should have comma separators for large numbers
        if any(r.total_cost > 1000 for r in self.comparison.results):
            assert "," in md_report
