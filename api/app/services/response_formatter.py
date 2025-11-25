"""
Response Formatter Service

Formats validation results into structured response format with summary,
checks, and failing rows.
"""
from typing import Dict, List, Any, Optional


def format_validation_response(
    checks: List[Dict[str, Any]],
    csv_profile: Optional[str] = None,
    header_row: Optional[int] = None,
    failing_rows: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Format validation results into structured response.
    
    Args:
        checks: List of validation check results
        csv_profile: Detected CSV profile type
        header_row: Detected header row index
        failing_rows: List of failing rows with details
        
    Returns:
        Formatted response dictionary
    """
    # Calculate summary statistics
    total_checks = len(checks)
    passed = sum(1 for check in checks if check.get("status") == "pass")
    failed = sum(1 for check in checks if check.get("status") == "fail")
    errors = sum(1 for check in checks if check.get("status") == "fail" and check.get("rule") in ["required_columns", "json_schema"])
    
    # Limit failing rows to 5 per rule
    limited_failing_rows = _limit_failing_rows(failing_rows or [])
    
    return {
        "summary": {
            "total_checks": total_checks,
            "passed": passed,
            "failed": failed,
            "errors": errors
        },
        "csv_profile": csv_profile,
        "header_row": header_row,
        "checks": checks,
        "failing_rows": limited_failing_rows
    }


def _limit_failing_rows(failing_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Limit failing rows to maximum 5 per rule.
    
    Args:
        failing_rows: List of failing row details
        
    Returns:
        Limited list of failing rows
    """
    rule_counts = {}
    limited_rows = []
    
    for row in failing_rows:
        rule = row.get("rule", "unknown")
        if rule_counts.get(rule, 0) < 5:
            limited_rows.append(row)
            rule_counts[rule] = rule_counts.get(rule, 0) + 1
    
    return limited_rows


def create_check_result(
    rule: str,
    status: str,
    message: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Create a standardized check result.
    
    Args:
        rule: Rule name (e.g., "required_columns", "json_schema")
        status: "pass" or "fail"
        message: Optional error/warning message
        **kwargs: Additional fields specific to the rule
        
    Returns:
        Check result dictionary
    """
    result = {
        "rule": rule,
        "status": status
    }
    
    if message:
        result["message"] = message
    
    # Add any additional fields
    result.update(kwargs)
    
    return result


def extract_failing_rows_from_findings(findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Extract failing row information from validation findings.
    
    Args:
        findings: List of validation findings
        
    Returns:
        List of failing row details
    """
    failing_rows = []
    
    for finding in findings:
        if finding.get("level") == "error" and "row" in finding:
            failing_row = {
                "row_number": finding.get("row"),
                "rule": "data_validation",
                "field": finding.get("field"),
                "value": finding.get("value"),
                "message": finding.get("message"),
                "column_values": {}  # Could be populated with actual column data
            }
            failing_rows.append(failing_row)
    
    return failing_rows
