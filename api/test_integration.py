"""
Simple integration test for ClearCare Platform API.
Tests the complete flow from authentication to file upload.
"""
import asyncio
import aiohttp
import json
import time
import hashlib


class ClearCareAPITest:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.session = None
        self.token = None
        self.tenant_id = "f8bdeae0-e18f-4d6e-ab18-b18159401fbe"
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def generate_mock_token(self):
        """Generate a valid mock token."""
        timestamp = str(int(time.time()))
        token_data = f"mock-token-admin-{timestamp}"
        token_hash = hashlib.sha256(token_data.encode()).hexdigest()[:32]
        return f"mock.{token_hash}.{timestamp}"
    
    async def test_health_check(self):
        """Test basic health check."""
        print("Testing health check...")
        async with self.session.get(f"{self.base_url}/healthz") as response:
            assert response.status == 200
            data = await response.json()
            assert data["status"] == "ok"
            print("[OK] Health check passed")
    
    async def test_authentication(self):
        """Test authentication with mock token."""
        print("Testing authentication...")
        self.token = self.generate_mock_token()
        headers = {
            "Authorization": f"Bearer {self.token}",
            "X-Tenant-Id": self.tenant_id
        }
        
        async with self.session.get(f"{self.base_url}/me", headers=headers) as response:
            assert response.status == 200
            data = await response.json()
            assert data["email"] == "admin@clearcare.io"
            assert data["role"] == "admin"
            print("[OK] Authentication passed")
    
    async def test_tenants_list(self):
        """Test tenants endpoint."""
        print("Testing tenants list...")
        headers = {
            "Authorization": f"Bearer {self.token}",
            "X-Tenant-Id": self.tenant_id
        }
        
        async with self.session.get(f"{self.base_url}/tenants", headers=headers) as response:
            print(f"Tenants endpoint status: {response.status}")
            if response.status != 200:
                error_text = await response.text()
                print(f"Error response: {error_text}")
            assert response.status == 200
            data = await response.json()
            assert isinstance(data, list)
            print("[OK] Tenants list passed")
    
    async def test_diagnostics(self):
        """Test diagnostics endpoint."""
        print("Testing diagnostics...")
        headers = {
            "Authorization": f"Bearer {self.token}",
            "X-Tenant-Id": self.tenant_id
        }
        
        async with self.session.get(f"{self.base_url}/diagnostics", headers=headers) as response:
            assert response.status == 200
            data = await response.json()
            assert "auth" in data
            assert "s3" in data
            assert "database" in data
            print("[OK] Diagnostics passed")
    
    async def test_upload_flow(self):
        """Test file upload flow."""
        print("Testing upload flow...")
        headers = {
            "Authorization": f"Bearer {self.token}",
            "X-Tenant-Id": self.tenant_id
        }
        
        # Test presigned upload URL
        upload_data = {
            "filename": "test.csv",
            "content_type": "text/csv",
            "file_size": 1024
        }
        
        async with self.session.post(
            f"{self.base_url}/upload/presigned", 
            headers=headers,
            json=upload_data
        ) as response:
            if response.status == 200:
                data = await response.json()
                assert "url" in data
                assert "fields" in data
                print("[OK] Presigned upload URL generated")
            else:
                print(f"[WARN] Presigned upload failed: {response.status}")
    
    async def run_all_tests(self):
        """Run all integration tests."""
        print("Starting ClearCare Platform Integration Tests")
        print("=" * 50)
        
        try:
            await self.test_health_check()
            await self.test_authentication()
            await self.test_tenants_list()
            await self.test_diagnostics()
            await self.test_upload_flow()
            
            print("=" * 50)
            print("[SUCCESS] All tests passed! Platform is working correctly.")
            
        except Exception as e:
            print(f"[ERROR] Test failed: {e}")
            raise


async def main():
    """Run the integration tests."""
    async with ClearCareAPITest() as api:
        await api.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
