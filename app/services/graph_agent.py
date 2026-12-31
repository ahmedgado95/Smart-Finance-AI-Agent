from datetime import date
from typing import Literal, TypedDict
from google import genai
from google.genai import types
from langgraph.graph import StateGraph, END

from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.database import get_expenses_by_category, get_total_spending, save_message
from app.services.agent_service import _build_system_instruction
from app.tools.rag_tools import search_finance_docs

client = genai.Client(api_key=GEMINI_API_KEY)


class AgentState(TypedDict):
    question: str
    session_id: str
    route: Literal["expenses", "policy", "general"]
    answer: str


def router_node(state: AgentState) -> dict:
    """Routes the user query to the appropriate specialized node."""
    q = state["question"].lower()
    policy_keywords = [
        "policy", "limit", "budget", "rule", "سياسة", "حد", "ميزانية",
        "ضريبة", "اشتراك", "subscription", "receipt",
    ]
    expense_keywords = [
        "spent", "spend", "expense", "add", "delete", "update",
        "صرفت", "مصروف", "مصاريف", "أضف", "احذف", "عدل", "كام",
    ]

    if any(k in q for k in policy_keywords):
        return {"route": "policy"}
    if any(k in q for k in expense_keywords):
        return {"route": "expenses"}
    return {"route": "general"}


def policy_node(state: AgentState) -> dict:
    """Handles policy/document questions using the guarded RAG tool + Gemini synthesis."""
    res = search_finance_docs(state["question"])
    if not res.get("found"):
        return {"answer": "عذراً، هذه المعلومات غير مشمولة في وثائق التمويل المتاحة لدي."}

    context_blocks = "\n\n".join(
        f"[Source: {r.get('source')} | page {r.get('page')}]\n{r.get('text')}"
        for r in res.get("results", [])
    )
    today = date.today().isoformat()
    prompt = (
        f"Question: {state['question']}\n\n"
        f"Retrieved policy context:\n{context_blocks}\n\n"
        "Answer accurately using ONLY the context above and cite the source filename."
    )
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=_build_system_instruction(today),
        ),
    )
    return {"answer": response.text or ""}


def expenses_node(state: AgentState) -> dict:
    """Handles SQLite expense queries using Gemini with expense tools."""
    today = date.today().isoformat()
    expense_tools = [get_total_spending, get_expenses_by_category]
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=state["question"],
        config=types.GenerateContentConfig(
            system_instruction=_build_system_instruction(today),
            tools=expense_tools,
        ),
    )
    return {"answer": response.text or ""}


def general_node(state: AgentState) -> dict:
    """Handles general finance queries."""
    today = date.today().isoformat()
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=state["question"],
        config=types.GenerateContentConfig(
            system_instruction=_build_system_instruction(today),
        ),
    )
    return {"answer": response.text or ""}


def _route_selector(state: AgentState) -> str:
    return state["route"]


def build_finance_graph():
    graph = StateGraph(AgentState)
    graph.add_node("router", router_node)
    graph.add_node("policy", policy_node)
    graph.add_node("expenses", expenses_node)
    graph.add_node("general", general_node)

    graph.set_entry_point("router")
    graph.add_conditional_edges(
        "router",
        _route_selector,
        {
            "policy": "policy",
            "expenses": "expenses",
            "general": "general",
        },
    )
    graph.add_edge("policy", END)
    graph.add_edge("expenses", END)
    graph.add_edge("general", END)
    return graph.compile()


finance_graph = build_finance_graph()


def run_graph_agent(question: str, session_id: str) -> dict:
    """Invokes the LangGraph workflow and persists the conversation turn."""
    state = finance_graph.invoke({
        "question": question,
        "session_id": session_id,
        "route": "general",
        "answer": "",
    })
    save_message(session_id, "user", question)
    save_message(session_id, "model", state["answer"])
    return {
        "route": state["route"],
        "answer": state["answer"],
    }