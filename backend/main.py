import logging
import json
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from agent.graph import run_research, stream_research

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Research Agent API", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ResearchRequest(BaseModel):
    topic: str
    email: Optional[str] = None


# ---------------------------------------------------------------------------
# POST /research  — synchronous, blocks until agent finishes
# ---------------------------------------------------------------------------

@app.post("/research")
async def research(req: ResearchRequest):
    if not req.topic.strip():
        raise HTTPException(status_code=400, detail="topic cannot be empty")

    logger.info(f"POST /research  topic='{req.topic}'")
    state = run_research(req.topic, req.email)

    return {
        "status":             state["status"],
        "iterations":         state["iterations"],
        "searches_performed": len(state["search_results"]),
        "summary":            state["summary"],
        "email_sent":         state["email_sent"],
    }


# ---------------------------------------------------------------------------
# GET /research/stream  — Server-Sent Events, streams agent steps live
# ---------------------------------------------------------------------------

@app.get("/research/stream")
async def research_stream(topic: str, email: Optional[str] = None):
    if not topic.strip():
        raise HTTPException(status_code=400, detail="topic cannot be empty")

    logger.info(f"GET /research/stream  topic='{topic}'")

    async def event_generator():
        # stream_research is a sync generator; iterate it directly
        # (FastAPI runs the route in a thread pool via anyio when needed,
        # but for SSE we keep it simple — Groq calls are fast enough)
        for event in stream_research(topic, email):
            yield {
                "data": json.dumps(event),
            }

    return EventSourceResponse(event_generator())


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {"status": "ok", "version": "2.0"}
