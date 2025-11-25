"""
Presigned upload endpoints for direct browser uploads to S3.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional

from ..core.security import get_current_user, get_tenant_id_from_user
from ..core.s3 import generate_presigned_post, validate_file_type, generate_file_checksum
from ..core.config import settings

router = APIRouter(prefix="/upload", tags=["presigned-uploads"])


class PresignedUploadRequest(BaseModel):
    """Request model for presigned upload generation."""
    filename: str
    content_type: str = "application/octet-stream"
    file_size: Optional[int] = None


class PresignedUploadResponse(BaseModel):
    """Response model for presigned upload generation."""
    url: str
    fields: dict
    s3_key: str
    expires_in: int


@router.post("/presigned", response_model=PresignedUploadResponse)
async def generate_presigned_upload(
    request: PresignedUploadRequest,
    user: dict = Depends(get_current_user),
    tenant_id: str = Depends(get_tenant_id_from_user),
):
    """
    Generate presigned POST URL for direct browser uploads.
    
    This endpoint creates a presigned POST URL that allows the frontend
    to upload files directly to S3 without going through the API server.
    """
    # Validate file type
    if not validate_file_type(request.filename, request.content_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed types: {settings.ALLOWED_FILE_TYPES}"
        )
    
    # Validate file size if provided
    if request.file_size and request.file_size > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE_MB}MB"
        )
    
    try:
        # Generate presigned POST
        presigned_data = generate_presigned_post(
            tenant_id=tenant_id,
            filename=request.filename,
            content_type=request.content_type,
            expiration=settings.S3_PRESIGNED_URL_EXPIRY
        )
        
        return PresignedUploadResponse(
            url=presigned_data["url"],
            fields=presigned_data["fields"],
            s3_key=presigned_data["s3_key"],
            expires_in=settings.S3_PRESIGNED_URL_EXPIRY
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate presigned upload URL: {str(e)}"
        )


class UploadCompleteRequest(BaseModel):
    """Request model for upload completion notification."""
    s3_key: str
    checksum: Optional[str] = None


class UploadCompleteResponse(BaseModel):
    """Response model for upload completion."""
    success: bool
    message: str
    s3_key: str


@router.post("/complete", response_model=UploadCompleteResponse)
async def complete_upload(
    request: UploadCompleteRequest,
    user: dict = Depends(get_current_user),
    tenant_id: str = Depends(get_tenant_id_from_user),
):
    """
    Notify the API that a presigned upload has completed.
    
    This endpoint is called by the frontend after successfully uploading
    a file using the presigned URL. It can be used to trigger validation
    or other post-upload processing.
    """
    # Verify the s3_key belongs to the tenant
    if not request.s3_key.startswith(f"{tenant_id}/"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid S3 key for tenant"
        )
    
    # TODO: Here you could:
    # 1. Verify the file exists in S3
    # 2. Validate checksum if provided
    # 3. Trigger validation process
    # 4. Create database record
    
    return UploadCompleteResponse(
        success=True,
        message="Upload completed successfully",
        s3_key=request.s3_key
    )
