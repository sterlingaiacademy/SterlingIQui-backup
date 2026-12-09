"""
Agent Orchestrator:
1. Captures Programme Context (Programme, Subject, Unit, Topic, Indian Context).
2. Selects the appropriate specialized agent (or honors explicit user selection).
3. Attaches Knowledge Base (RAG) chunks and External Tools (Web Search, Academic Search, Python Math, Simulation Engine).
4. Calls the LLM and returns a structured trace + Faculty Review output.
"""

import re
from typing import Any, Dict, List, Optional

from platform_core.agents import AGENTS
from platform_core.llm_client import call_llm
from platform_core.rag_store import retrieve_relevant_chunks
from platform_core.tools import (
    academic_search,
    get_simulation_blueprint,
    run_python_math,
    web_search,
)


def select_agent(user_query: str, requested_agent: str = "auto") -> str:
    """Route a faculty request to one of the 6 specialized agents."""
    if requested_agent and requested_agent != "auto" and requested_agent in AGENTS:
        return requested_agent

    q = user_query.lower()
    if any(k in q for k in ("case study", "case studies", "failed", "company example", "brand reposition")):
        return "case_study_finder"
    if any(k in q for k in ("pedagogy", "teach this", "role-play", "role play", "simulation", "game", "activity")):
        return "pedagogy_designer"
    if any(k in q for k in ("assignment", "anti-copy", "rubric", "viva", "field research", "project")):
        return "assignment_designer"
    if any(k in q for k in ("lesson plan", "course plan", "syllabus", "session plan", "schedule")):
        return "course_planner"
    if any(k in q for k in ("literature", "research gap", "paper", "doi", "journal", "systematic review")):
        return "research_assistant"
    if any(k in q for k in (
        "matrix", "matrices", "linear programming", "simplex", "probability", "regression",
        "correlation", "time series", "transportation", "assignment problem", "npv", "irr",
        "derivative", "calculate", "solve", "equation", "queuing", "quantitative", "qt"
    )):
        return "qt_teaching_agent"

    return "pedagogy_designer"


def orchestrate(
    messages: List[Dict[str, str]],
    context: Optional[Dict[str, Any]] = None,
    requested_agent: str = "auto",
    math_expression: str = "",
) -> Dict[str, Any]:
    """Execute the full Orchestrator pipeline shown in the architecture diagram."""
    ctx = context or {}
    programme = (ctx.get("programme") or "MBA").strip()
    subject = (ctx.get("subject") or "").strip()
    unit = (ctx.get("unit") or "").strip()
    topic = (ctx.get("topic") or "").strip()
    indian_context = bool(ctx.get("indian_context", True))

    latest_user = ""
    for m in reversed(messages):
        if m.get("role") != "assistant" and m.get("content"):
            latest_user = str(m["content"]).strip()
            break

    agent_id = select_agent(f"{subject} {unit} {topic} {latest_user}", requested_agent)
    agent = AGENTS[agent_id]

    tools_used: List[str] = []
    tool_context_parts: List[str] = []

    # 1. Knowledge Base (RAG) lookup
    rag_query = f"{subject} {unit} {topic} {latest_user}".strip()
    rag_chunks = retrieve_relevant_chunks(rag_query, top_k=4)
    if rag_chunks:
        tools_used.append(f"Knowledge Base (RAG: {len(rag_chunks)} chunks)")
        formatted_chunks = "\n\n".join(
            f"[{c['chunk_id']}]\n{c['text']}" for c in rag_chunks
        )
        tool_context_parts.append(f"=== UPLOADED KNOWLEDGE BASE (RAG) ===\n{formatted_chunks}")

    # 2. External Tools per agent
    search_query = " ".join(p for p in [topic, subject, latest_user[:100]] if p).strip()

    if agent_id == "case_study_finder" and search_query:
        web_hits = web_search(search_query + (" India" if indian_context else ""), limit=5)
        if web_hits:
            tools_used.append(f"Web Search ({len(web_hits)} sources)")
            lines = [f"- {h['title']}: {h['snippet']} (URL: {h['url']})" for h in web_hits]
            tool_context_parts.append("=== VERIFIABLE WEB SEARCH RESULTS ===\n" + "\n".join(lines))

    elif agent_id == "research_assistant" and search_query:
        acad_hits = academic_search(search_query, limit=5)
        if acad_hits:
            tools_used.append(f"Academic Search / OpenAlex ({len(acad_hits)} papers)")
            lines = [
                f"- {h['authors']} ({h['year']}). {h['title']}. URL/DOI: {h['url']}"
                for h in acad_hits
            ]
            tool_context_parts.append("=== VERIFIABLE ACADEMIC SEARCH (OPENALEX) ===\n" + "\n".join(lines))

    elif agent_id == "pedagogy_designer":
        bp = get_simulation_blueprint(topic or subject or latest_user[:60])
        tools_used.append("Simulation Engine")
        tool_context_parts.append(
            f"=== SIMULATION ENGINE BLUEPRINT ===\n"
            f"Recommended parameters: {', '.join(bp['recommended_parameters'])}"
        )

    elif agent_id == "qt_teaching_agent":
        expr = math_expression.strip()
        if not expr:
            # Auto-detect simple arithmetic/algebraic expression if user wrote one like "2*100 + 3*150"
            m = re.search(r"([0-9]+(?:\.[0-9]+)?\s*[\+\-\*/\^]\s*[0-9\.\s\+\-\*/\(\)]+)", latest_user)
            if m:
                expr = m.group(1).strip()
        if expr:
            math_res = run_python_math(expr)
            if math_res.get("ok"):
                tools_used.append("Python / SymPy Math Engine")
                tool_context_parts.append(
                    f"=== PYTHON / SYMPY VERIFIED CALCULATION ===\n"
                    f"Expression: {math_res['input']}\n"
                    f"Exact: {math_res['exact']}\n"
                    f"Numeric: {math_res['numeric']}"
                )

    # 3. Build unified System Prompt with Programme Context
    context_block = (
        f"Programme Context:\n"
        f"- Programme: {programme}\n"
        f"- Subject: {subject or 'Not specified'}\n"
        f"- Unit: {unit or 'Not specified'}\n"
        f"- Topic: {topic or 'Not specified'}\n"
        f"- Regional Focus: {'Prioritize Indian companies, ₹ (lakhs/crores), and Indian market examples.' if indian_context else 'Global / international business examples.'}"
    )

    full_system = f"{agent['system_prompt']}\n\n{context_block}"
    if tool_context_parts:
        full_system += "\n\n" + "\n\n".join(tool_context_parts)

    llm_res = call_llm(system_prompt=full_system, messages=messages)

    return {
        "reply": llm_res["reply"],
        "provider": llm_res["provider"],
        "agent": {
            "id": agent["id"],
            "name": agent["name"],
            "module": agent["module"],
        },
        "tools_used": tools_used or ["LLM Reasoning"],
        "rag_docs_count": len(rag_chunks),
    }
