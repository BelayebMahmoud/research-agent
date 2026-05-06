# agent/nodes.py
# Two nodes that form the core of the LangGraph agent loop.
#
# AGENT NODE  — calls the LLM, produces a tool call or signals completion
# TOOLS NODE  — executes whatever tool the agent decided to call
#
# Neither node knows about the other. They communicate exclusively
# through AgentState. LangGraph wires them together in graph.py.

import logging
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage, AIMessage
from langgraph.prebuilt import ToolNode
from langchain_groq import ChatGroq

from .state import AgentState
from .tools import TOOLS

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MAX_ITERATIONS = 5

# LLM bound with tools so it knows their signatures and can emit tool call JSON

_llm = ChatGroq(model="meta-llama/llama-4-scout-17b-16e-instruct", temperature=0)
_llm_with_tools = _llm.bind_tools(TOOLS, parallel_tool_calls=False)

# ToolExecutor maps tool call names → functions and runs them
#_tool_executor = ToolExecutor(TOOLS)
_tools_node_executor = ToolNode(TOOLS)


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are an expert research agent. Your job is to thoroughly \
research a topic and produce a comprehensive, well-structured report.

You have access to these tools:
  - web_search(query)                          — search the web, returns 5 results
  - write_summary(topic, research_notes)       — synthesize findings into a report
  - send_email(to, subject, body)              — email the report to the user

Research strategy:
  1. Start with a broad search to get an overview of the topic.
  2. Identify gaps and search again with more specific queries.
  3. After 2–4 searches, you will have enough depth — stop searching.
  4. Call write_summary ONCE with the topic and all key findings assembled
     from your searches. Do not call it more than once.
  5. If an email address was provided, call send_email with the report.
  6. Do NOT search more than 5 times total. Prioritize synthesis.

Rules:
  - ALWAYS end by calling write_summary. Never finish without producing a report.
  - Do NOT repeat a search query you have already used.
  - Keep research_notes in write_summary concise but complete — include key
    facts, figures, and source URLs gathered across all searches.
"""

# ---------------------------------------------------------------------------
# Node 1 — Agent Node
# ---------------------------------------------------------------------------

def agent_node(state: AgentState) -> dict:
    """Call the LLM with the full message history.
    The LLM reads everything that has happened so far and decides:
      - which tool to call next (web_search / write_summary / send_email), OR
      - to stop (returns an AIMessage with no tool_calls)

    Returns a partial state update:
      { "messages": [new AIMessage], "iterations": incremented }
    """

    logger.info(f"[agent_node] iteration={state['iterations']} "
                f"messages={len(state['messages'])}")

    # Short-circuit: skip the LLM call when there is nothing left to do.
    # Conditions to stop without calling the LLM:
    #   - Summary is written (status == "complete"), AND
    #   - Either no email was requested, OR send_email was already attempted.
    # This prevents a redundant LLM call after send_email that Groq rejects.
    if state.get("status") == "complete":
        # Email is requested when build_initial_state() embeds "send it to" in the
        # first HumanMessage.
        first_msg = state["messages"][0] if state["messages"] else None
        email_requested = first_msg and "send it to" in getattr(first_msg, "content", "")

        email_attempted = any(
            tc.get("name") == "send_email"
            for m in state["messages"]
            if hasattr(m, "tool_calls") and m.tool_calls
            for tc in m.tool_calls
        )

        if not email_requested or email_attempted:
            logger.info("[agent_node] Task complete (email done or not needed) — skipping LLM call.")
            return {
                "messages":   state["messages"] + [AIMessage(content="", tool_calls=[])],
                "iterations": state["iterations"] + 1,
            }

    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]

    try:
        response: AIMessage = _llm_with_tools.invoke(messages)
        logger.info(
            f"[agent_node] LLM response: tool_calls={bool(response.tool_calls)} "
            f"content_length={len(response.content or '')}"
        )
    except Exception as e:
        logger.error(f"[agent_node] LLM call failed: {e}")
        # Inject a synthetic AIMessage with no tool calls so should_continue()
        # routes to END rather than crashing the graph
        response = AIMessage(
            content=f"Agent encountered an error: {e}. Ending research.",
            tool_calls=[]
        )

    return {
        "messages":   state["messages"] + [response],
        "iterations": state["iterations"] + 1,
    }


# ---------------------------------------------------------------------------
# Node 2 — Tools Node
# ---------------------------------------------------------------------------
def tools_node(state: AgentState) -> dict:
    """Execute the tool call found in the last AIMessage using ToolNode."""

    last_message = state["messages"][-1]

    if not last_message.tool_calls:
        logger.warning("[tools_node] Called with no tool_calls in last message.")
        return {}

    # ToolNode expects {"messages": [...]} and returns {"messages": [...]}
    result = _tools_node_executor.invoke({"messages": state["messages"]})
    new_messages = state["messages"] + [result["messages"][-1]]

    updates = {"messages": new_messages}

    # Side effects — check what tool just ran and update state accordingly
    last_tool_msg = result["messages"][-1]
    content = last_tool_msg.content or ""

    tool_name = last_message.tool_calls[0]["name"]
    tool_args = last_message.tool_calls[0].get("args", {})

    if tool_name == "web_search":
        current = state.get("search_results", [])
        updates["search_results"] = current + [{
            "query":  tool_args.get("query", ""),
            "result": content,
        }]

    elif tool_name == "write_summary":
        if len(content) > 100:
            updates["summary"] = content
            updates["status"]  = "complete"
            logger.info("[tools_node] Summary written to state.")

    elif tool_name == "send_email":
        updates["email_sent"] = "successfully sent" in content.lower()
        logger.info(f"[tools_node] email_sent={updates['email_sent']}")

    return updates



# ---------------------------------------------------------------------------
# Conditional Edge — should_continue
# ---------------------------------------------------------------------------

def should_continue(state: AgentState) -> str:
    """Decide whether to loop back to the agent or terminate.
    This function IS the conditional edge in the LangGraph graph.
    It is pure Python — no LLM call, no side effects.

    Returns:
      "tools"  → route to tools_node (agent called a tool)
      "end"    → route to END (task complete or safety limit hit)
    """

    # Hard safety guard — never let the agent loop past MAX_ITERATIONS
    if state["iterations"] >= MAX_ITERATIONS:
        logger.warning(
            f"[should_continue] MAX_ITERATIONS ({MAX_ITERATIONS}) reached. "
            "Forcing termination."
        )
        return "end"

    last_message = state["messages"][-1]

    # If the LLM produced tool calls, continue to tools_node
    if isinstance(last_message, AIMessage) \
            and hasattr(last_message, "tool_calls") \
            and last_message.tool_calls:
        logger.info(
            f"[should_continue] Tool call detected: "
            f"{[tc['name'] for tc in last_message.tool_calls]} → routing to tools"
        )
        return "tools"

    # No tool calls — agent is done
    logger.info("[should_continue] No tool calls. Routing to end.")
    return "end"