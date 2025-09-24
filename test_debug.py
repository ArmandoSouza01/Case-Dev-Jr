"""
Debug test to check dependency injection.
"""
import asyncio
from httpx import AsyncClient
from app.main import app
from app.core.database import get_async_session

async def debug_dependency():
    """Test if dependency injection is working."""

    # Mock session
    class MockSession:
        def __init__(self):
            print("MockSession created!")

        async def execute(self, query):
            print("Mock execute called!")
            class MockResult:
                def scalars(self):
                    class MockScalars:
                        def all(self):
                            print("Mock all() called!")
                            return []
                    return MockScalars()
            return MockResult()

    mock_session = MockSession()

    # Override dependency
    async def mock_get_session():
        print("Mock dependency called!")
        yield mock_session

    app.dependency_overrides[get_async_session] = mock_get_session

    # Test endpoint
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/backtests/")
        print(f"Status: {response.status_code}")

    app.dependency_overrides.clear()

if __name__ == "__main__":
    asyncio.run(debug_dependency())