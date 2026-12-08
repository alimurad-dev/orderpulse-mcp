import os
import secrets
import gradio as gr
from fastapi import Request
from fastapi.responses import JSONResponse
from backend.db import init_db, close_db, get_pool
from backend.mcp_server import mcp

mcp_app = mcp.http_app(path="/mcp")

with gr.Blocks(title="OrderPulse MCP Server") as demo:
    gr.Markdown(
        '''
        # OrderPulse MCP Server (Live)
        - **MCP Endpoint:** `/mcp` (Bearer Token Protected)
        - **Health Endpoint:** `/health`
        '''
    )

# Gradio's internal FastAPI app
app = demo.app

@app.on_event("startup")
async def startup():
    await init_db()

@app.on_event("shutdown")
async def shutdown():
    await close_db()

@app.middleware("http")
async def verify_bearer_token(request: Request, call_next):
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

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)