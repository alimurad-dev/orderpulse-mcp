import json
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, patch
import pytest
from httpx import ASGITransport, AsyncClient
from fastmcp import Client

from backend.mcp_server import mcp
from backend.main import app, mcp_app


class FakePool:
    """Lightweight mock of asyncpg.Pool for fast offline unit testing."""

    def __init__(self, conn: AsyncMock):
        self.conn = conn

    @asynccontextmanager
    async def acquire(self):
        yield self.conn


@pytest.fixture
def mock_db():
    conn = AsyncMock()
    pool = FakePool(conn)
    with patch("backend.mcp_server.get_pool", return_value=pool), patch(
        "backend.main.get_pool", return_value=pool
    ):
        yield conn


async def test_health_endpoint(mock_db):
    mock_db.fetchval.return_value = 1

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": True,
        "mcp_endpoint": "/mcp",
    }


async def test_mcp_list_tools_and_resources():
    async with Client(mcp) as client:
        tools = await client.list_tools()
        resources = await client.list_resources()

    tool_names = {t.name for t in tools}
    resource_uris = {str(r.uri) for r in resources}

    assert tool_names == {
        "get_low_stock_products",
        "search_orders",
        "update_order_status",
    }
    assert "db://inventory/summary" in resource_uris


async def test_get_low_stock_products_returns_items(mock_db):
    mock_db.fetch.return_value = [
        {
            "sku": "SKU-104",
            "name": "Noise-Cancelling Headset",
            "category": "Audio",
            "price": 74.0,
            "stock_qty": 2,
        }
    ]

    async with Client(mcp) as client:
        result = await client.call_tool("get_low_stock_products", {"threshold": 5})

    payload = json.loads(result.content[0].text)
    assert len(payload) == 1
    assert payload[0]["sku"] == "SKU-104"
    assert payload[0]["stock_qty"] == 2


async def test_get_low_stock_products_when_all_stocked(mock_db):
    mock_db.fetch.return_value = []

    async with Client(mcp) as client:
        result = await client.call_tool("get_low_stock_products", {"threshold": 3})

    assert result.content[0].text == "All products have stock above 3 units."


async def test_search_orders_filters_correctly(mock_db):
    mock_db.fetch.return_value = [
        {
            "order_id": 1,
            "customer_email": "sara@example.com",
            "sku": "SKU-102",
            "product_name": "USB-C 4K Docking Station",
            "quantity": 2,
            "status": "pending",
            "created_at": "2026-12-08 10:00:00",
        }
    ]

    async with Client(mcp) as client:
        result = await client.call_tool(
            "search_orders", {"status": "PENDING", "customer_email": "sara"}
        )

    payload = json.loads(result.content[0].text)
    assert payload[0]["customer_email"] == "sara@example.com"
    mock_db.fetch.assert_awaited_once()


async def test_update_order_status_valid(mock_db):
    mock_db.fetchrow.return_value = {
        "order_id": 1,
        "customer_email": "sara@example.com",
        "sku": "SKU-102",
        "status": "shipped",
    }

    async with Client(mcp) as client:
        result = await client.call_tool(
            "update_order_status", {"order_id": 1, "new_status": "Shipped"}
        )

    assert (
        result.content[0].text
        == "Updated Order #1 (sara@example.com) to 'shipped'."
    )


async def test_update_order_status_rejects_invalid_status(mock_db):
    async with Client(mcp) as client:
        result = await client.call_tool(
            "update_order_status", {"order_id": 1, "new_status": "deleted_forever"}
        )

    assert "Invalid status 'deleted_forever'" in result.content[0].text
    mock_db.fetchrow.assert_not_awaited()


async def test_inventory_resource_snapshot(mock_db):
    mock_db.fetch.return_value = [
        {
            "sku": "SKU-101",
            "name": "Wireless Mechanical Keyboard",
            "category": "Peripherals",
            "price": 89.99,
            "stock_qty": 42,
        }
    ]

    async with Client(mcp) as client:
        contents = await client.read_resource("db://inventory/summary")

    data = json.loads(contents[0].text)
    assert data[0]["sku"] == "SKU-101"


async def test_mcp_rejects_missing_or_wrong_bearer_token(monkeypatch):
    monkeypatch.setenv("MCP_API_KEY", "super-secret-token")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        no_auth = await client.post("/mcp", json={})
        wrong_auth = await client.post(
            "/mcp",
            headers={"Authorization": "Bearer wrong-token"},
            json={},
        )

    assert no_auth.status_code == 401
    assert wrong_auth.status_code == 401


async def test_mcp_accepts_valid_bearer_token(monkeypatch):
    monkeypatch.setenv("MCP_API_KEY", "super-secret-token")

    async with mcp_app.lifespan(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/mcp",
                headers={
                    "Authorization": "Bearer super-secret-token",
                    "Accept": "application/json, text/event-stream",
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "pytest", "version": "1.0"},
                    },
                },
            )

    assert response.status_code == 200
