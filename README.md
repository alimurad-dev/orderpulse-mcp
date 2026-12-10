---
title: OrderPulse MCP
emoji: ⚡
colorFrom: blue
colorTo: green
sdk: gradio
app_file: app.py
pinned: false
---
# ⚡ OrderPulse MCP

**A production-ready Model Context Protocol (MCP) server that lets AI agents safely read and act on live business data — inventory, orders and customers in PostgreSQL.**

Built with **Python**, **FastMCP**, **FastAPI** and **asyncpg**.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-asyncpg-316192?style=flat&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?style=flat&logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?style=flat)

---

## Why this exists

Most "AI + database" demos hand the model a connection string and hope for the best. That is not something you can put in front of a real business.

OrderPulse exposes a **small, deliberate set of tools** instead: an agent can check stock levels, search orders, and move an order to its next status — and nothing else. Every input is validated, every query is parameterized, and every write is gated behind an allow-list.

## Features

| Area | What it does |
|---|---|
| **Async PostgreSQL** | Non-blocking connection pooling via `asyncpg`, with automatic schema creation and seed data on first boot |
| **FastMCP + FastAPI hybrid** | MCP tools and resources served at `/mcp`, a standard REST health endpoint at `/health` — one process, two interfaces |
| **Bearer-token auth** | Constant-time comparison against `MCP_API_KEY`, so the server is not open to anyone who finds the port |
| **Query guardrails** | Parameterized SQL only, plus a strict allow-list on order status transitions |
| **Docker Compose** | Full stack (app + database) in one command, containers memory-capped at 256 MB |
| **Offline test suite** | Mocked `pytest` tests that need no database, wired into GitHub Actions CI |

## Tools exposed to the agent

| Tool / resource | Description |
|---|---|
| `get_low_stock_products` | Products at or below a stock threshold (default 5) |
| `search_orders` | Orders filtered by status and/or customer email |
| `update_order_status` | Move an order to an allowed status — anything else is rejected |
| `db://inventory/summary` | Read-only MCP resource with an inventory overview string |

## Quick start

```bash
git clone https://github.com/alimurad-dev/orderpulse-mcp.git
cd orderpulse-mcp
cp .env.example .env            # set MCP_API_KEY to a strong random secret
docker compose up --build -d
```

Verify it is alive:

```bash
curl http://localhost:8000/health
# {"status":"healthy","database":true,"mcp_endpoint":"/mcp"}
```

### Running without Docker

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -v                          # fully mocked, no DB needed
uvicorn app.main:app --reload --port 8000
```

## Connect an AI agent

Add this to your MCP client config (Claude Desktop, Cursor, OpenCode, n8n):

```json
{
  "mcpServers": {
    "orderpulse": {
      "url": "http://localhost:8000/mcp",
      "headers": {
        "Authorization": "Bearer <your-MCP_API_KEY>"
      }
    }
  }
}
```

## Bonus: n8n multi-MCP workflow

`workflows/multi-mcp-operations-agent.json` orchestrates **OrderPulse MCP** and **Sheets Bridge MCP** from a single n8n AI Agent — the agent can check stock in PostgreSQL and push the follow-up into Google Sheets in one run.

## Project structure

```
orderpulse-mcp/
├── app.py                  # entrypoint
├── backend/
│   ├── db.py               # asyncpg pool, schema and seed data
│   ├── mcp_server.py       # FastMCP tools and resources
│   └── main.py             # FastAPI app, auth and /health
├── tests/                  # mocked pytest suite
├── workflows/              # n8n workflow exports
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/      # CI: pytest on every push
```

## What I'd build next

- Row-level scoping so one MCP instance can serve multiple tenants
- Structured audit logging of every tool call
- A read-only mode for demos where the agent should never write

## License

MIT

---

Built by [Ali Murad](https://github.com/alimurad-dev) — Python & AI developer, Lahore, Pakistan.
