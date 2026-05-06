# PROJECT CONTEXT — Research Agent (Project 2)
> Upload this file to Claude Desktop before starting any session on this project.
> Read fully before writing a single line of code.

---

## 👤 Developer Profile

- **Level:** 4th year Software Engineering student (4/5 years)
- **Goal:** Summer internship in Full Stack AI / Agentic AI
- **Background:** Java / Spring Boot developer, actively transitioning to Python AI stack
- **Python comfort level:** Functional — completed Project 1 independently
- **This is:** Portfolio Project #2 of 2 (built immediately after Project 1)

---

## ✅ Project 1 — Already Completed (Reference)

Project 1 is a fully working RAG Chatbot. It is relevant here because:
- The FastAPI backend pattern is reused in Project 2
- The OpenAI API integration is already familiar
- Docker + deployment workflow is already known
- The README and GitHub structure pattern carries over

**Project 1 stack (already mastered):**
```
FastAPI · LangChain · ChromaDB · OpenAI API · React · Docker · Railway
```

**What Project 1 taught:**
- Fixed pipeline architecture (load → chunk → embed → retrieve → generate)
- LangChain chains and prompt templates
- FastAPI route design + CORS + Pydantic models
- Docker Compose orchestration
- Deploying to Railway with environment variables

---

## 🎯 Project 2 Goal

Build a **LangGraph-powered Research Agent** that, given a topic from the user, autonomously:
1. Searches the web multiple times using different queries
2. Evaluates whether it has gathered enough information
3. Decides on its own when to stop searching
4. Synthesizes all findings into a structured research report
5. Optionally sends the report via email

**The key word is autonomously.** This is not a chatbot. It is a system that thinks, acts, observes results, and decides what to do next — without human intervention at each step.

**Why this project is more impressive than Project 1:**
- Demonstrates understanding of agentic AI, not just chained AI
- LangGraph is a production framework used by real AI teams
- Multi-step autonomous decision-making is the frontier of applied AI
- Very few internship candidates at student level have built this

---

## 🆚 The Fundamental Difference From Project 1

This distinction must be understood cold. It will come up in every interview.

```
PROJECT 1 — RAG CHATBOT (Fixed Pipeline)
─────────────────────────────────────────
User input → embed → retrieve → prompt → LLM → answer
The path is always identical. The code decides the flow.
The LLM only generates text at the end.

PROJECT 2 — RESEARCH AGENT (Dynamic Loop)
──────────────────────────────────────────
User input → agent thinks → takes an action → observes result
          → agent thinks again → maybe different action
          → agent thinks again → decides it's done → final answer
The path changes every run. The LLM decides the flow.
The LLM is the reasoning engine driving every decision.
```

**Interview phrasing:** "In Project 1, the LLM is a text generator at the end of a fixed pipeline. In Project 2, the LLM is the decision-making brain of a dynamic system — it chooses which tools to use, in what order, and when to stop."

---

## 🧠 Core Concept: The ReAct Pattern

ReAct = **Re**asoning + **Act**ing. Every agent cycle follows this loop:

```
┌─────────────────────────────────────────────────────┐
│                                                     │
│   THOUGHT  ──►  ACTION  ──►  OBSERVATION            │
│      ▲                            │                 │
│      └────────────────────────────┘                 │
│              (repeat until done)                    │
└─────────────────────────────────────────────────────┘
```

**Concrete example run for topic "Agentic AI trends 2025":**

```
Iteration 1:
  THOUGHT:    "I need to find recent info on agentic AI trends"
  ACTION:     web_search("agentic AI trends 2025")
  OBSERVATION:"[5 search results returned]"

Iteration 2:
  THOUGHT:    "I have surface info. I need specifics on frameworks"
  ACTION:     web_search("LangGraph vs AutoGen comparison 2025")
  OBSERVATION:"[5 more search results returned]"

Iteration 3:
  THOUGHT:    "I have enough depth. Time to synthesize."
  ACTION:     write_summary(all_results)
  OBSERVATION:"[summary written to state]"

Iteration 4:
  THOUGHT:    "Task complete. Report is ready."
  ACTION:     finish()
  → Agent exits loop, returns final report to user
```

The LLM produces every THOUGHT and ACTION. LangGraph manages the loop, state, and routing.

---

## 🗂️ Why LangGraph Specifically

LangGraph models the agent as a **directed graph** — nodes are processing steps, edges are transitions between them.

```
         ┌──────────┐
         │  START   │
         └────┬─────┘
              │  Initialize state
              ▼
         ┌──────────┐
    ┌───►│  AGENT   │  ← LLM call happens here
    │    │  NODE    │    reads full state, decides next action
    │    └────┬─────┘
    │         │
    │    ┌────▼──────────────┐
    │    │   TOOL ROUTER     │  ← conditional edge
    │    │ (should_continue) │    checks what LLM decided
    │    └──┬────────────┬───┘
    │       │            │
    │  tool │        end │
    │       │            │
    │  ┌────▼─────┐  ┌───▼──────┐
    │  │  TOOLS   │  │   END    │
    │  │  NODE    │  └──────────┘
    │  └────┬─────┘
    │       │  tool result appended to state
    └───────┘  loop back to agent
```

**Why this matters over a simple while loop:**
- State is explicit, typed, and inspectable at every step
- Conditional branching is clean and testable
- You can add human-in-the-loop approval at any edge
- Streaming intermediate steps to the frontend is built-in
- This is the architecture real production agents use

---

## 🛠️ Full Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Agent Framework | LangGraph | Production graph-based agent orchestration |
| LLM | OpenAI GPT-4o-mini | Stronger reasoning than 3.5, cost-efficient |
| Web Search | Tavily API | Purpose-built for AI agents, clean structured output |
| Email | Resend API | Free tier, simple REST, professional delivery |
| Backend | FastAPI (Python) | Same pattern as Project 1, already known |
| Frontend | React + Vite | Same as Project 1, reuse component patterns |
| Streaming | FastAPI SSE | Server-Sent Events for live agent status updates |
| Containerization | Docker + Docker Compose | Same as Project 1 |
| Deployment | Railway.app | Same as Project 1 |

**Free API tiers needed:**
- Tavily API → tavily.com → free tier: 1000 searches/month
- Resend API → resend.com → free tier: 3000 emails/month
- OpenAI API → existing key from Project 1

---

## 📁 Project Structure

```
research-agent/
├── backend/
│   ├── main.py              ← FastAPI app + SSE streaming endpoint
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── graph.py         ← LangGraph graph definition (nodes + edges)
│   │   ├── nodes.py         ← agent_node() and tools_node() functions
│   │   ├── tools.py         ← web_search, write_summary, send_email tools
│   │   └── state.py         ← AgentState TypedDict definition
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── App.jsx          ← Topic input + live status feed + report display
│   │   └── components/
│   │       ├── StatusFeed.jsx   ← Shows live agent steps as they happen
│   │       └── ReportView.jsx   ← Renders final markdown report
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## 📦 Python Dependencies (requirements.txt)

```
fastapi
uvicorn
langgraph
langchain
langchain-openai
langchain-community
tavily-python
resend
python-dotenv
sse-starlette
pydantic
```

---

## 🔑 The Agent State — Most Important Concept

State is the shared memory that every node reads from and writes to. It is the single source of truth for the entire agent run.

```python
# state.py
from typing import TypedDict, Annotated
import operator

class AgentState(TypedDict):
    topic: str                          # User's research topic (never changes)
    messages: list                      # Full conversation history (LLM sees this)
    search_results: list[dict]          # All collected search results so far
    iterations: int                     # How many loops have run (safety counter)
    summary: str                        # Final report (empty until write_summary called)
    status: str                         # "running" | "complete" | "failed"
    email_sent: bool                    # Whether email delivery succeeded
```

**Why state design matters:**
Every node receives the FULL state and returns a PARTIAL state update. LangGraph merges updates automatically. The `messages` list is what the LLM reads — it contains the full history of thoughts and tool results from all previous iterations.

---

## 🔄 Complete Workflow — Phase by Phase

---

### PHASE 1 — Initialization

```
HTTP POST /research  { "topic": "agentic AI trends 2025", "email": "user@email.com" }
         ↓
FastAPI receives request
         ↓
Build initial AgentState:
  {
    topic:          "agentic AI trends 2025",
    messages:       [SystemMessage + HumanMessage("Research: agentic AI trends 2025")],
    search_results: [],
    iterations:     0,
    summary:        "",
    status:         "running",
    email_sent:     false
  }
         ↓
LangGraph graph.invoke(initial_state)
         ↓
START node → AGENT node (first iteration begins)
```

**The system prompt loaded at initialization:**
```
You are an expert research agent. Your job is to thoroughly research a topic
and produce a comprehensive, well-structured report.

You have access to these tools:
  - web_search(query: str): searches the web, returns 5 structured results
  - write_summary(content: str): writes the final research report
  - send_email(to: str, subject: str, body: str): sends the report by email

Research strategy:
  1. Start with a broad search on the topic
  2. Identify gaps and search again with more specific queries
  3. After 2-4 searches, synthesize all findings into a report
  4. Do NOT search more than 5 times — prioritize synthesis over exhaustiveness

Always end by calling write_summary. Never stop without producing a report.
```

---

### PHASE 2 — Agent Node (Runs Every Iteration)

```
INPUT:  Current AgentState (full state object)
        ↓
READ:   state["messages"]  — full history of what happened so far
READ:   state["iterations"] — how many loops have run
        ↓
CALL:   LLM (GPT-4o-mini) with all messages as context
        LLM sees: system prompt + all previous thoughts + all tool results
        ↓
LLM RESPONDS with one of:
  Option A → Tool call JSON:
    { "name": "web_search", "args": { "query": "..." } }

  Option B → Tool call JSON:
    { "name": "write_summary", "args": { "content": "..." } }

  Option C → Tool call JSON:
    { "name": "send_email", "args": { "to": "...", "subject": "...", "body": "..." } }

  Option D → No tool call (signals agent wants to stop)
        ↓
OUTPUT: Partial state update → { "messages": [new AIMessage with tool call] }
        "iterations": current + 1
```

**What the LLM actually sees as context on iteration 3:**
```
[SystemMessage]: You are an expert research agent...
[HumanMessage]:  Research this topic: "agentic AI trends 2025"
[AIMessage]:     Tool call: web_search("agentic AI trends 2025")
[ToolMessage]:   Result: [{title: "...", content: "..."}, ...]
[AIMessage]:     Tool call: web_search("LangGraph production deployment 2025")
[ToolMessage]:   Result: [{title: "...", content: "..."}, ...]
                          ↑ LLM has FULL memory of what it already found
```

---

### PHASE 3 — Tool Router (Conditional Edge)

```
INPUT:  Last message in state["messages"]
        ↓
CHECK:  Does last message contain a tool call?
        ↓
YES → route to TOOLS NODE
NO  → route to END

ALSO CHECK: state["iterations"] >= MAX_ITERATIONS (default: 5)
        ↓
TRUE → force route to END regardless (infinite loop guard)
```

This function is the "edge logic" in LangGraph. It is a pure Python function — no LLM involved.

```python
def should_continue(state: AgentState) -> str:
    if state["iterations"] >= MAX_ITERATIONS:
        return "end"
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "end"
```

---

### PHASE 4 — Tools Node

Receives the tool call from the Agent Node and executes it.

#### Tool 1: web_search

```
INPUT:  query string from agent's tool call
        ↓
CALL:   Tavily API
        tavily_client.search(query, max_results=5)
        ↓
Tavily returns structured results (NOT raw HTML):
  [
    {
      "title":   "The Rise of Agentic AI Systems",
      "url":     "https://...",
      "content": "Agentic AI systems that can plan and execute...",
      "score":   0.94   ← relevance score
    },
    ... 4 more
  ]
        ↓
APPEND results to state["search_results"]
        ↓
ADD ToolMessage to state["messages"]:
  "Found 5 results: [title1], [title2], [title3]..."
        ↓
OUTPUT: Partial state update
        → { "search_results": [appended], "messages": [+ToolMessage] }
```

**Why Tavily over Google scraping:**
Tavily is purpose-built for AI agents. Returns clean text, not HTML. Structured JSON. Relevance-scored. Respects rate limits. Legal to use. Google scraping gets you blocked and returns unparseable HTML.

---

#### Tool 2: write_summary

```
INPUT:  all state["search_results"] + state["topic"]
        ↓
CALL:   GPT-4o-mini with this prompt:
  "Based on these research results about [topic]:
   [all results formatted]

   Write a comprehensive research report with:
   - Executive Summary (2-3 sentences)
   - Key Findings (5-7 bullet points)
   - Main Trends Identified (with evidence)
   - Notable Sources (with URLs)
   - Knowledge Gaps (what could not be found)
   - Conclusion"
        ↓
STORE result in state["summary"]
ADD ToolMessage to state["messages"]: "Summary written successfully"
        ↓
OUTPUT: { "summary": "## Research Report...", "messages": [+ToolMessage] }
```

---

#### Tool 3: send_email (Optional)

```
INPUT:  to, subject, body from agent's tool call
        (agent assembles these from state["summary"])
        ↓
CALL:   Resend API
  resend.Emails.send({
    "from": "agent@yourdomain.com",
    "to":   [to_address],
    "subject": subject,
    "html": markdown_to_html(body)
  })
        ↓
UPDATE: state["email_sent"] = True
ADD ToolMessage: "Email sent to [address]"
        ↓
OUTPUT: { "email_sent": True, "messages": [+ToolMessage] }
```

**Note:** Resend requires a verified domain for the "from" address.
Free alternative: use `smtplib` with a Gmail app password — no domain needed.

---

### PHASE 5 — Termination Conditions

The agent stops when ANY of these are true:

```
Condition 1: Agent called write_summary AND no more tool calls
             → Natural completion ✅

Condition 2: state["iterations"] >= MAX_ITERATIONS (5)
             → Safety guard, forced stop ⚠️
             → Still returns whatever summary exists

Condition 3: Agent returned no tool call
             → LLM decided it is done ✅
```

**Final state on completion:**
```json
{
  "topic": "agentic AI trends 2025",
  "search_results": [12 results from 3 searches],
  "iterations": 4,
  "summary": "## Research Report: Agentic AI Trends 2025\n\n### Executive Summary...",
  "status": "complete",
  "email_sent": true
}
```

---

## 🌐 API Endpoints

### POST /research
```
Input:
  {
    "topic": "agentic AI trends 2025",
    "email": "user@email.com"   ← optional
  }

Action: Runs full LangGraph agent synchronously
Output:
  {
    "status": "complete",
    "iterations": 4,
    "searches_performed": 3,
    "summary": "## Research Report...",
    "email_sent": true
  }
```

### GET /research/stream  ← The impressive endpoint
```
Input:  ?topic=agentic+AI+trends&email=user@email.com
Type:   Server-Sent Events (SSE) — streaming response

Streams one event per agent step:
  data: {"type": "thought", "content": "Searching for broad overview..."}
  data: {"type": "action",  "content": "web_search: agentic AI trends 2025"}
  data: {"type": "result",  "content": "Found 5 results"}
  data: {"type": "action",  "content": "web_search: LangGraph vs AutoGen"}
  data: {"type": "result",  "content": "Found 5 results"}
  data: {"type": "action",  "content": "write_summary"}
  data: {"type": "complete","content": "## Research Report..."}

Frontend listens with EventSource API and renders steps live.
This is the UI moment that impresses in demos.
```

### GET /health
```
Output: { "status": "ok", "version": "2.0" }
```

---

## 🎨 Frontend Requirements

### Core UI Flow

```
State 1 — INPUT
  Topic text input (large, prominent)
  Email input (optional, labeled clearly)
  "Start Research" button
  Estimated time: "~30-60 seconds"

State 2 — RUNNING (the money shot)
  Live status feed, updates in real time:
    ✅ Research started: "agentic AI trends 2025"
    🔍 Searching: "agentic AI trends 2025"
    📄 Found 5 results
    🔍 Searching: "LangGraph production 2025"
    📄 Found 5 results
    📝 Writing research report...
    📧 Sending email to user@email.com
    ✅ Complete! (4 iterations, 3 searches)

State 3 — COMPLETE
  Full report rendered as formatted markdown
  "Download Report" button (saves as .md file)
  "Research Another Topic" button (resets to State 1)
```

**Frontend SSE implementation pattern:**
```javascript
const eventSource = new EventSource(`/research/stream?topic=${topic}`)
eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data)
  setSteps(prev => [...prev, data])
  if (data.type === "complete") {
    setReport(data.content)
    eventSource.close()
  }
}
```

---

## ⚠️ The 3 Hard Problems (Know These for Interviews)

### Problem 1 — Infinite Loop Prevention

**The risk:** Agent keeps searching forever, burning API tokens.

**The solution (layered):**
- Hard limit: `MAX_ITERATIONS = 5` enforced in `should_continue()`
- Soft guidance: System prompt says "Do not search more than 5 times"
- Timeout: FastAPI request timeout at 120 seconds
- Cost guard: Set OpenAI API monthly spend limit in dashboard

---

### Problem 2 — Context Window Overflow

**The risk:** After 5 searches × 5 results × 500 chars = 12,500 chars of context.
With system prompt + agent thoughts, you can hit GPT-4's token limit.

**The solution:**
- Truncate each search result to 500 chars max before adding to messages
- Keep only titles + first 200 chars in the messages list
- Store full content in `state["search_results"]` separately (not in messages)
- Only pass full content to `write_summary` tool at the very end

---

### Problem 3 — Tool Failure Handling

**The risk:** Tavily returns empty results. Email fails. LLM returns malformed tool call.

**The solution — each tool needs a try/except:**
```
web_search failure  → log error, return "No results found for this query"
                      agent sees this and tries a different query
write_summary fail  → retry once with shorter content
send_email fail     → mark email_sent: false, still return summary
                      user gets report in UI even if email fails
malformed tool call → catch JSON parse error, return error as ToolMessage
                      agent recovers on next iteration
```

---

## ⚠️ Known Failure Points Table

| Step | Failure | Cause | Solution |
|---|---|---|---|
| Search | Empty results | Tavily quota hit | Add fallback: DuckDuckGo HTML scrape |
| Search | Rate limit | Too fast between calls | Add asyncio.sleep(0.5) between searches |
| LLM | Does not call write_summary | Weak system prompt | Strengthen "Always end with write_summary" |
| LLM | Calls same query twice | No memory of past queries | Include query history in system message |
| State | Lost between requests | In-memory only | Store in Redis for production |
| SSE | Connection drops | Client timeout | Add heartbeat ping every 10 seconds |
| Email | "From" domain rejected | Resend requires verified domain | Use Gmail smtplib as fallback |
| Docker | SSE not streaming | Buffered response | Set X-Accel-Buffering: no header |

---

## 🔑 Key Parameters to Know

```
MAX_ITERATIONS  (5)        → Hard cap on agent loop iterations
                             Prevents infinite loops and runaway API costs

max_results     (5)        → How many Tavily results per search
                             More = richer context, more tokens used

temperature     (0)        → LLM temperature for agent reasoning
                             0 = deterministic, consistent tool call format
                             Higher = creative but may produce malformed calls

model           GPT-4o-mini → Balance of reasoning quality vs cost
                              GPT-3.5 not recommended: weaker tool call reliability
```

---

## 🎓 Interview Answers to Prepare

**Q: What is the difference between a LangChain chain and a LangGraph agent?**
A chain is a fixed sequence — step A always leads to step B. A LangGraph agent is a dynamic graph — the LLM decides at runtime which node to visit next. Chains are predictable pipelines. Agents are autonomous decision-makers.

**Q: What is the ReAct pattern?**
ReAct stands for Reasoning and Acting. At each step the agent produces a Thought (reasoning about the current situation), takes an Action (calls a tool), then observes the result before reasoning again. This loop continues until the task is complete.

**Q: What is agent state and why does it matter?**
State is the shared memory object that persists across all iterations of the agent loop. Every node reads from state and writes partial updates back. Without explicit state management, each node would be isolated and the agent could not reason about what it already did.

**Q: How do you prevent an agent from running forever?**
Two layers: a hard iteration limit enforced in the conditional edge function that short-circuits to END regardless of what the LLM decided, and a soft limit in the system prompt instructing the agent to synthesize after 3-4 searches. You also set API request timeouts at the infrastructure level.

**Q: Why use Tavily instead of a Google search API?**
Tavily is purpose-built for AI agents. It returns clean, pre-extracted text with relevance scores — no HTML parsing needed. Google's official API is expensive, has strict rate limits, and returns raw results that require significant post-processing.

**Q: How would you scale this to production?**
Replace in-memory state with Redis for persistence across requests. Add a job queue (Celery) so research runs asynchronously and users get a job ID to poll. Add authentication. Store reports in S3. Add monitoring with LangSmith to trace every agent decision. Rate-limit per user to control costs.

**Q: What is the risk of giving an agent too many tools?**
Decision paralysis. The more tools available, the harder it is for the LLM to choose the right one reliably. Production agents keep tool counts minimal (3-7), with very clear, distinct tool descriptions so the LLM can differentiate them without ambiguity.

---

## 🆚 Project 1 vs Project 2 — Full Comparison

| Dimension | Project 1 (RAG) | Project 2 (Agent) |
|---|---|---|
| **Architecture** | Fixed pipeline | Dynamic state machine |
| **LLM role** | Text generator | Decision-making brain |
| **Flow control** | Code decides | LLM decides |
| **Memory** | None (stateless per query) | Persistent state across iterations |
| **Tools** | None | web_search, write_summary, send_email |
| **Failure modes** | Retrieval quality | Loop control, tool errors, token overflow |
| **Interesting UI** | Chat messages | Live streaming agent steps |
| **Framework** | LangChain | LangGraph |
| **Interview concept** | RAG, embeddings, vector search | Agents, ReAct, state machines |
| **Difficulty** | Medium | Hard |

**Together they demonstrate:** The full modern AI engineering stack, from knowledge retrieval to autonomous action.

---

## 📋 Definition of Done

Project is complete when ALL of these are checked:

- [ ] Agent runs end-to-end: topic input → multiple searches → summary output
- [ ] Agent stops naturally after write_summary (not forced by iteration limit)
- [ ] MAX_ITERATIONS guard tested: agent never runs more than 5 loops
- [ ] Tool failures handled gracefully (empty Tavily results does not crash agent)
- [ ] SSE streaming works: frontend shows live status updates
- [ ] Final report renders as formatted markdown in the UI
- [ ] Email delivery works (or gracefully fails with message in UI)
- [ ] CORS configured correctly
- [ ] Dockerfile for backend builds and runs
- [ ] Dockerfile for frontend builds and runs
- [ ] docker-compose up --build works from root
- [ ] App deployed and accessible via public URL
- [ ] README has: live URL + demo GIF + local setup instructions
- [ ] GitHub repo clean (no .env, no API keys committed)

---

## 🚀 Recommended Build Order

Follow this exact sequence to avoid debugging hell:

```
Step 1 — state.py
  Define AgentState TypedDict. No dependencies. Verify it imports cleanly.

Step 2 — tools.py
  Implement web_search with Tavily. Test in isolation with a hardcoded query.
  Add write_summary. Add send_email.
  Each tool tested independently before moving on.

Step 3 — nodes.py
  Implement agent_node() using tools from Step 2.
  Test: does it return a valid tool call JSON?
  Implement tools_node() using ToolExecutor.
  Test: does it execute the tool and return a ToolMessage?

Step 4 — graph.py
  Wire together: START → agent → router → tools → agent → ... → END
  Test with a real topic. Print state at each step.
  Verify: does it stop? Does it produce a summary?

Step 5 — main.py
  Wrap graph in FastAPI endpoints.
  Test /research with curl or Postman.
  Add SSE streaming to /research/stream.

Step 6 — Frontend
  Build input form. Wire to /research endpoint first (no streaming).
  Confirm full flow works end-to-end.
  Add SSE streaming with EventSource.
  Add markdown report rendering.

Step 7 — Docker
  Dockerfile backend. Dockerfile frontend. docker-compose.yml.
  docker-compose up --build. Full test from scratch.

Step 8 — Deploy
  Railway deploy. Set all environment variables.
  Full test on live URL. Update README with live link.
```

---

## 📌 Session Startup Checklist

Before each Claude Desktop session on this project, confirm:

1. Which file are you currently working on? (state.py / tools.py / nodes.py / graph.py / main.py / frontend)
2. What did you last complete successfully?
3. What is the exact next step or the error you are facing?
4. Paste full error tracebacks — never paraphrase errors

---

## 🗣️ How to Prompt Claude on This Project

**Starting a new file:**
> "I am building the LangGraph research agent from my context file. I am now implementing [file name]. Write the complete file following the architecture described in the context."

**Debugging:**
> "The agent is [looping infinitely / not calling write_summary / crashing on tool execution]. Full traceback: [paste here]. Relevant code: [paste here]."

**Architecture questions:**
> "Should [specific logic] live in the agent node or the tools node? Explain the tradeoff based on the architecture in my context file."

**Streaming help:**
> "Write the FastAPI SSE endpoint and the React EventSource listener that streams live agent step updates to the frontend."

**After completing:**
> "Review my completed agent code for: correctness of state updates, missing error handling, and any LangGraph anti-patterns."

---

*Last updated: Project start | Status: Not yet started*
*Prerequisite: Project 1 (RAG Chatbot) — COMPLETE ✅*
