"""
Mock database service for testing without PostgreSQL.
"""
import uuid
from datetime import datetime
from typing import Dict, Any, List
from ..models import File, Validation
from ..schemas import UploadResponse

# In-memory storage for testing
_mock_files: Dict[str, Dict[str, Any]] = {}
_mock_validations: Dict[str, Dict[str, Any]] = {}

class MockAsyncSession:
    """Mock async session that doesn't require a real database."""
    
    def __init__(self):
        self._to_add = []
        self._to_delete = []
        self._committed = False
        self._last_file_id = None  # Store the last file ID for queries
    
    async def add(self, obj):
        """Add object to session."""
        self._to_add.append(obj)
    
    async def flush(self):
        """Flush changes to mock storage."""
        for obj in self._to_add:
            if isinstance(obj, File):
                file_id = uuid.uuid4()
                file_data = {
                    'id': str(file_id),
                    'tenant_id': str(obj.tenant_id),
                    's3_key': obj.s3_key,
                    's3_bucket': obj.s3_bucket,
                    'content_type': obj.content_type,
                    'size': obj.size,
                    'original_filename': obj.original_filename,
                    'created_at': datetime.utcnow()
                }
                _mock_files[str(file_id)] = file_data
                obj.id = file_id  # Set the ID on the object
                self._last_file_id = str(file_id)  # Store for queries
            elif isinstance(obj, Validation):
                validation_id = uuid.uuid4()
                validation_data = {
                    'id': str(validation_id),
                    'tenant_id': str(obj.tenant_id),
                    'file_id': str(obj.file_id),
                    'filename': obj.filename,
                    'status': obj.status,
                    'created_at': datetime.utcnow()
                }
                _mock_validations[str(validation_id)] = validation_data
                obj.id = validation_id  # Set the ID on the object
    
    async def commit(self):
        """Commit changes."""
        self._committed = True
    
    async def rollback(self):
        """Rollback changes."""
        self._to_add = []
        self._to_delete = []
    
    async def close(self):
        """Close session."""
        pass
    
    async def execute(self, query):
        """Mock query execution."""
        # Parse the query to find files
        query_str = str(query)
        
        class MockResult:
            def __init__(self, data=None):
                self.data = data or []
            
            def scalar_one_or_none(self):
                if self.data:
                    # Convert dict to File object
                    file_data = self.data[0]
                    file_obj = File()
                    file_obj.id = uuid.UUID(file_data['id'])
                    file_obj.tenant_id = uuid.UUID(file_data['tenant_id'])
                    file_obj.s3_key = file_data['s3_key']
                    file_obj.s3_bucket = file_data['s3_bucket']
                    file_obj.content_type = file_data['content_type']
                    file_obj.size = file_data['size']
                    file_obj.original_filename = file_data['original_filename']
                    file_obj.created_at = file_data['created_at']
                    return file_obj
                return None
            
            def scalars(self):
                # Convert dicts to File objects
                result = []
                for file_data in self.data:
                    file_obj = File()
                    file_obj.id = uuid.UUID(file_data['id'])
                    file_obj.tenant_id = uuid.UUID(file_data['tenant_id'])
                    file_obj.s3_key = file_data['s3_key']
                    file_obj.s3_bucket = file_data['s3_bucket']
                    file_obj.content_type = file_data['content_type']
                    file_obj.size = file_data['size']
                    file_obj.original_filename = file_data['original_filename']
                    file_obj.created_at = file_data['created_at']
                    result.append(file_obj)
                return result
        
        # Simple query parsing for File queries
        if 'File' in query_str:
            # Try to find file by ID from the query or use the last created file
            import re
            file_id_match = re.search(r'file_id.*?==.*?(\w+)', query_str)
            if file_id_match:
                file_id = file_id_match.group(1)
            else:
                # Use the last created file ID
                file_id = self._last_file_id
            
            if file_id and file_id in _mock_files:
                return MockResult([_mock_files[file_id]])
        
        return MockResult()

def get_mock_db():
    """Get a mock database session."""
    return MockAsyncSession()

def get_mock_upload_db(tenant_id: str):
    """Get a mock upload database session."""
    return MockAsyncSession()

def get_mock_admin_db():
    """Get a mock admin database session."""
    return MockAsyncSession()

def get_mock_db_no_tenant():
    """Get a mock database session without tenant context."""
    return MockAsyncSession()
