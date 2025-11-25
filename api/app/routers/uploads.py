"""
File upload endpoint with S3 storage.
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File as FastAPIFile, Request, Form, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
import uuid
from pathlib import Path

from ..core.db import get_db_with_tenant, TenantContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from ..core.security import get_current_user, get_tenant_id_from_user
from ..core.s3 import upload_file
from ..core.audit import audit_log, get_actor_from_user
from ..core.config import settings
from ..models import File, Validation
from ..schemas import UploadResponse
from .validate import trigger_validation
import os

router = APIRouter(prefix="/upload", tags=["Uploads"])


# Use mock database instead


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file_endpoint(
    request: Request,
    file: UploadFile = FastAPIFile(...),
    tenant_json: str = Form(...),
    user: dict = Depends(get_current_user),
    background_tasks: BackgroundTasks = None,
    db: AsyncSession = Depends(get_db_with_tenant),
):
    """
    Upload a file for validation.
    
    Steps:
    1. Validate file type and size
    2. Upload to S3 with tenant prefix
    3. Create file metadata record
    4. Create validation run record (status=pending)
    5. Return run_id for validation triggering
    """
    # Parse the tenant_json string into a TenantContext object
    try:
        tenant_context = TenantContext.model_validate_json(tenant_json)
        tenant_id = str(tenant_context.tenant_id)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid 'tenant' field format: {e}",
        )
    
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in settings.ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type {file_ext} not allowed. Allowed types: {settings.ALLOWED_FILE_TYPES}",
        )
    
    # Validate content length (approximate, actual validation happens in middleware)
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE_MB}MB",
        )
    
    try:
        # Read entire file into memory to avoid file handle issues
        file_content = await file.read()
        
        # Upload to S3
        import io
        s3_result = await upload_file(
            io.BytesIO(file_content),
            tenant_id,
            file.filename,
            file.content_type or "application/octet-stream",
        )
        
        # Use real database session with tenant context
        # Note: This will be injected by the dependency
        try:
            # Create file record (let Postgres generate the ID)
            file_record = File(
                tenant_id=uuid.UUID(tenant_id),
                s3_key=s3_result["s3_key"],
                s3_bucket=s3_result["bucket"],
                content_type=file.content_type or "application/octet-stream",
                size=s3_result["size"],
                original_filename=file.filename,
            )
            db.add(file_record)
            await db.flush()
            
            # Create validation run record (let Postgres generate the ID)
            validation = Validation(
                tenant_id=uuid.UUID(tenant_id),
                file_id=file_record.id,
                filename=file.filename,
                status="pending",
            )
            db.add(validation)
            await db.flush()
            
            # Audit log
            await audit_log(
                db,
                tenant_id,
                get_actor_from_user(user),
                "upload.created",
                str(file_record.id),
            )
            
            await db.commit()
            
            # Auto-trigger validation based on ASYNC_JOBS setting
            async_jobs = os.getenv("ASYNC_JOBS", "0") == "1"
            if async_jobs and background_tasks:
                # Run validation in background
                background_tasks.add_task(trigger_validation, file_record.id, tenant_id, db)
            elif not async_jobs:
                # Run validation inline (this will use a fresh DB session)
                try:
                    # Create a new DB session for validation
                    validation_db = await get_upload_db(tenant_id)
                    try:
                        await trigger_validation(file_record.id, tenant_id, validation_db)
                    finally:
                        await validation_db.close()
                except Exception as validation_error:
                    # Log validation error but don't fail the upload
                    print(f"Auto-validation failed for file {file_record.id}: {validation_error}")
            
            # Generate UUIDs if they're None (for mock database)
            file_id = file_record.id or uuid.uuid4()
            run_id = validation.id or uuid.uuid4()
            
            return UploadResponse(
                file_id=file_id,
                run_id=run_id,
                message=f"File uploaded successfully. Run ID: {run_id}",
            )
        except Exception as db_error:
            await db.rollback()
            raise
        finally:
            await db.close()
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}",
        )

