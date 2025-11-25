# ClearCare Platform API

FastAPI backend with PostgreSQL RLS, Auth0 authentication, and S3 storage.

## Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your configuration

# Run migrations
alembic upgrade head

# Seed data
python scripts/seed.py

# Start server
uvicorn app.main:app --reload
```

## API Documentation

Once running, visit:
- OpenAPI docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Testing

```bash
pytest
```

## Project Structure

```
app/
├── main.py              # FastAPI application
├── core/                # Core modules
│   ├── config.py        # Settings
│   ├── security.py      # Auth0 JWT
│   ├── db.py            # SQLAlchemy + RLS
│   ├── s3.py            # S3 client
│   └── audit.py         # Audit logging
├── middleware/
│   └── tenant.py        # Tenant resolution
├── models.py            # SQLAlchemy models
├── schemas.py           # Pydantic DTOs
└── routers/             # API endpoints
    ├── health.py
    ├── tenants.py
    ├── uploads.py
    ├── validate.py
    └── runs.py
```

