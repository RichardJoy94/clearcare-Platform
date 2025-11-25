#!/usr/bin/env python3
"""
CMS Schema Vendor Script

Fetches JSON schemas and CSV templates from CMSgov/hospital-price-transparency
and writes them to api/app/schemas/cms/ with version tracking.
"""
import os
import json
import hashlib
import requests
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
import sys


# Target schemas to fetch from the CMSgov repository
TARGET_SCHEMAS = [
    # JSON schemas for MRF validation
    "schema/in-network-rates.schema.json",
    "schema/provider-references.schema.json", 
    "schema/mrf-preamble.schema.json",
    
    # CSV templates if available
    "schema/csv-tall-template.csv",
    "schema/csv-wide-template.csv",
]

# Base URLs for the CMSgov repository
CMS_REPO_BASE = "https://raw.githubusercontent.com/CMSgov/hospital-price-transparency"
DEFAULT_BRANCH = "main"  # Update to the default branch as needed


def fetch_latest_commit_info(repo_url: str = "https://api.github.com/repos/CMSgov/hospital-price-transparency") -> Dict[str, Any]:
    """Fetch the latest commit information from the CMSgov repository."""
    try:
        response = requests.get(f"{repo_url}/commits", timeout=30)
        response.raise_for_status()
        commits = response.json()
        
        if commits and len(commits) > 0:
            latest = commits[0]
            return {
                "commit_hash": latest["sha"],
                "date": latest["commit"]["committer"]["date"][:10],  # YYYY-MM-DD
                "commit_message": latest["commit"]["message"].split('\n')[0],  # First line
                "url": latest["html_url"]
            }
    except Exception as e:
        print(f"Warning: Could not fetch latest commit info: {e}")
        return {
            "commit_hash": "unknown",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "commit_message": "Unknown",
            "url": ""
        }


def fetch_file_content(url: str) -> str:
    """Fetch file content from URL with proper error handling."""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"Warning: Could not fetch {url}: {e}")
        return ""


def calculate_checksum(content: str) -> str:
    """Calculate SHA-256 checksum of content."""
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


def ensure_directory_structure(schemas_dir: Path):
    """Ensure the schemas directory structure exists."""
    schemas_dir.mkdir(parents=True, exist_ok=True)
    (schemas_dir / "json").mkdir(exist_ok=True)
    (schemas_dir / "csv").mkdir(exist_ok=True)


def fetch_and_save_schemas(schemas_dir: Path, commit_info: Dict[str, Any]) -> Dict[str, Any]:
    """Fetch schemas from CMSgov repo and save them locally."""
    results = {
        "fetched": [],
        "skipped": [],
        "checksums": {}
    }
    
    base_url = f"{CMS_REPO_BASE}/{commit_info['commit_hash']}"
    
    for schema_path in TARGET_SCHEMAS:
        file_url = f"{base_url}/{schema_path}"
        content = fetch_file_content(file_url)
        
        if not content:
            results["skipped"].append(schema_path)
            continue
        
        # Determine local path based on file type
        if schema_path.endswith('.json'):
            local_path = schemas_dir / "json" / Path(schema_path).name
        elif schema_path.endswith('.csv'):
            local_path = schemas_dir / "csv" / Path(schema_path).name
        else:
            # Generic location for other files
            local_path = schemas_dir / Path(schema_path).name
        
        # Save file content
        local_path.write_text(content, encoding='utf-8')
        
        # Calculate and store checksum
        checksum = calculate_checksum(content)
        results["checksums"][schema_path] = checksum
        results["fetched"].append(schema_path)
        
        print(f"✓ Fetched {schema_path} -> {local_path.relative_to(schemas_dir)}")
    
    return results


def update_version_file(schemas_dir: Path, commit_info: Dict[str, Any], results: Dict[str, Any]):
    """Update the version.json file with latest information."""
    version_data = {
        "updated_at": datetime.now().isoformat(),
        "commit_hash": commit_info["commit_hash"],
        "date": commit_info["date"],
        "commit_message": commit_info["commit_message"],
        "commit_url": commit_info["url"],
        "fetched_files": results["fetched"],
        "skipped_files": results["skipped"],
        "checksums": results["checksums"]
    }
    
    version_file = schemas_dir / "version.json"
    version_file.write_text(json.dumps(version_data, indent=2), encoding='utf-8')
    print(f"✓ Updated {version_file}")


def main():
    """Main function to orchestrate schema fetching."""
    # Determine the project root (go up from scripts/ to project root)
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    schemas_dir = project_root / "api" / "app" / "schemas" / "cms"
    
    print(f"Vendor CMS schemas from CMSgov/hospital-price-transparency")
    print(f"Target directory: {schemas_dir}")
    
    # Ensure directory structure exists
    ensure_directory_structure(schemas_dir)
    
    # Fetch latest commit information
    print("\nFetching latest commit information...")
    commit_info = fetch_latest_commit_info()
    print(f"Latest commit: {commit_info['commit_hash'][:8]} ({commit_info['date']})")
    
    # Fetch and save schemas
    print(f"\nFetching {len(TARGET_SCHEMAS)} schema files...")
    results = fetch_and_save_schemas(schemas_dir, commit_info)
    
    # Update version file
    update_version_file(schemas_dir, commit_info, results)
    
    # Summary
    print(f"\nSummary:")
    print(f"  Fetched: {len(results['fetched'])} files")
    if results['skipped']:
        print(f"  Skipped: {len(results['skipped'])} files")
        for skipped in results['skipped']:
            print(f"    - {skipped}")
    
    print(f"  Version: {commit_info['commit_hash'][:8]}-{commit_info['date']}")
    
    return len(results['fetched']) > 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
