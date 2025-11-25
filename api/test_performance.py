"""
Performance tests for ClearCare Platform API.
Tests response times and throughput under load.
"""
import asyncio
import aiohttp
import time
import statistics
from typing import List, Dict, Any
import json


class PerformanceTest:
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
        import hashlib
        timestamp = str(int(time.time()))
        token_data = f"mock-token-admin-{timestamp}"
        token_hash = hashlib.sha256(token_data.encode()).hexdigest()[:32]
        return f"mock.{token_hash}.{timestamp}"
    
    async def test_endpoint_performance(self, endpoint: str, method: str = "GET", 
                                      headers: Dict[str, str] = None, 
                                      data: Dict[str, Any] = None,
                                      num_requests: int = 100) -> Dict[str, float]:
        """Test performance of a specific endpoint."""
        if not headers:
            headers = {
                "Authorization": f"Bearer {self.token}",
                "X-Tenant-Id": self.tenant_id
            }
        
        if data:
            headers["Content-Type"] = "application/json"
        
        response_times = []
        success_count = 0
        
        print(f"Testing {method} {endpoint} with {num_requests} requests...")
        
        for i in range(num_requests):
            start_time = time.time()
            try:
                if method == "GET":
                    async with self.session.get(f"{self.base_url}{endpoint}", headers=headers) as response:
                        if response.status == 200:
                            success_count += 1
                elif method == "POST":
                    async with self.session.post(f"{self.base_url}{endpoint}", 
                                               headers=headers, 
                                               json=data) as response:
                        if response.status == 200:
                            success_count += 1
                
                response_time = (time.time() - start_time) * 1000  # Convert to ms
                response_times.append(response_time)
                
            except Exception as e:
                print(f"Request {i+1} failed: {e}")
                response_times.append(9999)  # Mark as failed
        
        # Calculate statistics
        if response_times:
            avg_time = statistics.mean(response_times)
            median_time = statistics.median(response_times)
            p95_time = sorted(response_times)[int(len(response_times) * 0.95)]
            p99_time = sorted(response_times)[int(len(response_times) * 0.99)]
            min_time = min(response_times)
            max_time = max(response_times)
            success_rate = (success_count / num_requests) * 100
        else:
            avg_time = median_time = p95_time = p99_time = min_time = max_time = 0
            success_rate = 0
        
        return {
            "endpoint": endpoint,
            "method": method,
            "total_requests": num_requests,
            "successful_requests": success_count,
            "success_rate": success_rate,
            "avg_response_time_ms": round(avg_time, 2),
            "median_response_time_ms": round(median_time, 2),
            "p95_response_time_ms": round(p95_time, 2),
            "p99_response_time_ms": round(p99_time, 2),
            "min_response_time_ms": round(min_time, 2),
            "max_response_time_ms": round(max_time, 2)
        }
    
    async def run_performance_tests(self):
        """Run comprehensive performance tests."""
        print("Starting ClearCare Platform Performance Tests")
        print("=" * 60)
        
        # Generate token
        self.token = self.generate_mock_token()
        print(f"Generated token: {self.token[:20]}...")
        
        # Test endpoints
        tests = [
            {
                "endpoint": "/healthz",
                "method": "GET",
                "headers": {},
                "num_requests": 200
            },
            {
                "endpoint": "/me",
                "method": "GET",
                "num_requests": 100
            },
            {
                "endpoint": "/tenants",
                "method": "GET",
                "num_requests": 100
            },
            {
                "endpoint": "/diagnostics",
                "method": "GET",
                "num_requests": 50
            },
            {
                "endpoint": "/upload/presigned",
                "method": "POST",
                "data": {
                    "filename": "test.csv",
                    "content_type": "text/csv",
                    "file_size": 1024
                },
                "num_requests": 50
            }
        ]
        
        results = []
        
        for test in tests:
            result = await self.test_endpoint_performance(**test)
            results.append(result)
            
            # Print results for this endpoint
            print(f"\n{test['method']} {test['endpoint']}")
            print(f"   Success Rate: {result['success_rate']:.1f}%")
            print(f"   Avg Response Time: {result['avg_response_time_ms']}ms")
            print(f"   P95 Response Time: {result['p95_response_time_ms']}ms")
            print(f"   P99 Response Time: {result['p99_response_time_ms']}ms")
        
        # Summary
        print("\n" + "=" * 60)
        print("PERFORMANCE SUMMARY")
        print("=" * 60)
        
        total_requests = sum(r['total_requests'] for r in results)
        total_successful = sum(r['successful_requests'] for r in results)
        overall_success_rate = (total_successful / total_requests) * 100
        
        print(f"Total Requests: {total_requests}")
        print(f"Successful Requests: {total_successful}")
        print(f"Overall Success Rate: {overall_success_rate:.1f}%")
        
        # Performance targets
        print("\nPERFORMANCE TARGETS")
        print("-" * 30)
        
        for result in results:
            endpoint = result['endpoint']
            p95 = result['p95_response_time_ms']
            success_rate = result['success_rate']
            
            # Set targets based on endpoint
            if endpoint == "/healthz":
                target_p95 = 50
                target_success = 99
            elif endpoint == "/me":
                target_p95 = 100
                target_success = 99
            elif endpoint == "/tenants":
                target_p95 = 150
                target_success = 99
            elif endpoint == "/diagnostics":
                target_p95 = 500
                target_success = 95
            elif endpoint == "/upload/presigned":
                target_p95 = 300
                target_success = 95
            else:
                target_p95 = 300
                target_success = 95
            
            p95_status = "PASS" if p95 <= target_p95 else "FAIL"
            success_status = "PASS" if success_rate >= target_success else "FAIL"
            
            print(f"{endpoint:20} P95: {p95:6.1f}ms {p95_status} (target: {target_p95}ms)")
            print(f"{'':20} Success: {success_rate:5.1f}% {success_status} (target: {target_success}%)")
        
        # Overall assessment
        print("\nOVERALL ASSESSMENT")
        print("-" * 30)
        
        if overall_success_rate >= 95:
            print("PASS: Platform is performing well under load")
        else:
            print("WARN: Platform may need optimization")
        
        return results


async def main():
    """Run the performance tests."""
    async with PerformanceTest() as perf_test:
        await perf_test.run_performance_tests()


if __name__ == "__main__":
    asyncio.run(main())
