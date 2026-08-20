# Presentation Guide — RAG vs. AI Agent vs. Agentic AI

A working system beats three slides. This project is built so you can point at
running code for each concept instead of just defining it.

**Framing line to open with:** "I work on car infotainment, so instead of
explaining these three concepts abstractly, I built a real assistant for a
car's infotainment system — one codebase, three tiers, so you can see exactly
where one concept ends and the next begins."

---

## 1. RAG — `backend/rag.py`

**What it is:** retrieve relevant text, then generate an answer grounded in
only that text. No decisions, no tools, no autonomy — a fixed pipeline.

**Say this:** "RAG is retrieval, then generation. It doesn't decide anything —
it just looks up the closest matching chunks and answers from them."

**Show this:**
- `retrieve_context()` — embeds the query, does a cosine-similarity search
  against the manual's vector store (ChromaDB), returns the top 6 chunks.
- `build_context_block()` — stitches those chunks into a context string.
- `call_groq()` — sends context + question to the LLM with a strict system
  prompt: *answer only from this context, cite the section*.

**Live demo:**
```
"How do I pair my phone over Bluetooth?"
```
This is answered entirely from `bluetooth_media_pairing.pdf` — instant, cheap,
and it never leaves the manual.

---

## 2. AI Agent — `backend/agent.py`

**What it is:** the same RAG pipeline, wrapped in a decision loop. The
difference from #1: it can judge whether its own answer is good enough, and
if not, autonomously choose a next action — search the web, fetch a page,
extract it, answer from it — without you telling it what to do at each step.

**Say this:** "An agent isn't just a bigger model — it's a loop with a
decision point. It checks its own confidence, and if the manual can't answer,
it decides where to look next, goes and gets that information itself, and
remembers it for next time."

**Show this, in order:**
1. `retrieve_chunks()` + `is_context_relevant()` — the agent judges whether
   the manual actually covers this question (an LLM call whose only job is
   YES/NO).
2. `identify_relevant_law()` — if NO, the agent decides *what to search for*
   — this is the agentic step, it's reasoning about its own next action.
3. `duckduckgo_search_pdf()` — it autonomously searches the live web.
4. `download_and_extract()` — fetches and reads the page/PDF it found.
5. `answer_from_text()` — answers from what it just learned.
6. `ingest_pdf_background()` — **permanently saves what it learned** into
   the vector store, so the exact same question hits the fast RAG path
   (#1) next time. This is the part that makes it feel alive — it gets
   smarter as it's used.

**Live demo:**
```
"Why won't Android Auto connect to my car?"
```
This isn't in the Solara manual, so watch it: judge (no) → decide topic
("Android Auto not connecting") → search the web → fetch a real support
page → answer → save. Ask the *same question again* right after — it now
comes back instantly from the manual, because it just taught itself.

---

## 3. Agentic AI — `backend/orchestrator.py`

**What it is:** multiple specialized agents, each with a narrow job, chained
together by a coordinator to satisfy one compound goal — where later agents
consume earlier agents' outputs. This is the key distinction from #2: one
agent making one decision vs. several agents collaborating on a plan.

**Say this:** "A single agent decides one thing and acts. Agentic AI is a
*system* of agents — each one specialized, each one autonomous, coordinating
with each other. The output of one agent becomes the input to the next."

**Show this:**
- `plan_steps()` — the coordinator reads the goal and decides *which*
  sub-agents are even needed (not every goal needs all three).
- `trip_agent()` — plans a route, distance, ETA, whether charging is needed.
- `climate_agent()` — **takes the Trip agent's ETA as its own input** to
  decide when to start pre-conditioning the cabin — this hand-off is the
  part to point at explicitly, it's the clearest "agentic" moment in the
  whole demo.
- `manual_agent()` — reuses the RAG engine from #1 as one more tool the
  coordinator can call.

**Live demo:**
```
"Plan a 2 hour road trip and get the cabin ready for arrival"
```
Run this via the Agentic Demo tab in the app, or:
```
curl -X POST http://localhost:8000/api/agentic-demo \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"goal": "Plan a 2 hour road trip and get the cabin ready for arrival"}'
```
Point at the trace: coordinator picks `["trip", "climate"]` → Trip agent
invents a route and ETA → Climate agent uses that ETA to decide
pre-conditioning timing → final combined answer merges both.

---

## Suggested demo order (5–7 minutes)

1. **RAG** — ask a manual question, get an instant grounded answer. (~1 min)
2. **Agent** — ask something *not* in the manual, watch it search live and
   learn. Ask the same question again to prove it now knows it. (~2–3 min)
3. **Agentic AI** — run the multi-agent trip+climate goal, walk through the
   trace step by step, pause on the Climate agent using the Trip agent's ETA.
   (~2–3 min)

## If something breaks live

- No GROQ_API_KEY → `/api/chat` will 500. Have a terminal recording as backup.
- DuckDuckGo search occasionally rate-limits — if the Agent demo doesn't find
  a live source, it still answers gracefully from the manual and says so;
  narrate that as "graceful fallback" rather than a bug.
- If Wi-Fi is unreliable for the venue, run everything on `localhost` — no
  external dependency except Groq's API and (for step 2 only) DuckDuckGo.
