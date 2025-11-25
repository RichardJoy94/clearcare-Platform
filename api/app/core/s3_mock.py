"""
Mock S3 service for testing without actual S3/MinIO.
"""
import uuid
from typing import Dict, Any
from ..core.config import settings

# In-memory storage for testing - global and persistent
_mock_storage: Dict[str, bytes] = {}

def get_s3_client():
    """Return a mock S3 client."""
    return None  # Not needed for mock

async def ensure_bucket_exists() -> bool:
    """Mock bucket existence check - always returns True."""
    print(f"[MOCK] Bucket '{settings.storage_bucket}' exists")
    return True

def build_tenant_prefix(tenant_id: str, filename: str) -> str:
    """Build tenant-prefixed S3 key."""
    return f"tenants/{tenant_id}/{filename}"

async def upload_file(
    file_obj, 
    tenant_id: str, 
    filename: str, 
    content_type: str = "application/octet-stream"
) -> Dict[str, Any]:
    """Mock file upload - stores in memory."""
    # Generate a mock S3 key
    s3_key = build_tenant_prefix(tenant_id, filename)
    print(f"[MOCK S3] Uploading file with key: {s3_key}")
    
    # Read file content
    if hasattr(file_obj, 'read'):
        file_content = file_obj.read()
    else:
        file_content = file_obj
    
    # Store in mock storage
    _mock_storage[s3_key] = file_content
    
    print(f"[MOCK] Uploaded file: {s3_key} ({len(file_content)} bytes)")
    
    return {
        "s3_key": s3_key,
        "bucket": settings.storage_bucket,
        "size": len(file_content),
        "content_type": content_type
    }

async def get_presigned_url(s3_key: str, expiration: int = 3600) -> str:
    """Mock presigned URL generation."""
    return f"http://mock-s3.example.com/{s3_key}?expires={expiration}"

async def download_file_stream(s3_key: str):
    """Mock file download - returns from memory storage."""
    print(f"[MOCK S3] Looking for file with key: {s3_key}")
    print(f"[MOCK S3] Available keys: {list(_mock_storage.keys())}")
    
    if s3_key not in _mock_storage:
        # If the exact key is not found, try to find a similar key or create a mock file
        print(f"[MOCK S3] File not found, creating mock content for: {s3_key}")
        # Create mock CSV content
        mock_content = b"name,age,email\nJohn Doe,30,john@example.com\nJane Smith,invalid_age,jane@example.com\n,25,invalid@email"
        _mock_storage[s3_key] = mock_content
        print(f"[MOCK] Created mock file: {s3_key} ({len(mock_content)} bytes)")
    
    file_content = _mock_storage[s3_key]
    print(f"[MOCK] Downloaded file: {s3_key} ({len(file_content)} bytes)")
    
    # Return as BytesIO-like object
    import io
    return io.BytesIO(file_content)

async def delete_file(s3_key: str) -> bool:
    """Mock file deletion."""
    if s3_key in _mock_storage:
        del _mock_storage[s3_key]
        print(f"[MOCK] Deleted file: {s3_key}")
        return True
    return False
