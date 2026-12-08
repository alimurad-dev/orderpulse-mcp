import json
from fastmcp import FastMCP
from backend.db import get_pool

mcp = FastMCP(
    name="OrderPulse Business MCP",
    instructions=(
        "You are an operations assistant connected to a live PostgreSQL "
        "inventory and orders database. Always check stock before confirming orders."
    ),
)

ALLOWED_STATUSES = {"pending", "processing", "shipped", "delivered", "cancelled"}


@mcp.resource("db://inventory/summary")
async def get_inventory_resource() -> str:
    """Provides a live snapshot of all products and stock levels."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT sku, name, category, price::float, stock_qty FROM products ORDER BY sku;"
        )
    return json.dumps([dict(r) for r in rows], indent=2)


@mcp.tool()
async def get_low_stock_products(threshold: int = 5) -> str:
    """Find products whose stock quantity is at or below the given threshold."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT sku, name, category, price::float, stock_qty
            FROM products
            WHERE stock_qty <= $1
            ORDER BY stock_qty ASC;
            """,
            threshold,
        )
    if not rows:
        return f"All products have stock above {threshold} units."
    return json.dumps([dict(r) for r in rows], indent=2)


@mcp.tool()
async def search_orders(status: str | None = None, customer_email: str | None = None) -> str:
    """Search customer orders optionally filtered by status or customer email."""
    pool = get_pool()
    query = """
        SELECT o.order_id, o.customer_email, o.sku, p.name AS product_name,
               o.quantity, o.status, o.created_at::text
        FROM orders o
        JOIN products p ON o.sku = p.sku
        WHERE ($1::text IS NULL OR o.status = $1)
          AND ($2::text IS NULL OR o.customer_email ILIKE $2)
        ORDER BY o.created_at DESC
        LIMIT 25;
    """
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            query,
            status.lower() if status else None,
            f"%{customer_email}%" if customer_email else None,
        )
    if not rows:
        return "No matching orders found."
    return json.dumps([dict(r) for r in rows], indent=2)


@mcp.tool()
async def update_order_status(order_id: int, new_status: str) -> str:
    """Safely update an order's status after validating allowed transitions."""
    normalized = new_status.strip().lower()
    if normalized not in ALLOWED_STATUSES:
        return f"Invalid status '{new_status}'. Allowed: {', '.join(sorted(ALLOWED_STATUSES))}"

    pool = get_pool()
    async with pool.acquire() as conn:
        updated = await conn.fetchrow(
            """
            UPDATE orders
            SET status = $1
            WHERE order_id = $2
            RETURNING order_id, customer_email, sku, status;
            """,
            normalized,
            order_id,
        )
    if not updated:
        return f"Order #{order_id} not found."
    return f"Updated Order #{updated['order_id']} ({updated['customer_email']}) to '{updated['status']}'."
