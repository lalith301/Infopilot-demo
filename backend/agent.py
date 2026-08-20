"""
InfoPilot - Infotainment Agent (demo build — no live web dependency)

Flow:
  1. RAG retrieves top-6 chunks from the Nova Solara manual DB
  2. If the top similarity score is high enough, answer straight from the manual
     (fast path — pure RAG).
  3. If not, this is the agentic step: the agent recognizes the manual doesn't
     cover this and autonomously switches strategy — it answers from its own
     general knowledge instead of the manual, clearly flagging that switch to
     the user. No external web calls, no file downloads — fully deterministic
     and safe for a live demo.

Exposes:
    get_agent_answer(query: str) -> dict
    get_agent_answer_stream(query: str) -> generator
"""

import os
from dotenv import load_dotenv
from source_links import get_source_url

load_dotenv()

GROQ_MODEL        = "openai/gpt-oss-120b"
SIMILARITY_CUTOFF = 0.65


def _groq():
    from groq import Groq
    return Groq(api_key=os.getenv("GROQ_API_KEY"))


# ─── Step 1: Retrieve chunks from DB ─────────────────────────────────────────

def retrieve_chunks(query: str) -> list[dict]:
    from rag import retrieve_context
    return retrieve_context(query, top_k=6)


# ─── Step 2 (agent path): answer from general knowledge ─────────────────────

GENERAL_KNOWLEDGE_SYSTEM_PROMPT = (
    "You are InfoPilot, an in-car infotainment assistant. The Nova Solara's own "
    "manual doesn't cover this question, so you're answering from your general "
    "knowledge of cars, phones, and consumer tech instead. "
    "Start your answer with one short sentence noting this isn't from the car's "
    "manual, then give the best concise, step-by-step, driver-friendly guidance "
    "you can. Keep it practical."
)


def answer_from_general_knowledge(query: str) -> str:
    response = _groq().chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": GENERAL_KNOWLEDGE_SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ],
        temperature=0.3,
        max_tokens=600,
    )
    return response.choices[0].message.content


def answer_from_general_knowledge_stream(query: str):
    stream = _groq().chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": GENERAL_KNOWLEDGE_SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ],
        temperature=0.3,
        max_tokens=600,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


# ─── Main public interface ────────────────────────────────────────────────────

def get_agent_answer(query: str) -> dict:
    """
    Full pipeline: check manual (RAG) → if insufficient, agent switches to
    general knowledge and says so.
    """
    chunks = retrieve_chunks(query)
    max_similarity = max((c.get("similarity", 0) for c in chunks), default=0)
    print(f"[agent] Max similarity: {max_similarity:.3f}")

    relevant = max_similarity >= SIMILARITY_CUTOFF

    if relevant:
        from rag import build_context_block, call_groq
        print("[agent] Using manual (RAG) answer")
        answer = call_groq(query, build_context_block(chunks))
        return {
            "answer": answer,
            "sources": [
                {"source": c["source"], "page": c["page"], "similarity": c["similarity"], "url": get_source_url(c["source"])}
                for c in chunks
            ],
            "query": query,
            "used_agent": False,
            "topic_fetched": None,
        }

    print("[agent] Manual insufficient → agent switching to general knowledge")
    answer = answer_from_general_knowledge(query)
    return {
        "answer": answer,
        "sources": [],
        "query": query,
        "used_agent": True,
        "topic_fetched": "general knowledge (not in manual)",
    }


def get_agent_answer_stream(query: str):
    """
    Streaming version. Yields dicts:
      {"type": "status",  "message": "..."}
      {"type": "token",   "content": "..."}
      {"type": "done",    "sources": [...], "used_agent": bool, "topic_fetched": str|None}
    """
    yield {"type": "status", "message": "Checking Solara manual…"}

    chunks = retrieve_chunks(query)
    max_similarity = max((c.get("similarity", 0) for c in chunks), default=0)
    print(f"[agent-stream] Max similarity: {max_similarity:.3f}")

    relevant = max_similarity >= SIMILARITY_CUTOFF

    if relevant:
        from rag import build_context_block, call_groq_stream
        for token in call_groq_stream(query, build_context_block(chunks)):
            yield {"type": "token", "content": token}
        yield {
            "type": "done",
            "sources": [
                {"source": c["source"], "page": c["page"], "similarity": c["similarity"], "url": get_source_url(c["source"])}
                for c in chunks
            ],
            "used_agent": False,
            "topic_fetched": None,
        }
        return

    yield {"type": "status", "message": "Not in the manual — switching to general knowledge…"}
    for token in answer_from_general_knowledge_stream(query):
        yield {"type": "token", "content": token}

    yield {
        "type": "done",
        "sources": [],
        "used_agent": True,
        "topic_fetched": "general knowledge (not in manual)",
    }


# ─── CLI test ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    q = " ".join(__import__("sys").argv[1:]) or "Why won't my Android Auto connect?"
    print(f"\n[test] Query: {q}\n")
    r = get_agent_answer(q)
    print(f"\n[answer]\n{r['answer'][:600]}")
    print(f"\n[used_agent] {r['used_agent']}")
    print(f"[topic_fetched] {r['topic_fetched']}")