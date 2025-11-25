"""
S3 client with tenant-prefixed storage and server-side encryption.
Supports AWS S3 and MinIO for local development.
"""
import boto3
from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError
from datetime import datetime, timedelta
from typing import Optional, BinaryIO, Dict, Any
import uuid
from pathlib import Path
import hashlib
import time
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import settings


def get_s3_client():
    """Create and return S3 client with configured credentials based on provider."""
    if settings.is_aws_s3:
        # Validate AWS credentials
        if not settings.S3_ACCESS_KEY or not settings.S3_SECRET_KEY:
            raise ValueError("AWS credentials not configured. Set S3_ACCESS_KEY and S3_SECRET_KEY")
        
        # AWS S3 configuration
        client = boto3.client(
            "s3",
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            region_name=settings.s3_region,
        )
    else:
        # MinIO configuration
        client = boto3.client(
            "s3",
            aws_access_key_id=settings.MINIO_ACCESS_KEY,
            aws_secret_access_key=settings.MINIO_SECRET_KEY,
            region_name="us-east-1",  # MinIO doesn't care about region
            endpoint_url=settings.MINIO_ENDPOINT,
        )
    
    return client


def ensure_bucket_exists():
    """Ensure S3 bucket exists, create if it doesn't."""
    s3_client = get_s3_client()
    bucket_name = settings.storage_bucket
    
    try:
        s3_client.head_bucket(Bucket=bucket_name)
        print(f"[OK] Bucket '{bucket_name}' exists")
        return True
    except ClientError as e:
        error_code = e.response['Error']['Code']
        print(f"HeadBucket error: {error_code} - {e}")
        
        if error_code == '404':
            try:
                if settings.is_aws_s3:
                    # AWS S3 bucket creation
                    s3_client.create_bucket(Bucket=bucket_name)
                else:
                    # MinIO bucket creation
                    s3_client.create_bucket(Bucket=bucket_name)
                print(f"[OK] Created bucket: {bucket_name}")
                return True
            except ClientError as create_error:
                print(f"[ERROR] Failed to create bucket: {create_error}")
                raise
        else:
            print(f"[ERROR] Unexpected error: {e}")
            raise
    except Exception as e:
        print(f"[ERROR] Unexpected exception: {type(e).__name__} - {e}")
        raise


def build_tenant_prefix(tenant_id: str, filename: str) -> str:
    """
    Build S3 key with tenant isolation and date partitioning.
    
    Format: {tenant_id}/{YYYY}/{MM}/{DD}/{uuid}/{original_filename}
    
    Example: abc-123/2025/10/15/def-456/patient_data.csv
    """
    now = datetime.utcnow()
    file_uuid = uuid.uuid4()
    
    # Sanitize filename (remove path traversal attempts)
    safe_filename = Path(filename).name
    
    key = f"{tenant_id}/{now.year}/{now.month:02d}/{now.day:02d}/{file_uuid}/{safe_filename}"
    return key


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
async def upload_file(
    fileobj: BinaryIO,
    tenant_id: str,
    filename: str,
    content_type: str = "application/octet-stream",
) -> dict:
    """
    Upload file to S3 with tenant prefix and encryption.
    
    Args:
        fileobj: File-like object to upload
        tenant_id: Tenant UUID for prefix
        filename: Original filename
        content_type: MIME type
        
    Returns:
        dict with 's3_key', 'bucket', 'size'
        
    Raises:
        ClientError: If upload fails
    """
    # Ensure bucket exists
    ensure_bucket_exists()
    
    s3_client = get_s3_client()
    
    # Build S3 key with tenant prefix
    s3_key = build_tenant_prefix(tenant_id, filename)
    
    # Get file size BEFORE uploading
    fileobj.seek(0, 2)  # Seek to end
    size = fileobj.tell()
    fileobj.seek(0)  # Reset to beginning
    
    # Configure encryption
    extra_args = {
        "ContentType": content_type,
    }
    
    # Only use server-side encryption for AWS S3, not for MinIO
    if settings.is_aws_s3:
        # Use KMS encryption if key provided, otherwise use AES256
        if settings.S3_KMS_KEY_ID:
            extra_args["ServerSideEncryption"] = "aws:kms"
            extra_args["SSEKMSKeyId"] = settings.S3_KMS_KEY_ID
        else:
            extra_args["ServerSideEncryption"] = "AES256"
    
    # Upload file
    bucket_name = settings.storage_bucket
    s3_client.upload_fileobj(
        fileobj,
        bucket_name,
        s3_key,
        ExtraArgs=extra_args
    )
    
    return {
        "s3_key": s3_key,
        "bucket": bucket_name,
        "size": size,
    }


def get_presigned_url(s3_key: str, expiration: int = 3600) -> str:
    """
    Generate presigned URL for temporary access to S3 object.
    
    Args:
        s3_key: S3 object key
        expiration: URL validity in seconds (default 1 hour)
        
    Returns:
        Presigned URL string
    """
    s3_client = get_s3_client()
    
    url = s3_client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": settings.storage_bucket,
            "Key": s3_key,
        },
        ExpiresIn=expiration,
    )
    
    return url


async def download_file_stream(s3_key: str) -> BinaryIO:
    """
    Download file from S3 as stream.
    
    Args:
        s3_key: S3 object key
        
    Returns:
        File-like object
    """
    s3_client = get_s3_client()
    
    response = s3_client.get_object(
        Bucket=settings.storage_bucket,
        Key=s3_key,
    )
    
    return response["Body"]


async def delete_file(s3_key: str) -> bool:
    """
    Delete file from S3.
    
    Args:
        s3_key: S3 object key
        
    Returns:
        True if successful
    """
    s3_client = get_s3_client()
    
    try:
        s3_client.delete_object(
            Bucket=settings.storage_bucket,
            Key=s3_key,
        )
        return True
    except ClientError:
        return False


def generate_presigned_post(
    tenant_id: str,
    filename: str,
    content_type: str = "application/octet-stream",
    expiration: int = None
) -> Dict[str, Any]:
    """
    Generate presigned POST for direct browser uploads.
    
    Args:
        tenant_id: Tenant UUID for prefix
        filename: Original filename
        content_type: MIME type
        expiration: URL validity in seconds (defaults to S3_PRESIGNED_URL_EXPIRY)
        
    Returns:
        Dict with 'url', 'fields', 's3_key'
        
    Raises:
        ClientError: If presigned POST generation fails
    """
    if expiration is None:
        expiration = settings.S3_PRESIGNED_URL_EXPIRY
    
    s3_client = get_s3_client()
    bucket_name = settings.storage_bucket
    
    # Build S3 key with tenant prefix
    s3_key = build_tenant_prefix(tenant_id, filename)
    
    # Configure conditions for the presigned POST
    conditions = [
        {"Content-Type": content_type},
        ["content-length-range", 1, settings.max_upload_bytes],  # File size limits
    ]
    
    # Add KMS encryption condition if using AWS S3 with KMS
    if settings.is_aws_s3 and settings.S3_KMS_KEY_ID:
        conditions.append({"x-amz-server-side-encryption": "aws:kms"})
        conditions.append({"x-amz-server-side-encryption-aws-kms-key-id": settings.S3_KMS_KEY_ID})
    elif settings.is_aws_s3:
        conditions.append({"x-amz-server-side-encryption": "AES256"})
    
    # Generate presigned POST
    try:
        response = s3_client.generate_presigned_post(
            Bucket=bucket_name,
            Key=s3_key,
            Fields={
                "Content-Type": content_type,
            },
            Conditions=conditions,
            ExpiresIn=expiration
        )
        
        # Add the s3_key to the response for reference
        response["s3_key"] = s3_key
        
        return response
        
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        if error_code == 'NoSuchBucket':
            # Try to create bucket first
            ensure_bucket_exists()
            # Retry once
            response = s3_client.generate_presigned_post(
                Bucket=bucket_name,
                Key=s3_key,
                Fields={"Content-Type": content_type},
                Conditions=conditions,
                ExpiresIn=expiration
            )
            response["s3_key"] = s3_key
            return response
        else:
            raise


def validate_file_checksum(file_content: bytes, expected_checksum: str) -> bool:
    """
    Validate file checksum (SHA256).
    
    Args:
        file_content: File content as bytes
        expected_checksum: Expected SHA256 checksum
        
    Returns:
        True if checksum matches
    """
    actual_checksum = hashlib.sha256(file_content).hexdigest()
    return actual_checksum == expected_checksum


def generate_file_checksum(file_content: bytes) -> str:
    """
    Generate SHA256 checksum for file content.
    
    Args:
        file_content: File content as bytes
        
    Returns:
        SHA256 checksum as hex string
    """
    return hashlib.sha256(file_content).hexdigest()


def validate_file_type(filename: str, content_type: str) -> bool:
    """
    Validate file type based on extension and MIME type.
    
    Args:
        filename: Original filename
        content_type: MIME type
        
    Returns:
        True if file type is allowed
    """
    # Get file extension
    file_ext = Path(filename).suffix.lower()
    
    # Check if extension is allowed
    if file_ext not in settings.ALLOWED_FILE_TYPES:
        return False
    
    # Basic MIME type validation
    allowed_mime_types = {
        '.csv': ['text/csv', 'application/csv'],
        '.json': ['application/json'],
        '.xlsx': ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'],
        '.xls': ['application/vnd.ms-excel'],
    }
    
    if file_ext in allowed_mime_types:
        return content_type in allowed_mime_types[file_ext]
    
    return True


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
def test_s3_connectivity() -> Dict[str, Any]:
    """
    Test S3 connectivity and return status.
    
    Returns:
        Dict with 'connected', 'bucket', 'region', 'provider'
    """
    try:
        s3_client = get_s3_client()
        bucket_name = settings.storage_bucket
        
        # Test by listing objects (minimal operation)
        s3_client.list_objects_v2(Bucket=bucket_name, MaxKeys=1)
        
        return {
            "connected": True,
            "bucket": bucket_name,
            "region": settings.s3_region if settings.is_aws_s3 else "us-east-1",
            "provider": "AWS" if settings.is_aws_s3 else "MinIO"
        }
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        if error_code == 'NoSuchBucket':
            # Bucket doesn't exist, try to create it
            try:
                ensure_bucket_exists()
                return {
                    "connected": True,
                    "bucket": bucket_name,
                    "region": settings.s3_region if settings.is_aws_s3 else "us-east-1",
                    "provider": "AWS" if settings.is_aws_s3 else "MinIO"
                }
            except Exception:
                pass
        
        return {
            "connected": False,
            "error": str(e),
            "bucket": bucket_name,
            "region": settings.s3_region if settings.is_aws_s3 else "us-east-1",
            "provider": "AWS" if settings.is_aws_s3 else "MinIO"
        }
    except (NoCredentialsError, PartialCredentialsError) as e:
        return {
            "connected": False,
            "error": f"Credentials error: {str(e)}",
            "bucket": bucket_name,
            "region": settings.s3_region if settings.is_aws_s3 else "us-east-1",
            "provider": "AWS" if settings.is_aws_s3 else "MinIO"
        }
    except Exception as e:
        return {
            "connected": False,
            "error": str(e),
            "bucket": bucket_name,
            "region": settings.s3_region if settings.is_aws_s3 else "us-east-1",
            "provider": "AWS" if settings.is_aws_s3 else "MinIO"
        }

