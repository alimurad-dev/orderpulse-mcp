---
title: OrderPulse MCP
emoji: ⚡
colorFrom: blue
colorTo: green
sdk: gradio
app_file: app.py
pinned: false
---

# OrderPulse MCP â€” FastMCP + FastAPI + PostgreSQL Starter

A lightweight, production-ready **Model Context Protocol (MCP)** server built with **Python**, **FastMCP**, **FastAPI**, and **asyncpg (PostgreSQL)**. It enables AI agents (Claude Desktop, Cursor, OpenCode, n8n) to safely query live business inventory, track customer orders, and execute validated database updates.

## Features
- **Async PostgreSQL (`asyncpg`):** Non-blocking connection pooling with automatic schema & seed setup.
- **FastMCP + FastAPI Hybrid:** Exposes MCP tools/resources at `/mcp` alongside standard REST health endpoints at `/health`.
- **Bearer Token Security & Guardrails:** Constant-time Bearer token auth (`MCP_API_KEY`), parameterized SQL queries, and strict status allow-lists.
- **One-Command Docker Compose & Offline Pytest CI:** Memory-capped containers (`256MB`) and automated `pytest` verification.

## Quick Start (One-Command Docker Compose)

1. **Configure Environment:**
   ```bash
   cp .env.example .env
   ```

2. **Launch PostgreSQL + FastMCP Server:**
   ```bash
   docker compose up --build -d
   ```

3. **Verify Health Endpoint:**
   Open `http://localhost:8000/health` -> `{"status":"healthy","database":true,"mcp_endpoint":"/mcp"}`

## Local Python Setup & Tests

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --reload --port 8000
```

## Connect Your AI Agent (OpenCode / Cursor / Claude)

```json
{
  "mcpServers": {
    "orderpulse": {
      "url": "http://localhost:8000/mcp",
      "headers": {
        "Authorization": "Bearer change-me-to-a-strong-random-secret"
      }
    }
  }
}
```

## Bonus n8n Multi-MCP Workflow
Import `workflows/multi-mcp-operations-agent.json` into n8n to orchestrate both **OrderPulse MCP** and **Sheets Bridge MCP** from a single AI Agent.
