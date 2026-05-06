# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A LangGraph-powered autonomous research agent. Given a topic, it searches the web multiple times, decides when it has enough information, synthesizes a structured markdown report, and optionally emails it.

**Stack:** FastAPI backend · LangGraph agent · Groq LLM (`llama-3.3-70b-versatile`) · Tavily web search · Resend email · React+Vite frontend · Docker Compose

## Commands

**Run backend (from `backend/`):**
```powershell
.\.venv\Scripts\uvicorn.exe main:app --reload --port 8000
```

**Run frontend (from `frontend/`):**
```powershell
npm run dev
```

**Run docker compose (from root):**
```powershell
docker compose up --build
```

**End-to-end agent test (bypasses FastAPI):**
```powershell
cd backend
.\.venv\Scripts\python.exe test_agent.py
```

**List available Groq models:**
```powershell
cd backend
.\.venv\Scripts\python.exe check_groq_models.py
```

## Environment Variables

`backend/.env`:
```
GROQ_API_KEY=...
TAVILY_API_KEY=...
RESEND_API_KEY=...          # optional — email silently skipped if absent
RESEND_FROM_EMAIL=...       # optional — defaults to agent@resend.dev
```

Frontend env (for production builds):
```
VITE_API_BASE=https://your-backend-url   # defaults to http://localhost:8000
```

## Architecture

The agent is a LangGraph state machine:
```
START → agent_node → (should_continue) → tools_node → agent_node → ... → END
```

**Key files:**
- `backend/agent/state.py` — `AgentState` TypedDict (topic, messages, search_results, iterations, summary, status, email_sent)
- `backend/agent/tools.py` — Three `@tool` functions: `web_search` (Tavily), `write_summary` (Groq synthesis), `send_email` (Resend)
- `backend/agent/nodes.py` — `agent_node` (LLM call), `tools_node` (ToolNode executor), `should_continue` (conditional edge, enforces `MAX_ITERATIONS=5`)
- `backend/agent/graph.py` — Graph assembly; exports `run_research()` (sync) and `stream_research()` (SSE generator)
- `backend/main.py` — FastAPI: `POST /research`, `GET /research/stream` (SSE), `GET /health`
- `frontend/src/App.jsx` — 3-state UI: INPUT → RUNNING (live SSE feed) → COMPLETE (markdown report + download)

**LLM:** `llama-3.3-70b-versatile` via Groq, `temperature=0`. Used in both `nodes.py` (agent reasoning) and `tools.py` (`write_summary` synthesis call).

**State flow:** `agent_node` prepends `SYSTEM_PROMPT` on every call. `tools_node` runs the tool via `ToolNode` and writes side-effect updates (`search_results`, `summary`, `status`, `email_sent`) based on which tool ran.

**Groq rate limits:** The free tier (~30 req/min for 70B) will cause silent early termination if requests follow each other too quickly. `run_research()` in `graph.py` detects an empty summary and sets `status="failed"` with a human-readable message.

**SSE streaming:** `stream_research()` wraps `graph.stream()` and yields typed event dicts: `start | searching | result | writing | emailing | complete | error`. `main.py` wraps this in `EventSourceResponse`. Frontend uses `EventSource` API.

**Docker:** Backend `Dockerfile` uses `python:3.11-slim`. Frontend uses multi-stage build (node builder → nginx). `VITE_API_BASE` build arg configures the API URL at image build time.

## Remaining Work

- Deploy to Railway (backend service + frontend static/service)
- Write `README.md` with live URL and setup instructions
- Record demo GIF for the README
