"""
InfoPilot - Agentic AI Orchestrator

This is the third tier of the demo, distinct from rag.py (single retrieval)
and agent.py (one agent making one autonomous decision loop).

Here, a coordinator breaks a compound goal into sub-goals and dispatches each
to a specialized sub-agent. Each sub-agent has its own tools/reasoning and
its own output; the coordinator combines their outputs into a final plan,
and later agents can use earlier agents' outputs as their own input
(e.g. the Climate Agent uses the Trip Agent's ETA to decide pre-conditioning
timing). That hand-off between autonomous, specialized steps is what makes
this "Agentic AI" rather than one agent doing one thing.

Exposes:
    run_agentic_demo(goal: str) -> dict
"""

import os
import json
from dotenv import load_dotenv

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def _groq():
    from groq import Groq
    return Groq(api_key=os.getenv("GROQ_API_KEY"))


def _ask_json(system_prompt: str, user_prompt: str, max_tokens: int = 500) -> dict:
    """Ask Groq for a JSON object and parse it, with a plain-text fallback."""
    response = _groq().chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt + "\nRespond with ONLY valid JSON, no markdown fences, no commentary before or after."},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
        max_tokens=max_tokens,
    )
    raw = (response.choices[0].message.content or "").strip()
    raw = raw.strip("`")
    if raw.lower().startswith("json"):
        raw = raw[4:].strip()

    # Reasoning models sometimes wrap JSON in extra commentary — extract the
    # outermost {...} block as a safety net before giving up.
    try:
        return json.loads(raw)
    except Exception:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(raw[start:end + 1])
            except Exception:
                pass
        return {"raw": raw}


# ─── Coordinator: break the goal into sub-goals ──────────────────────────────

def plan_steps(goal: str) -> list[str]:
    """Coordinator agent: decides which sub-agents are needed and in what order."""
    result = _ask_json(
        "You are the coordinator for a car infotainment assistant made of specialist "
        "sub-agents: 'trip' (routing, ETA, charging stops), 'climate' (cabin temperature, "
        "seat heating, pre-conditioning), 'manual' (looks up how a feature works). "
        "Given a user's compound goal, decide which sub-agents are needed and in what "
        "order, as a JSON object: {\"steps\": [\"trip\", \"climate\"]}. "
        "Only include sub-agents that are actually relevant to the goal.",
        f"GOAL: {goal}",
        max_tokens=400,
    )
    steps = result.get("steps") if isinstance(result, dict) else None
    if not steps or not isinstance(steps, list):
        steps = ["trip", "climate"]
    return [s for s in steps if s in ("trip", "climate", "manual")]


# ─── Sub-agent: Trip ──────────────────────────────────────────────────────────

def trip_agent(goal: str) -> dict:
    """Simulated routing/trip-planning sub-agent."""
    result = _ask_json(
        "You are the Trip sub-agent for a car infotainment system. Given the user's goal, "
        "invent a plausible short road-trip plan: distance_km (number), duration_minutes "
        "(number), needs_charging_stop (boolean), destination (short string). Keep it "
        "realistic for an EV with ~400km range. Respond as JSON with exactly those 4 keys.",
        f"GOAL: {goal}",
        max_tokens=800,
    )
    if not isinstance(result, dict) or "distance_km" not in result:
        print(f"[orchestrator] Trip agent returned unusable output ({result}) — using fallback defaults")
        result = {
            "distance_km": 150,
            "duration_minutes": 120,
            "needs_charging_stop": False,
            "destination": "a nearby scenic route",
        }
    return result


# ─── Sub-agent: Climate ───────────────────────────────────────────────────────

def climate_agent(goal: str, trip_info: dict) -> dict:
    """Climate sub-agent — uses the Trip agent's output as its own input."""
    result = _ask_json(
        "You are the Climate sub-agent for a car infotainment system. Given the user's "
        "goal and the trip details already planned by the Trip sub-agent, decide climate "
        "actions: target_temp_c (number), seat_heating (boolean), preconditioning_minutes_"
        "before_arrival (number), reasoning (one short sentence). Respond as JSON with "
        "exactly those 4 keys.",
        f"GOAL: {goal}\n\nTRIP DETAILS FROM TRIP AGENT: {json.dumps(trip_info)}",
        max_tokens=800,
    )
    # Safety net: reasoning models can occasionally return empty content if they
    # spend their whole token budget on internal reasoning. Never let that show
    # up as a blank/broken demo result — fall back to sensible defaults.
    if not isinstance(result, dict) or "target_temp_c" not in result:
        print(f"[orchestrator] Climate agent returned unusable output ({result}) — using fallback defaults")
        result = {
            "target_temp_c": 22,
            "seat_heating": False,
            "preconditioning_minutes_before_arrival": 10,
            "reasoning": "Default comfortable cabin temperature for a short trip.",
        }
    return result


# ─── Sub-agent: Manual lookup (reuses the real RAG pipeline) ────────────────

def manual_agent(goal: str) -> dict:
    """Manual sub-agent — delegates to the real RAG engine from rag.py."""
    from rag import get_rag_answer
    result = get_rag_answer(goal)
    return {
        "answer": result.get("answer", ""),
        "sources": [s["source"] for s in result.get("sources", [])][:3],
    }


# ─── Coordinator: run the full chain ─────────────────────────────────────────

def run_agentic_demo(goal: str) -> dict:
    """
    Full multi-agent run. Returns a step-by-step trace so a UI (or a live
    presentation) can show each sub-agent's reasoning and output in order.
    """
    if not goal or not goal.strip():
        return {"error": "Field 'goal' cannot be empty."}

    trace = []
    steps = plan_steps(goal)
    trace.append({
        "agent": "coordinator",
        "action": "plan_steps",
        "output": {"chosen_sub_agents": steps},
    })

    trip_info = None
    climate_info = None
    manual_info = None

    for step in steps:
        if step == "trip":
            trip_info = trip_agent(goal)
            trace.append({"agent": "trip", "action": "plan_route", "output": trip_info})
        elif step == "climate":
            climate_info = climate_agent(goal, trip_info or {})
            trace.append({"agent": "climate", "action": "set_climate_plan", "output": climate_info})
        elif step == "manual":
            manual_info = manual_agent(goal)
            trace.append({"agent": "manual", "action": "lookup_feature", "output": manual_info})

    summary_parts = []
    if trip_info:
        summary_parts.append(
            f"Route planned to {trip_info.get('destination', 'destination')} "
            f"(~{trip_info.get('distance_km', '?')} km, "
            f"~{trip_info.get('duration_minutes', '?')} min)"
            + (", with a charging stop." if trip_info.get("needs_charging_stop") else ".")
        )
    if climate_info:
        summary_parts.append(
            f"Cabin will pre-condition to {climate_info.get('target_temp_c', '?')}°C, "
            f"starting {climate_info.get('preconditioning_minutes_before_arrival', '?')} min "
            f"before arrival."
        )
    if manual_info:
        summary_parts.append(manual_info.get("answer", "")[:300])

    return {
        "goal": goal,
        "trace": trace,
        "final_summary": " ".join(summary_parts) or "No applicable sub-agents for this goal.",
    }


# ─── CLI test ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    g = " ".join(sys.argv[1:]) or "Plan a 2 hour road trip and get the cabin ready for arrival"
    print(f"\n[test] Goal: {g}\n")
    out = run_agentic_demo(g)
    print(json.dumps(out, indent=2, ensure_ascii=False))
