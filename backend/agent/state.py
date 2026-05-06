# agent/state.py
# Shared memory for the entire agent run.
# Every node reads from this object and returns a PARTIAL update.
# LangGraph merges partial updates automatically.

from typing import TypedDict, Annotated
import operator


class AgentState(TypedDict):
    topic: str                  # User's research topic — set once, never mutated
    messages: list              # Full conversation history the LLM reads each iteration
                                # Grows each loop: AIMessages (tool calls) + ToolMessages (results)

    search_results: list[dict]  # Accumulates ALL Tavily results across every search
                                # Each dict: { "title", "url", "content", "score" }
                                # Stored here in full; messages only hold truncated previews

    iterations: int             # Loop counter — checked in should_continue() to enforce MAX_ITERATIONS
    summary: str                # Final report markdown — empty string until write_summary runs
    status: str                 # "running" | "complete" | "failed"
    email_sent: bool            # True only after Resend/smtplib confirms delivery