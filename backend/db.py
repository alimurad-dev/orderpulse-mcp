import os
import asyncio
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/orderpulse"
)

pool: asyncpg.Pool | None = None


async def init_db() -> None:
    global pool
    use_ssl = "require" if "neon.tech" in DATABASE_URL else None

    for attempt in range(1, 4):
        try:
            pool = await asyncpg.create_pool(
                DATABASE_URL,
                min_size=1,
                max_size=5,
                ssl=use_ssl,
                command_timeout=30,
            )
            async with pool.acquire() as conn:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS products (
                        sku TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        category TEXT NOT NULL,
                        price NUMERIC(10, 2) NOT NULL,
                        stock_qty INTEGER NOT NULL
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS orders (
                        order_id SERIAL PRIMARY KEY,
                        customer_email TEXT NOT NULL,
                        sku TEXT REFERENCES products(sku),
                        quantity INTEGER NOT NULL,
                        status TEXT NOT NULL DEFAULT 'pending',
                        created_at TIMESTAMP DEFAULT NOW()
                    );
                """)

                count = await conn.fetchval("SELECT COUNT(*) FROM products;")
                if count == 0:
                    await conn.execute("""
                        INSERT INTO products (sku, name, category, price, stock_qty) VALUES
                        ('SKU-101', 'Wireless Mechanical Keyboard', 'Peripherals', 89.99, 42),
                        ('SKU-102', 'USB-C 4K Docking Station', 'Accessories', 129.50, 4),
                        ('SKU-103', '27-inch IPS Monitor', 'Displays', 249.00, 15),
                        ('SKU-104', 'Noise-Cancelling Headset', 'Audio', 74.00, 2);
                    """)
                    await conn.execute("""
                        INSERT INTO orders (customer_email, sku, quantity, status) VALUES
                        ('sara@example.com', 'SKU-102', 2, 'pending'),
                        ('bilal@example.com', 'SKU-101', 1, 'shipped'),
                        ('ayesha@example.com', 'SKU-104', 1, 'pending');
                    """)
            return
        except Exception:
            if attempt == 3:
                raise
            await asyncio.sleep(2)


async def close_db() -> None:
    global pool
    if pool:
        await pool.close()


def get_pool() -> asyncpg.Pool:
    if pool is None:
        raise RuntimeError("Database pool is not initialized.")
    return pool