"""
JSON Schema Validation Service

Validates JSON MRF files against CMS schemas using jsonschema.
"""
import json
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
import jsonschema
from jsonschema import Draft7Validator, ValidationError


def load_cms_schemas() -> Dict[str, Dict[str, Any]]:
    """
    Load CMS JSON schemas from the schemas directory.
    
    Returns:
        Dictionary mapping schema names to schema definitions
    """
    schemas = {}
    schemas_dir = Path(__file__).parent.parent / "schemas" / "cms" / "json"
    
    if not schemas_dir.exists():
        # Return empty dict if schemas directory doesn't exist yet
        return schemas
    
    for schema_file in schemas_dir.glob("*.json"):
        try:
            with open(schema_file, 'r', encoding='utf-8') as f:
                schema_data = json.load(f)
                schema_name = schema_file.stem
                schemas[schema_name] = schema_data
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load schema {schema_file}: {e}")
    
    return schemas


def validate_json_mrf(file_content: bytes, filename: str) -> Dict[str, Any]:
    """
    Validate JSON MRF file against appropriate CMS schema.
    
    Args:
        file_content: Raw bytes of the JSON file
        filename: Original filename for context
        
    Returns:
        Validation result dict
    """
    try:
        # Parse JSON
        json_data = json.loads(file_content.decode('utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        return {
            "rule": "json_schema",
            "status": "fail", 
            "path": "$",
            "message": f"Invalid JSON: {str(e)}",
            "schema": None,
            "line_hint": None
        }
    
    # Load available schemas
    schemas = load_cms_schemas()
    
    if not schemas:
        # No schemas available - basic JSON validation passed
        return {
            "rule": "json_schema",
            "status": "pass",
            "path": "$", 
            "message": "JSON is valid (no schema available for validation)",
            "schema": None,
            "line_hint": None
        }
    
    # Try to determine the appropriate schema based on JSON structure
    schema_name = _detect_schema_type(json_data, schemas)
    
    if not schema_name or schema_name not in schemas:
        return {
            "rule": "json_schema", 
            "status": "fail",
            "path": "$",
            "message": f"No appropriate schema found for file structure",
            "schema": None,
            "line_hint": None
        }
    
    schema = schemas[schema_name]
    
    # Validate against schema
    try:
        validator = Draft7Validator(schema)
        errors = sorted(validator.iter_errors(json_data), key=lambda e: e.path)
        
        if not errors:
            return {
                "rule": "json_schema",
                "status": "pass",
                "path": "$",
                "message": "Validates against schema",
                "schema": f"{schema_name}.schema.json",
                "line_hint": None
            }
        else:
            # Return first error with path
            error = errors[0]
            path = "$" + "".join(f"[{repr(part)}]" for part in error.absolute_path)
            
            return {
                "rule": "json_schema",
                "status": "fail",
                "path": path,
                "message": error.message,
                "schema": f"{schema_name}.schema.json", 
                "line_hint": None  # Could be enhanced to provide line numbers
            }
            
    except jsonschema.exceptions.SchemaError as e:
        return {
            "rule": "json_schema",
            "status": "fail",
            "path": "$",
            "message": f"Schema error: {str(e)}",
            "schema": f"{schema_name}.schema.json",
            "line_hint": None
        }


def _detect_schema_type(json_data: Dict[str, Any], schemas: Dict[str, Dict[str, Any]]) -> Optional[str]:
    """
    Detect which schema to use based on JSON structure.
    
    Args:
        json_data: Parsed JSON data
        schemas: Available schema definitions
        
    Returns:
        Schema name to use, or None if no match
    """
    # Simple heuristics based on common MRF structures
    
    if "in_network" in json_data:
        # Look for in-network rates schema
        for schema_name in schemas:
            if "in-network" in schema_name.lower() or "in_network" in schema_name.lower():
                return schema_name
    
    if "provider_references" in json_data:
        # Look for provider references schema
        for schema_name in schemas:
            if "provider" in schema_name.lower():
                return schema_name
                
    # Default to first available schema if structure-based detection fails
    if schemas:
        return list(schemas.keys())[0]
    
    return None
