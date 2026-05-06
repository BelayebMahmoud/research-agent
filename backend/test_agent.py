# backend/test_agent.py
import logging
logging.basicConfig(level=logging.INFO)

from agent.graph import run_research

print("=" * 50)
print("Running full agent test...")
print("=" * 50)

result = run_research("LangGraph agent frameworks 2025")

print("\nSTATUS:    ", result["status"])
print("ITERATIONS:", result["iterations"])
print("SEARCHES:  ", len(result["search_results"]))
print("EMAIL SENT:", result["email_sent"])
print("\n--- REPORT PREVIEW (first 500 chars) ---\n")
print(result["summary"][:500])