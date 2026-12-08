import os
import secrets
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

from backend.db import init_db, close_db, get_pool
from backend.mcp_server import mcp

load_dotenv()

mcp_app = mcp.http_app(path="/mcp")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    async with mcp_app.lifespan(app):
        yield
    await close_db()


app = FastAPI(
    title="OrderPulse FastMCP + FastAPI Server",
    description="Production MCP server bridging AI agents to PostgreSQL.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def verify_bearer_token(request: Request, call_next):
    # Only enforce Bearer token on /mcp endpoints
    if request.url.path.startswith("/mcp"):
        expected_token = os.getenv("MCP_API_KEY", "").strip()
        if expected_token:
            auth_header = request.headers.get("Authorization", "")
            scheme, _, token = auth_header.partition(" ")

            if scheme.lower() != "bearer" or not secrets.compare_digest(token, expected_token):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid or missing Bearer token"},
                    headers={"WWW-Authenticate": "Bearer"},
                )

    return await call_next(request)


@app.get("/health")
async def health_check():
    pool = get_pool()
    async with pool.acquire() as conn:
        db_ok = await conn.fetchval("SELECT 1;")
    return {"status": "healthy", "database": db_ok == 1, "mcp_endpoint": "/mcp"}


app.mount("/", mcp_app)