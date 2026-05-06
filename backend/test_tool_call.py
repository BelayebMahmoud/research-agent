"""Test which Groq models produce valid tool calls with the real agent system prompt."""
import os, sys
from dotenv import load_dotenv
load_dotenv()

from langchain_groq import ChatGroq
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage

SYSTEM_PROMPT = """You are an expert research agent. Your job is to thoroughly \
research a topic and produce a comprehensive, well-structured report.

You have access to these tools:
  - web_search(query)                          -- search the web, returns 5 results
  - write_summary(topic, research_notes)       -- synthesize findings into a report
  - send_email(to, subject, body)              -- email the report to the user

Research strategy:
  1. Start with a broad search to get an overview of the topic.
  2. Identify gaps and search again with more specific queries.
  3. After 2-4 searches, you will have enough depth -- stop searching.
  4. Call write_summary ONCE with the topic and all key findings assembled
     from your searches. Do not call it more than once.
  5. If an email address was provided, call send_email with the report.
  6. Do NOT search more than 5 times total. Prioritize synthesis.

Rules:
  - ALWAYS end by calling write_summary. Never finish without producing a report.
  - Do NOT repeat a search query you have already used.
  - Keep research_notes in write_summary concise but complete.
"""

@tool
def web_search(query: str) -> str:
    """Search the web for information on a given query."""
    return f"Results for: {query}"

@tool
def write_summary(topic: str, research_notes: str) -> str:
    """Synthesize all gathered research into a structured final report."""
    return f"Summary for: {topic}"

@tool
def send_email(to: str, subject: str, body: str) -> str:
    """Send the completed research report to the user's email address."""
    return f"Email sent to {to}"

TOOLS = [web_search, write_summary, send_email]

models = [
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "llama-3.1-8b-instant",
    "qwen/qwen3-32b",
    "llama-3.3-70b-versatile",
]

messages = [
    SystemMessage(content=SYSTEM_PROMPT),
    HumanMessage(content="Research this topic thoroughly: Python asyncio best practices"),
]

for model_id in models:
    print(f"\nTesting: {model_id}")
    try:
        llm = ChatGroq(model=model_id, temperature=0)
        llm_with_tools = llm.bind_tools(TOOLS)
        resp = llm_with_tools.invoke(messages)
        if hasattr(resp, "tool_calls") and resp.tool_calls:
            tc = resp.tool_calls[0]
            print(f"  PASS  tool={tc['name']}  args={tc['args']}")
        else:
            print(f"  WARN  no tool call -- content: {(resp.content or '')[:80]}")
    except Exception as e:
        print(f"  FAIL  {str(e)[:120]}")
