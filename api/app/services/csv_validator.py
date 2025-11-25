"""
CSV Validation Service

Validates CSV headers against CMS Tall/Wide templates and maps equivalent names.
"""
from typing import Dict, List, Optional, Any


# CMS CSV Template Mappings
CMS_TALL_TEMPLATE = {
    "required": [
        "code",
        "description", 
        "code_system",
        "gross_price",
        "standard_charge"
    ],
    "optional": [
        "billing_code",
        "billing_code_type",
        "payer",
        "cash_price",
        "date"
    ],
    "name_mappings": {
        "billing_code_type": ["billing_code_type", "code_type", "billing_type"],
        "standard_charge": ["standard_charge", "standard_price", "list_price"],
        "code_system": ["code_system", "code_set", "coding_system"],
        "gross_price": ["gross_price", "gross_cost", "price"],
    }
}

CMS_WIDE_TEMPLATE = {
    "required": [
        "code",
        "description",
        "code_system", 
        "gross_price"
    ],
    "optional": [
        "billing_code",
        "billing_code_type",
        "payer",
        "cash_price",
        "standard_charge",
        "date"
    ],
    "name_mappings": {
        "billing_code_type": ["billing_code_type", "code_type", "billing_type"],
        "standard_charge": ["standard_charge", "standard_price", "list_price"],
        "code_system": ["code_system", "code_set", "coding_system"],
        "gross_price": ["gross_price", "gross_cost", "price"],
    }
}


def detect_csv_profile(headers: List[str]) -> str:
    """
    Detect the CSV profile based on header analysis.
    
    Args:
        headers: List of lowercase header names
        
    Returns:
        Profile type: "cms_csv_tall", "cms_csv_wide", or "simple_csv"
    """
    header_set = set(headers)
    
    # Check for CMS tall template (more required fields)
    tall_required = set(CMS_TALL_TEMPLATE["required"])
    tall_matches = len(tall_required & header_set)
    
    # Check for CMS wide template (fewer required fields)  
    wide_required = set(CMS_WIDE_TEMPLATE["required"])
    wide_matches = len(wide_required & header_set)
    
    # Determine profile based on matches
    if tall_matches >= 4:  # Most required fields for tall
        return "cms_csv_tall"
    elif wide_matches >= 3:  # Most required fields for wide
        return "cms_csv_wide"
    else:
        return "simple_csv"


def check_csv_headers(headers: List[str], header_row: int = None) -> Dict[str, Any]:
    """
    Check CSV headers against CMS templates and return validation results.
    
    Args:
        headers: List of lowercase header names
        header_row: Detected header row index
        
    Returns:
        Validation result dict with required columns check
    """
    profile = detect_csv_profile(headers)
    header_set = set(headers)
    
    # Select template based on detected profile
    if profile == "cms_csv_tall":
        template = CMS_TALL_TEMPLATE
    elif profile == "cms_csv_wide":
        template = CMS_WIDE_TEMPLATE
    else:
        # For simple CSV, just check basic requirements
        return {
            "rule": "required_columns",
            "status": "pass",
            "missing": [],
            "present": headers,
            "detected_profile": profile,
            "header_row": header_row
        }
    
    # Map headers to standard names using the template mappings
    mapped_headers = set()
    for header in headers:
        mapped_headers.add(header)
        # Check if this header maps to any required fields
        for standard_name, variants in template["name_mappings"].items():
            if header in variants:
                mapped_headers.add(standard_name)
    
    # Find missing required columns
    missing_required = []
    for required_col in template["required"]:
        if required_col not in mapped_headers:
            missing_required.append(required_col)
    
    # Find present columns (including mapped ones)
    present_cols = []
    for header in headers:
        present_cols.append(header)
    
    # Return validation result
    return {
        "rule": "required_columns",
        "status": "fail" if missing_required else "pass",
        "missing": missing_required,
        "present": present_cols,
        "detected_profile": profile,
        "header_row": header_row
    }


def map_header_names(headers: List[str], template: Dict[str, Any]) -> List[str]:
    """
    Map header names to standard names using template mappings.
    
    Args:
        headers: Original header names
        template: CMS template with name_mappings
        
    Returns:
        List of mapped header names
    """
    mapped = []
    
    for header in headers:
        mapped_name = header
        
        # Check if this header maps to a standard name
        for standard_name, variants in template["name_mappings"].items():
            if header in variants:
                mapped_name = standard_name
                break
                
        mapped.append(mapped_name)
    
    return mapped
