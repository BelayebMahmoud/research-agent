# agent/tools.py
# Three tools the LLM can call during the agent loop.
# Each is a plain Python function wrapped with @tool so LangChain can
# bind it to the LLM and route calls through the ToolExecutor in nodes.py.
#
# Tool descriptions matter — the LLM reads them to decide which tool to call.
# Keep them precise and unambiguous.

import os
import logging
from dotenv import load_dotenv
from langchain_core.tools import tool

load_dotenv()
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Clients (initialized once at import time)
# ---------------------------------------------------------------------------

from tavily import TavilyClient
_tavily = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])

from langchain_groq import ChatGroq
_llm = ChatGroq(model="meta-llama/llama-4-scout-17b-16e-instruct", temperature=0)

import resend
resend.api_key = os.getenv("RESEND_API_KEY", "")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MAX_RESULT_CONTENT_CHARS = 500   # Truncation limit stored in search_results
MAX_RESULTS_PER_SEARCH   = 5    # Tavily max_results per call

# ---------------------------------------------------------------------------
# Tool 1 — web_search
# ---------------------------------------------------------------------------

@tool
def web_search(query: str) -> str:
    """Search the web for information on a given query.
    Use this to gather facts, recent news, and source material about the research topic.
    Call multiple times with different, increasingly specific queries to build depth.
    Returns a formatted summary of the top results with titles, URLs, and content snippets."""

    logger.info(f"[web_search] query='{query}'")

    try:
        response = _tavily.search(query=query, max_results=MAX_RESULTS_PER_SEARCH)
        results  = response.get("results", [])

        if not results:
            logger.warning(f"[web_search] No results returned for: '{query}'")
            return "No results found for this query. Try a different or broader search term."

        # Build a readable summary for the messages list (token-efficient)
        lines = [f"Found {len(results)} results for '{query}':\n"]
        for i, r in enumerate(results, 1):
            title   = r.get("title",   "No title")
            url     = r.get("url",     "")  
            content = r.get("content", "")[:MAX_RESULT_CONTENT_CHARS]
            score   = r.get("score",   0)
            lines.append(
                f"[{i}] {title} (relevance: {score:.2f})\n"
                f"    URL: {url}\n"
                f"    {content}\n"
            )

        return "\n".join(lines)

    except Exception as e:
        logger.error(f"[web_search] Tavily error: {e}")
        return f"Search failed: {str(e)}. Try a different query or continue with existing results."


# ---------------------------------------------------------------------------
# Tool 2 — write_summary
# ---------------------------------------------------------------------------

@tool
def write_summary(topic: str, research_notes: str) -> str:
    """Synthesize all gathered research into a structured final report.
    Call this ONCE after you have gathered enough information (typically 2–4 searches).
    Pass the topic and all key findings from your research.
    This produces the final markdown report that will be shown to the user.
    Always call this tool before finishing — never stop without producing a report."""

    logger.info(f"[write_summary] Synthesizing report for topic='{topic}'")

    prompt = f"""You are a professional research analyst. Based on the following research notes 
about the topic "{topic}", write a comprehensive, well-structured research report in Markdown.

Research notes:
{research_notes}

The report MUST include these sections:
1. **Executive Summary** — 2–3 sentence overview of the most important findings
2. **Key Findings** — 5–7 bullet points, each with a concrete fact or insight
3. **Main Trends Identified** — analysis of patterns across sources, with evidence
4. **Notable Sources** — list of the most relevant URLs cited in the research
5. **Knowledge Gaps** — what could not be confirmed or requires further research
6. **Conclusion** — synthesis of what this means and why it matters

Be specific. Cite sources where possible. Use clear, professional language.
Do not pad with filler. Every sentence should add information value."""

    try:
        response = _llm.invoke(prompt)
        report   = response.content

        if not report or len(report) < 100:
            raise ValueError("LLM returned an unusably short report.")

        logger.info(f"[write_summary] Report generated ({len(report)} chars)")
        return report

    except Exception as e:
        logger.error(f"[write_summary] Error: {e}")
        # Return a minimal fallback so the agent has something to deliver
        return (
            f"## Research Report: {topic}\n\n"
            f"**Note:** Full synthesis failed ({e}). Raw research notes follow:\n\n"
            f"{research_notes[:2000]}"
        )


# ---------------------------------------------------------------------------
# Tool 3 — send_email
# ---------------------------------------------------------------------------

@tool
def send_email(to: str, subject: str, body: str) -> str:
    """Send the completed research report to the user's email address.
    Only call this AFTER write_summary has produced the final report.
    The body should be the full markdown report from write_summary.
    Returns a confirmation message or an error description if delivery fails."""

    logger.info(f"[send_email] Sending to='{to}' subject='{subject}'")

    if not resend.api_key:
        logger.warning("[send_email] RESEND_API_KEY not set — skipping email.")
        return "Email skipped: RESEND_API_KEY is not configured."

    from_address = os.getenv("RESEND_FROM_EMAIL", "Research Agent <agent@resend.dev>")

    # Convert markdown to basic HTML for email rendering
    html_body = _markdown_to_html(body)

    try:
        result = resend.Emails.send({
            "from":    from_address,
            "to":      [to],
            "subject": subject,
            "html":    html_body,
        })
        logger.info(f"[send_email] Delivered. id={result.get('id')}")
        return f"Email successfully sent to {to}. Delivery ID: {result.get('id')}"

    except Exception as e:
        logger.error(f"[send_email] Resend error: {e}")
        return (
            f"Email delivery failed: {str(e)}. "
            "The research report is still available in the UI."
        )


# ---------------------------------------------------------------------------
# Helper — minimal markdown → HTML converter (no extra dependencies)
# ---------------------------------------------------------------------------

def _markdown_to_html(md: str) -> str:
    """Convert a markdown string to basic HTML for email delivery.
    Handles headings, bold, bullet lists, and paragraphs.
    Not a full MD renderer — just enough for a clean email."""

    import re
    lines  = md.split("\n")
    output = []

    for line in lines:
        # Headings
        if line.startswith("### "):
            output.append(f"<h3>{line[4:]}</h3>")
        elif line.startswith("## "):
            output.append(f"<h2>{line[3:]}</h2>")
        elif line.startswith("# "):
            output.append(f"<h1>{line[2:]}</h1>")
        # Bullet points
        elif line.startswith("- ") or line.startswith("* "):
            output.append(f"<li>{line[2:]}</li>")
        # Blank line → paragraph break
        elif line.strip() == "":
            output.append("<br>")
        else:
            output.append(f"<p>{line}</p>")

    html = "\n".join(output)

    # Bold: **text**
    html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html)

    return (
        "<html><body style='font-family: Georgia, serif; max-width: 700px; "
        f"margin: 40px auto; line-height: 1.7;'>{html}</body></html>"
    )


# ---------------------------------------------------------------------------
# Tool registry — imported by nodes.py and graph.py
# ---------------------------------------------------------------------------

TOOLS = [web_search, write_summary, send_email]