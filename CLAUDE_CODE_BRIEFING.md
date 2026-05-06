# CLAUDE CODE BRIEFING — Research Agent (Project 2)
> Read this fully before touching any file.
> This is the current-state brief for Claude Code CLI.

---

## 🎯 What This Project Is

A **LangGraph-powered autonomous Research Agent**. Given a topic, it:
1. Searches the web multiple times with different queries (Tavily API)
2. Decides on its own when it has enough information
3. Synthesizes findings into a structured markdown report
4. Optionally sends the report via email

This is NOT a chatbot. The LLM is the decision-making brain of a dynamic
loop — it chooses which tools to call, in what order, and when to stop.

---

## 📁 Project Structure

```
research-agent/
├── backend/
│   ├── .env                  ← API keys (GROQ_API_KEY, TAVILY_API_KEY, etc.)
│   ├── .venv/                ← Python virtual environment
│   ├── test_agent.py         ← End-to-end test (run this to verify agent works)
│   ├── check_groq_models.py  ← Lists all available Groq models for this API key
│   ├── requirements.txt
│   └── agent/
│       ├── __init__.py       ← Empty, makes agent/ a package
│       ├── state.py          ← ✅ COMPLETE
│       ├── tools.py          ← ✅ COMPLETE (needs working LLM model)
│       ├── nodes.py          ← ✅ COMPLETE (needs working LLM model)
│       ├── graph.py          ← ✅ COMPLETE
│       └── main.py           ← ❌ NOT STARTED (Step 5)
├── frontend/                 ← ❌ NOT STARTED (Step 6)
├── docker-compose.yml        ← ❌ NOT STARTED (Step 7)
└── README.md                 ← ❌ NOT STARTED (Step 8)
```

---

## ✅ What Is Already Built

### `agent/state.py` — COMPLETE
AgentState TypedDict with these fields:
```python
topic: str           # Research topic, never mutated
messages: list       # Full LLM conversation history
search_results: list[dict]  # All Tavily results accumulated
iterations: int      # Loop counter
summary: str         # Final report (empty until write_summary runs)
status: str          # "running" | "complete" | "failed"
email_sent: bool     # True after confirmed email delivery
```

### `agent/tools.py` — COMPLETE
Three @tool decorated functions:
- `web_search(query)` — calls Tavily API, returns formatted results string
- `write_summary(topic, research_notes)` — calls LLM, returns markdown report
- `send_email(to, subject, body)` — calls Resend API, returns confirmation
- `TOOLS = [web_search, write_summary, send_email]` — registry at bottom

### `agent/nodes.py` — COMPLETE
- `agent_node(state)` — calls LLM with full message history, returns AIMessage with tool call
- `tools_node(state)` — executes tool via ToolNode, updates state fields
- `should_continue(state)` — conditional edge: returns "tools" or "end"
- `MAX_ITERATIONS = 5` — hard loop guard
- Uses `langgraph.prebuilt.ToolNode` (NOT ToolExecutor — that was removed)

### `agent/graph.py` — COMPLETE
- `build_graph()` — compiles StateGraph: START → agent → [tools → agent]* → END
- `graph` — module-level compiled instance, import this in main.py
- `build_initial_state(topic, email)` — factory for fresh AgentState
- `run_research(topic, email)` — synchronous runner, returns final state
- `stream_research(topic, email)` — generator yielding event dicts for SSE

---

## 🔴 Current Blocker

**The LLM model is broken.** All Groq model names tried so far have either
been decommissioned or failed tool calling. The agent cannot make a single
LLM call.

**Tried and failed:**
- `llama-3.3-70b-versatile` → malformed tool call format
- `llama3-groq-70b-8192-tool-use-preview` → decommissioned
- `meta-llama/llama-4-maverick-17b-128e-instruct` → not yet tested

**What needs to happen:**
1. Run `python check_groq_models.py` to list available models
2. Pick a model that supports tool/function calling
3. Update the model string in BOTH `tools.py` AND `nodes.py`
4. Run `python test_agent.py` and confirm it passes

**The LLM client block to change (same in both files):**
```python
from langchain_groq import ChatGroq
_llm = ChatGroq(model="REPLACE_THIS", temperature=0)
```

**test_agent.py expected output when working:**
```
✅ STATUS:     complete
✅ ITERATIONS: 3-4
✅ SEARCHES:   2-3
✅ EMAIL SENT: False
--- REPORT PREVIEW ---
## Research Report: LangGraph agent frameworks 2025
### Executive Summary...
```

---

## 🔑 Environment Variables (backend/.env)

```
GROQ_API_KEY=gsk_...          ← LLM provider (current)
TAVILY_API_KEY=tvly-...       ← Web search
RESEND_API_KEY=re_...         ← Email (optional, skipped if missing)
RESEND_FROM_EMAIL=...         ← Email sender (optional)
```

---

## 📦 Installed Dependencies

```
langgraph
langchain
langchain-groq
langchain-community
tavily-python
resend
python-dotenv
fastapi
uvicorn
sse-starlette
pydantic
```

---

## 🔄 Build Order — Remaining Steps

```
Step 4 — graph.py          ✅ DONE
                            ↓
Step 5 — main.py           ❌ TODO NEXT
  FastAPI app with:
    POST /research          → calls run_research(), returns final state JSON
    GET  /research/stream   → SSE endpoint, calls stream_research() generator
    GET  /health            → { "status": "ok", "version": "2.0" }
  CORS configured for frontend (localhost:5173)
  Pydantic request model: ResearchRequest(topic: str, email: str | None)
                            ↓
Step 6 — Frontend          ❌ TODO
  React + Vite
  3 states: INPUT → RUNNING (live feed) → COMPLETE (report)
  SSE with EventSource API
  Markdown rendering of final report
  Download report as .md button
                            ↓
Step 7 — Docker            ❌ TODO
  Dockerfile for backend
  Dockerfile for frontend
  docker-compose.yml
                            ↓
Step 8 — Deploy + README   ❌ TODO
  Railway.app deployment
  README with live URL + demo GIF
```

---

## 🌐 API Design (for main.py)

### POST /research
```json
// Request
{ "topic": "agentic AI trends 2025", "email": "user@example.com" }

// Response
{
  "status": "complete",
  "iterations": 4,
  "searches_performed": 3,
  "summary": "## Research Report...",
  "email_sent": true
}
```

### GET /research/stream (SSE)
```
?topic=agentic+AI+trends&email=user@example.com

Streams:
  data: {"type": "start",     "content": "Research started: ...", "iteration": 0}
  data: {"type": "searching", "content": "Searching: \"...\"",    "iteration": 1}
  data: {"type": "result",    "content": "Found 5 results...",    "iteration": 1}
  data: {"type": "writing",   "content": "Writing report...",     "iteration": 3}
  data: {"type": "complete",  "content": "## Research Report...", "iteration": 4}
```

---

## ⚠️ Architecture Rules — Do Not Violate

1. **Never change AgentState fields** — all nodes depend on this contract
2. **ToolNode not ToolExecutor** — ToolExecutor was removed in LangGraph 0.2+
3. **Partial state updates only** — nodes return dicts with only changed fields
4. **SystemMessage injected every agent_node call** — not stored in state
5. **stream_research() is a generator** — SSE endpoint must iterate it with async
6. **CORS must allow localhost:5173** — Vite dev server default port
7. **MAX_ITERATIONS = 5** — never remove this guard

---

## 🧠 Key Architecture Decisions Already Made

- Email embedded in HumanMessage content, not a separate state field
- Full Tavily results in `search_results`, truncated previews in `messages`
- `write_summary` calls the LLM a second time for synthesis (not the agent LLM)
- `graph` is compiled once at module import, reused per request
- SSE events typed as: start / searching / result / writing / emailing / complete / error

---

## 🚀 Instructions for Claude Code

**Immediate task:**
1. Read all files in `backend/agent/` to understand current state
2. Run `python check_groq_models.py` to find available models
3. Fix the LLM model in `tools.py` and `nodes.py`
4. Run `python test_agent.py` — iterate until STATUS is "complete"
5. Once test passes, implement `backend/main.py` per the API design above
6. Then proceed with frontend, Docker, and deployment in order

**Do not:**
- Change the AgentState structure
- Replace ToolNode with ToolExecutor
- Skip the test before moving to main.py
- Change the graph topology

**Current working directory for all commands:** `backend/`

**Activate venv first:**
```bash
cd backend
.venv\Scripts\activate   # Windows
```

---

*Status: Steps 1-4 complete. Blocked on LLM model. Step 5 next after unblock.*
*Last updated: Session handoff to Claude Code CLI*
