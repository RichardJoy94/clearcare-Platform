"""
CSV Header Sniffer Service

Reads only the first ~150KB of a CSV file to find the real header row
using CMS-known header tokens and heuristics.
"""
import io
import csv
from typing import Tuple, List, Optional


# CMS-known header tokens (case-insensitive)
CMS_HEADER_TOKENS = {
    "billing_code",
    "billing_code_type", 
    "description",
    "standard_charge",
    "payer",
    "code",
    "code_system",
    "gross_price",
    "cash_price",
    "date"
}


def sniff_csv_header(file_content: bytes, max_bytes: int = 150000) -> Tuple[int, List[str]]:
    """
    Sniff the CSV file to find the real header row.
    
    Args:
        file_content: Raw bytes of the CSV file
        max_bytes: Maximum bytes to read from the beginning (default 150KB)
    
    Returns:
        Tuple of (header_row_index, headers_lowercased)
        header_row_index is 0-based, or -1 if no valid header found
    """
    # Read only the first max_bytes
    sample_content = file_content[:max_bytes]
    
    try:
        # Decode as UTF-8, fallback to other encodings if needed
        text_content = _decode_text(sample_content)
    except UnicodeDecodeError:
        # If we can't decode, return first row as header
        return 0, []
    
    # Split into lines and process
    lines = text_content.split('\n')
    
    # Try to find the header row by looking for CMS-known tokens
    for row_idx, line in enumerate(lines):
        if not line.strip():
            continue
            
        # Parse the CSV row manually to avoid issues with incomplete files
        try:
            reader = csv.reader(io.StringIO(line))
            headers = next(reader)
            
            if not headers:
                continue
                
            # Convert headers to lowercase for comparison
            headers_lower = [h.strip().lower() for h in headers if h.strip()]
            
            # Count CMS-known tokens in this row
            cms_token_count = len(set(headers_lower) & CMS_HEADER_TOKENS)
            
            # Accept first row with 3+ CMS-known tokens
            if cms_token_count >= 3:
                return row_idx, headers_lower
                
        except (csv.Error, StopIteration):
            continue
    
    # If no CMS header found, return first non-empty row as header
    for row_idx, line in enumerate(lines):
        if line.strip():
            try:
                reader = csv.reader(io.StringIO(line))
                headers = next(reader)
                headers_lower = [h.strip().lower() for h in headers if h.strip()]
                return row_idx, headers_lower
            except (csv.Error, StopIteration):
                continue
    
    # Fallback: return empty
    return -1, []


def _decode_text(content: bytes) -> str:
    """Decode bytes to text, trying multiple encodings."""
    encodings = ['utf-8', 'utf-8-sig', 'latin1', 'cp1252']
    
    for encoding in encodings:
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    
    # Last resort: decode with errors='replace'
    return content.decode('utf-8', errors='replace')
