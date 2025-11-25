"""
Diagnostics endpoint for system health checks.
Tests S3 connectivity, authentication, and other critical services.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any
import time
import json

from ..core.db import get_db_with_tenant
from ..core.security import get_current_user
from ..core.s3 import upload_file, download_file_stream
from ..core.config import settings

router = APIRouter(prefix="/diagnostics", tags=["Diagnostics"])


@router.get("/")
async def diagnostics(
    user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_tenant)
) -> Dict[str, Any]:
    """
    Comprehensive diagnostics endpoint.
    
    Tests:
    - Authentication (user info)
    - Database connectivity
    - S3 connectivity (if configured)
    - System configuration
    
    Returns detailed status information for debugging.
    """
    diagnostics_result = {
        "timestamp": time.time(),
        "auth": {
            "user_id": user.get("sub"),
            "email": user.get("email"),
            "role": user.get("role"),
            "tenant_id": user.get("tenant_id")
        },
        "database": {
            "status": "unknown",
            "error": None
        },
        "s3": {
            "status": "unknown",
            "provider": settings.S3_PROVIDER,
            "bucket": settings.S3_BUCKET if hasattr(settings, 'S3_BUCKET') else None,
            "error": None
        },
        "system": {
            "auth_provider": settings.AUTH_PROVIDER,
            "debug_mode": settings.DEBUG,
            "version": settings.SCHEMA_VERSION
        }
    }
    
    # Test database connectivity
    try:
        from sqlalchemy import text
        result = await db.execute(text("SELECT 1 as test"))
        test_value = result.scalar()
        if test_value == 1:
            diagnostics_result["database"]["status"] = "healthy"
        else:
            diagnostics_result["database"]["status"] = "unhealthy"
            diagnostics_result["database"]["error"] = "Unexpected result from database test"
    except Exception as e:
        diagnostics_result["database"]["status"] = "error"
        diagnostics_result["database"]["error"] = str(e)
    
    # Test S3 connectivity (if configured)
    if settings.S3_PROVIDER.upper() == "AWS":
        try:
            # Test S3 connection with a simple head bucket operation
            from ..core.s3 import get_s3_client
            s3_client = get_s3_client()
            
            # Test bucket access
            s3_client.head_bucket(Bucket=settings.S3_BUCKET)
            diagnostics_result["s3"]["status"] = "healthy"
            diagnostics_result["s3"]["bucket_accessible"] = True
            
            # Try to create a test file
            test_key = f"diagnostics/ping-{int(time.time())}.txt"
            test_content = f"Diagnostics test at {time.time()}"
            
            # Upload test file
            upload_result = await upload_file(
                content=test_content.encode(),
                key=test_key,
                content_type="text/plain"
            )
            
            if upload_result:
                diagnostics_result["s3"]["upload_test"] = "passed"
                diagnostics_result["s3"]["uploaded_key"] = test_key
            else:
                diagnostics_result["s3"]["upload_test"] = "failed"
                
        except Exception as e:
            diagnostics_result["s3"]["status"] = "error"
            diagnostics_result["s3"]["error"] = str(e)
    else:
        diagnostics_result["s3"]["status"] = "mock_mode"
        diagnostics_result["s3"]["note"] = f"S3 is in {settings.S3_PROVIDER} mode - no real connectivity test performed"
    
    return diagnostics_result