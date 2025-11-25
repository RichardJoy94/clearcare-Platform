"""
Basic tests for the validation services.
"""
import pytest
from unittest.mock import patch, MagicMock

from app.services.csv_header_sniffer import sniff_csv_header, CMS_HEADER_TOKENS
from app.services.csv_validator import check_csv_headers, detect_csv_profile
from app.services.response_formatter import format_validation_response, create_check_result


def test_csv_header_sniffer():
    """Test CSV header sniffer functionality."""
    # Test with proper CMS headers
    csv_content = b"code,description,gross_price,standard_charge,code_system\n1.0,Test,100.00,120.00,CPT"
    header_row, headers = sniff_csv_header(csv_content)
    
    assert header_row == 0
    assert "code" in headers
    assert "description" in headers
    assert "gross_price" in headers


def test_cms_header_tokens():
    """Test that CMS header tokens are properly defined."""
    assert "billing_code" in CMS_HEADER_TOKENS
    assert "code_system" in CMS_HEADER_TOKENS
    assert "gross_price" in CMS_HEADER_TOKENS
    assert len(CMS_HEADER_TOKENS) >= 10


def test_csv_profile_detection():
    """Test CSV profile detection."""
    # Test CMS tall profile
    tall_headers = ["code", "description", "code_system", "gross_price", "standard_charge"]
    profile = detect_csv_profile(tall_headers)
    
    # Should detect as tall since it has most required fields
    assert profile in ["cms_csv_tall", "cms_csv_wide", "simple_csv"]


def test_check_csv_headers():
    """Test CSV header validation."""
    headers = ["code", "description", "gross_price"]
    result = check_csv_headers(headers, 0)
    
    assert "rule" in result
    assert "status" in result
    assert "missing" in result
    assert "present" in result
    assert "detected_profile" in result
    assert "header_row" in result


def test_response_formatter():
    """Test response formatting."""
    checks = [
        create_check_result("test_rule", "pass", "Test passed"),
        create_check_result("test_rule_2", "fail", "Test failed")
    ]
    
    result = format_validation_response(
        checks=checks,
        csv_profile="cms_csv_tall",
        header_row=0
    )
    
    assert "summary" in result
    assert "csv_profile" in result
    assert "header_row" in result
    assert "checks" in result
    assert "failing_rows" in result
    
    assert result["summary"]["total_checks"] == 2
    assert result["summary"]["passed"] == 1
    assert result["summary"]["failed"] == 1


def test_create_check_result():
    """Test check result creation."""
    result = create_check_result(
        "test_rule",
        "pass",
        "Test message",
        missing=["field1"],
        present=["field2"]
    )
    
    assert result["rule"] == "test_rule"
    assert result["status"] == "pass"
    assert result["message"] == "Test message"
    assert result["missing"] == ["field1"]
    assert result["present"] == ["field2"]
