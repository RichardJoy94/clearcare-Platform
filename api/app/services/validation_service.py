"""
Main Validation Service

Orchestrates CSV header sniffing, validation, and response formatting.
"""
import pandas as pd
import io
import json
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import uuid

from .csv_header_sniffer import sniff_csv_header
from .csv_validator import check_csv_headers
from .json_validator import validate_json_mrf
from .response_formatter import format_validation_response, create_check_result
from ..schemas import ValidationResult, ValidationSummary, ValidationIssue


def run_validation(file_content: bytes, filename: str) -> Dict[str, Any]:
    """
    Run complete validation process on uploaded file.
    
    Args:
        file_content: Raw bytes of the file
        filename: Original filename
        
    Returns:
        Tuple of (validation_result, header_row, headers_detected, csv_profile)
    """
    file_ext = Path(filename).suffix.lower()
    checks = []
    csv_profile = None
    header_row = None
    headers_detected = None
    
    if file_ext == '.csv':
        # CSV validation pipeline
        header_row, headers_detected = sniff_csv_header(file_content)
        
        if header_row >= 0 and headers_detected:
            # Validate headers against CMS templates
            header_check = check_csv_headers(headers_detected, header_row)
            checks.append(header_check)
            
            csv_profile = header_check.get("detected_profile")
            
            # Run additional CSV validation if headers are valid
            if header_check["status"] == "pass":
                # Here you would run additional CSV data validation
                # For now, we'll add a basic data validation check
                data_check = validate_csv_data(file_content, headers_detected, header_row)
                checks.append(data_check)
        else:
            # No valid headers found
            checks.append(create_check_result(
                "required_columns",
                "fail",
                "No valid header row found",
                missing=["headers"],
                present=[],
                detected_profile="unknown",
                header_row=None
            ))
    
    elif file_ext == '.json':
        # JSON validation
        json_check = validate_json_mrf(file_content, filename)
        checks.append(json_check)
    
    else:
        # Unsupported file type
        checks.append(create_check_result(
            "file_type",
            "fail",
            f"Unsupported file type: {file_ext}",
            supported_types=[".csv", ".json"]
        ))
    
    # Format the response
    result = format_validation_response(
        checks=checks,
        csv_profile=csv_profile,
        header_row=header_row
    )
    
    return result, header_row, headers_detected, csv_profile


async def run_validation_async(
    file_content: bytes, 
    filename: str, 
    tenant_id: str, 
    file_id: uuid.UUID = None,
    run_id: uuid.UUID = None,
    options: dict = None
) -> ValidationResult:
    """
    Run complete validation process on uploaded file and return new ValidationResult format.
    
    Args:
        file_content: Raw bytes of the file
        filename: Original filename
        tenant_id: Tenant ID for context
        file_id: File ID (optional)
        run_id: Run ID (optional)
        options: Validation options (optional)
        
    Returns:
        ValidationResult with new schema format
    """
    file_ext = Path(filename).suffix.lower()
    issues = []
    csv_profile = None
    header_row = None
    headers_detected = []
    records_checked = 0
    errors = 0
    warnings = 0
    
    try:
        if file_ext == '.csv':
            # CSV validation pipeline
            header_row, headers_detected = sniff_csv_header(file_content)
            
            if header_row >= 0 and headers_detected:
                # Validate headers against CMS templates
                header_check = check_csv_headers(headers_detected, header_row)
                
                if header_check["status"] == "pass":
                    csv_profile = header_check.get("detected_profile")
                    
                    # Count records
                    try:
                        df = pd.read_csv(
                            io.BytesIO(file_content),
                            skiprows=header_row,
                            encoding='utf-8',
                            on_bad_lines='skip'
                        )
                        records_checked = len(df)
                    except Exception as e:
                        issues.append(ValidationIssue(
                            row=None,
                            column=None,
                            code="data_parsing",
                            message=f"Failed to parse CSV data: {str(e)}",
                            rule="data_parsing",
                            severity="error"
                        ))
                        errors += 1
                    
                    # Run additional CSV data validation
                    data_check = validate_csv_data(file_content, headers_detected, header_row)
                    if data_check["status"] == "fail":
                        issues.append(ValidationIssue(
                            row=None,
                            column=None,
                            code="data_validation",
                            message=data_check.get("message", "Data validation failed"),
                            rule="data_validation",
                            severity="error"
                        ))
                        errors += 1
                else:
                    issues.append(ValidationIssue(
                        row=header_row,
                        column=None,
                        code="header_validation",
                        message=header_check.get("message", "Header validation failed"),
                        rule="header_validation",
                        severity="error",
                        context={
                            "expected": header_check.get("expected"),
                            "actual": header_check.get("actual")
                        }
                    ))
                    errors += 1
            else:
                issues.append(ValidationIssue(
                    row=None,
                    column=None,
                    code="no_headers",
                    message="No valid header row found",
                    rule="header_detection",
                    severity="error"
                ))
                errors += 1
        
        elif file_ext == '.json':
            # JSON validation
            json_check = validate_json_mrf(file_content, filename)
            if json_check["status"] == "pass":
                csv_profile = "cms_json"
                # For JSON, we'll count the number of records in the array
                try:
                    data = json.loads(file_content.decode('utf-8'))
                    if isinstance(data, list):
                        records_checked = len(data)
                    else:
                        records_checked = 1
                except Exception as e:
                    issues.append(ValidationIssue(
                        row=None,
                        column=None,
                        code="json_parsing",
                        message=f"Failed to parse JSON: {str(e)}",
                        rule="json_parsing",
                        severity="error"
                    ))
                    errors += 1
            else:
                issues.append(ValidationIssue(
                    row=None,
                    column=None,
                    code="json_validation",
                    message=json_check.get("message", "JSON validation failed"),
                    rule="json_validation",
                    severity="error"
                ))
                errors += 1
        
        else:
            issues.append(ValidationIssue(
                row=None,
                column=None,
                code="unsupported_file_type",
                message=f"Unsupported file type: {file_ext}",
                rule="file_type_validation",
                severity="error",
                context={"expected": ".csv or .json"}
            ))
            errors += 1
    
    except Exception as e:
        issues.append(ValidationIssue(
            row=None,
            column=None,
            code="validation_error",
            message=f"Validation process failed: {str(e)}",
            rule="validation_process",
            severity="error"
        ))
        errors += 1
    
    # Calculate summary statistics
    by_severity = {"error": 0, "warning": 0, "info": 0}
    by_rule = {}
    
    for issue in issues:
        by_severity[issue.severity] = by_severity.get(issue.severity, 0) + 1
        by_rule[issue.rule] = by_rule.get(issue.rule, 0) + 1
    
    # Create profile
    profile = None
    if csv_profile:
        format_mapping = {
            "cms_csv_tall": "CSV_TALL",
            "cms_csv_wide": "CSV_WIDE", 
            "cms_json": "JSON"
        }
        profile = {
            "format": format_mapping.get(csv_profile, "CSV_TALL"),
            "header_row": header_row,
            "columns": headers_detected
        }
    
    # Create summary
    summary = ValidationSummary(
        file_id=str(file_id) if file_id else None,
        run_id=str(run_id) if run_id else None,
        profile=profile,
        totals={
            "total": len(issues),
            "errors": by_severity["error"],
            "warnings": by_severity["warning"], 
            "infos": by_severity["info"]
        },
        by_severity=by_severity,
        by_rule=by_rule,
        records_checked=records_checked
    )
    
    # Create result
    result = ValidationResult(
        ok=errors == 0,
        summary=summary,
        issues=issues,
        run_id=run_id
    )
    
    return result


def validate_csv_data(file_content: bytes, headers: List[str], skip_rows: int) -> Dict[str, Any]:
    """
    Validate CSV data content (beyond headers).
    
    Args:
        file_content: Raw bytes of CSV file
        headers: Detected headers
        skip_rows: Number of rows to skip for header
        
    Returns:
        Data validation check result
    """
    try:
        # Read CSV with proper header detection
        df = pd.read_csv(
            io.BytesIO(file_content),
            skiprows=skip_rows,
            encoding='utf-8',
            on_bad_lines='skip'  # Skip problematic lines
        )
        
        # Basic data validation checks
        issues = []
        
        # Check for empty rows
        if df.empty:
            issues.append("File contains no data rows")
        
        # Check for completely empty columns
        empty_cols = df.columns[df.isnull().all()].tolist()
        if empty_cols:
            issues.append(f"Empty columns: {empty_cols}")
        
        if issues:
            return create_check_result(
                "data_validation",
                "fail",
                "; ".join(issues),
                empty_columns=empty_cols if empty_cols else []
            )
        else:
            return create_check_result(
                "data_validation",
                "pass",
                "CSV data structure is valid",
                row_count=len(df)
            )
            
    except Exception as e:
        return create_check_result(
            "data_validation",
            "fail",
            f"Error reading CSV data: {str(e)}"
        )


def read_csv_with_headers(file_content: bytes, headers: List[str], skip_rows: int) -> Optional[pd.DataFrame]:
    """
    Read CSV file with detected headers and skip rows.
    
    Args:
        file_content: Raw bytes of CSV file
        headers: Detected header names
        skip_rows: Number of rows to skip
        
    Returns:
        pandas DataFrame or None if error
    """
    try:
        df = pd.read_csv(
            io.BytesIO(file_content),
            skiprows=skip_rows,
            header=0,
            names=headers if skip_rows > 0 else None,
            encoding='utf-8',
            on_bad_lines='skip'
        )
        return df
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return None
