from typing import Literal, TypedDict
from langgraph.graph import StateGraph, END
from app.services.rag_service import search_documents
from app.tools.rag_tools import search_finance_docs


class AgentState(TypedDict):
    question: str
    route: Literal["expenses", "policy", "general"]
    answer: str


def router_node(state: AgentState) -> dict:
    """Routes the user query to the appropriate specialized node."""
    q = state["question"].lower()
    policy_keywords = ["policy", "limit", "budget", "rule", "سياسة", "حد", "ميزانية", "ضريبة", "اشتراك", "subscription", "receipt"]
    expense_keywords = ["spent", "spend", "expense", "add", "delete", "update", "صرفت", "مصروف", "مصاريف", "أضف", "احذف", "عدل", "كام"]

    if any(k in q for k in policy_keywords):
        return {"route": "policy"}
    if any(k in q for k in expense_keywords):
        return {"route": "expenses"}
    return {"route": "general"}


def policy_node(state: AgentState) -> dict:
    """Handles policy/document questions using the guarded RAG tool."""
    res = search_finance_docs(state["question"])
    if not res.get("found"):
        return {"answer": "عذراً، هذه المعلومات غير مشمولة في وثائق التمويل المتاحة لدي."}
    top = res["results"][0]
    return {"answer": f"[Policy: {top['source']}]\n{top['text']}"}


def expenses_node(state: AgentState) -> dict:
    """Placeholder node for SQLite expense operations (to be wired to expense tools)."""
    return {"answer": f"[Expenses Route] Query queued for expense tools: {state['question']}"}


def general_node(state: AgentState) -> dict:
    """Handles general queries outside expenses and policy."""
    return {"answer": f"[General Route] I can help with your expenses or finance policies. You asked: {state['question']}"}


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