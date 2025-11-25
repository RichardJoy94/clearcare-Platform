"""
ClearCare Platform FastAPI Application.
Multi-tenant SaaS with PostgreSQL RLS, Auth0, and S3 storage.
"""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, PlainTextResponse
from contextlib import asynccontextmanager

from .core.config import settings
from .core.db import close_db, ensure_dev_tenant_rls_policy
from .core.logging import configure_logging
from .middleware.tenant import TenantMiddleware
from .routers import (
    health,
    tenants,
    uploads,
    validate,
    runs,
    presigned_uploads,
    diagnostics,
    dev_helpers,
    debug,
)

# Configure structured logging
configure_logging()


# Content length limit middleware
class ContentLengthLimitMiddleware(BaseHTTPMiddleware):
    """Enforce maximum upload size."""
    
    async def dispatch(self, request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > settings.max_upload_bytes:
            return PlainTextResponse(
                f"Payload too large. Maximum size: {settings.MAX_UPLOAD_SIZE_MB}MB",
                status_code=413
            )
        return await call_next(request)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown events."""
    # Startup
    print(f"Starting {settings.APP_NAME}...")
    print(f"Debug mode: {settings.DEBUG}")
    await ensure_dev_tenant_rls_policy()
    
    yield
    
    # Shutdown
    print("Shutting down...")
    await close_db()


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="Multi-tenant healthcare compliance & analytics platform",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# CORS middleware (must be added before other middleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count"],
)

# Content length limit middleware
# Content length limit middleware
app.add_middleware(ContentLengthLimitMiddleware)

# Tenant resolution middleware (must be after CORS)
app.add_middleware(TenantMiddleware)

# Global exception handler to ensure responses include CORS headers
logger = logging.getLogger("app.main")


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled application error")
    return JSONResponse({"detail": "Server error"}, status_code=500)

# Register routers
app.include_router(health.router)
app.include_router(tenants.router)
app.include_router(uploads.router)
app.include_router(validate.router)
app.include_router(runs.router)
app.include_router(presigned_uploads.router)
app.include_router(diagnostics.router)
app.include_router(dev_helpers.router)
app.include_router(debug.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.APP_NAME,
        "version": "0.1.0",
        "status": "running",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )

