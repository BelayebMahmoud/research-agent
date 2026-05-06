# agent/graph.py
# Wires agent_node, tools_node, and should_continue into a compiled LangGraph.
#
# Graph topology:
#
#   START
#     │
#     ▼
#   agent_node  ◄─────────────────┐
#     │                           │
#     │  should_continue()        │
#     ├──── "tools" ──► tools_node┘
#     │
#     └──── "end"  ──► END
#
# Calling graph.invoke(initial_state) runs the full loop synchronously.
# Calling graph.stream(initial_state) yields one event per node execution —
# used by the SSE endpoint in main.py to push live updates to the frontend.

import logging
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END

from .state import AgentState
from .nodes import agent_node, tools_node, should_continue, SYSTEM_PROMPT

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------------------

def build_graph() -> StateGraph:
    """Construct and compile the LangGraph agent graph.
    Called once at app startup. The returned compiled graph is reused
    for every research request.
    """

    builder = StateGraph(AgentState)

    # --- Nodes ---
    builder.add_node("agent", agent_node)
    builder.add_node("tools", tools_node)

    # --- Entry point ---
    builder.set_entry_point("agent")

    # --- Conditional edge after agent_node ---
    # should_continue() inspects state and returns "tools" or "end"
    builder.add_conditional_edges(
        source="agent",
        path=should_continue,
        path_map={
            "tools": "tools",   # LLM called a tool → execute it
            "end":   END,       # LLM is done (or MAX_ITERATIONS hit) → stop
        }
    )

    # --- Unconditional edge: after tools always go back to agent ---
    builder.add_edge("tools", "agent")

    return builder.compile()


# Compiled graph — import this instance in main.py
graph = build_graph()


# ---------------------------------------------------------------------------
# State factory — builds a clean initial AgentState for each request
# ---------------------------------------------------------------------------

def build_initial_state(topic: str, email: str | None = None) -> AgentState:
    """Create the starting AgentState for a new research run.

    The HumanMessage seeds the conversation. If an email address was
    provided we embed it in the message so the agent knows to call
    send_email at the end without needing a separate state field.
    """

    user_message = f"Research this topic thoroughly: {topic}"
    if email:
        user_message += f"\n\nWhen the report is complete, send it to: {email}"

    return AgentState(
        topic          = topic,
        messages       = [HumanMessage(content=user_message)],
        search_results = [],
        iterations     = 0,
        summary        = "",
        status         = "running",
        email_sent     = False,
    )


# ---------------------------------------------------------------------------
# Synchronous runner — used by POST /research
# ---------------------------------------------------------------------------

def run_research(topic: str, email: str | None = None) -> AgentState:
    """Run the full agent loop and return the final state.
    Blocks until the agent terminates (natural stop or MAX_ITERATIONS).

    This is the simple path for callers that don't need live streaming.
    """

    initial_state = build_initial_state(topic, email)

    logger.info(f"[run_research] Starting. topic='{topic}' email={email}")

    try:
        final_state: AgentState = graph.invoke(initial_state)

        # If the agent exited without producing a summary (e.g. LLM error at
        # iteration 0), surface that as a failure rather than returning an
        # ambiguous "running" status.
        if not final_state.get("summary"):
            final_state = dict(final_state)
            final_state["status"] = "failed"
            final_state["summary"] = "Research did not complete — the agent terminated without producing a report. This is often caused by an API rate limit. Please try again in a moment."

        logger.info(
            f"[run_research] Complete. "
            f"iterations={final_state['iterations']} "
            f"summary_len={len(final_state['summary'])} "
            f"email_sent={final_state['email_sent']}"
        )
        return final_state

    except Exception as e:
        logger.error(f"[run_research] Graph execution failed: {e}")
        # Return a failed state so the API can surface the error cleanly
        return AgentState(
            topic          = topic,
            messages       = [],
            search_results = [],
            iterations     = 0,
            summary        = f"Research failed: {e}",
            status         = "failed",
            email_sent     = False,
        )


# ---------------------------------------------------------------------------
# Streaming runner — used by GET /research/stream (SSE)
# ---------------------------------------------------------------------------

def stream_research(topic: str, email: str | None = None):
    """Generator that yields structured event dicts as the agent runs.
    Each yield corresponds to one node completing in the graph.

    Consumed by the FastAPI SSE endpoint in main.py, which serialises
    each dict to JSON and pushes it to the frontend via Server-Sent Events.

    Yield shape:
        { "type": str, "content": str, "iteration": int }

    Types:
        "start"     — research has begun
        "searching" — agent called web_search (includes query)
        "result"    — web_search returned results
        "writing"   — agent called write_summary
        "emailing"  — agent called send_email
        "complete"  — final report ready (content = full markdown report)
        "error"     — something went wrong
    """

    initial_state = build_initial_state(topic, email)
    iteration     = 0

    yield {
        "type":      "start",
        "content":   f"Research started: \"{topic}\"",
        "iteration": 0,
    }

    logger.info(f"[stream_research] Streaming. topic='{topic}'")

    try:
        # graph.stream() yields { node_name: partial_state_update } per step
        for step in graph.stream(initial_state):
            node_name    = next(iter(step))       # e.g. "agent" or "tools"
            node_output  = step[node_name]        # partial state dict

            messages = node_output.get("messages", [])
            if messages:
                last = messages[-1]
                iteration = node_output.get("iterations", iteration)

                # ---- Events from the AGENT node ----
                if node_name == "agent":
                    # Check what tool(s) the LLM decided to call
                    tool_calls = getattr(last, "tool_calls", [])
                    for tc in tool_calls:
                        name = tc["name"]
                        args = tc.get("args", {})

                        if name == "web_search":
                            yield {
                                "type":      "searching",
                                "content":   f"Searching: \"{args.get('query', '')}\"",
                                "iteration": iteration,
                            }
                        elif name == "write_summary":
                            yield {
                                "type":      "writing",
                                "content":   "Writing research report...",
                                "iteration": iteration,
                            }
                        elif name == "send_email":
                            yield {
                                "type":      "emailing",
                                "content":   f"Sending report to {args.get('to', '')}...",
                                "iteration": iteration,
                            }

                # ---- Events from the TOOLS node ----
                elif node_name == "tools":
                    from langchain_core.messages import ToolMessage
                    if isinstance(last, ToolMessage):
                        content = last.content or ""

                        # Determine which tool just completed from message content
                        if "result" in content.lower() or "found" in content.lower():
                            # Truncate long search result previews for the status feed
                            preview = content[:120] + "..." if len(content) > 120 else content
                            yield {
                                "type":      "result",
                                "content":   preview,
                                "iteration": iteration,
                            }
                        elif "sent" in content.lower() or "email" in content.lower():
                            yield {
                                "type":      "result",
                                "content":   content,
                                "iteration": iteration,
                            }

            # Yield the final summary as a "complete" event
            summary = node_output.get("summary", "")
            if summary:
                searches = len([
                    m for m in (node_output.get("search_results") or [])
                ])
                yield {
                    "type":      "complete",
                    "content":   summary,
                    "iteration": iteration,
                    "meta": {
                        "iterations":        iteration,
                        "searches_performed": searches,
                        "email_sent":        node_output.get("email_sent", False),
                    }
                }

    except Exception as e:
        logger.error(f"[stream_research] Streaming error: {e}")
        yield {
            "type":      "error",
            "content":   f"Agent encountered an error: {e}",
            "iteration": iteration,
        }