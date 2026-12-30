from datetime import date
from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, GEMINI_MODEL, MAX_CHAT_HISTORY
from app.database import (
    get_total_spending,
    get_expenses_by_category,
    add_expense,
    delete_expense,
    update_expense,
    get_spending_by_date_range,
    get_spending_breakdown,
    save_message,
    get_chat_history,
)
from app.schemas import ExpenseResponse

client = genai.Client(api_key=GEMINI_API_KEY)

AGENT_TOOLS = [
    get_total_spending,
    get_expenses_by_category,
    add_expense,
    delete_expense,
    update_expense,
    get_spending_by_date_range,
    get_spending_breakdown,
]


def parse_expense_text(text: str) -> ExpenseResponse:
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=f"Extract expense details from this text: {text}",
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExpenseResponse,
        ),
    )
    return ExpenseResponse.model_validate_json(response.text)


def run_agent(question: str, session_id: str) -> str:
    history = get_chat_history(session_id, limit=MAX_CHAT_HISTORY)

    contents = [
        types.Content(
            role=msg["role"],
            parts=[types.Part.from_text(text=msg["content"])],
        )
        for msg in history
    ]
    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)],
        )
    )

    today = date.today().isoformat()
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=(
                f"You are a helpful personal finance assistant. Today's date is {today}. "
                "Always use the provided tools to answer questions about the user's expenses. "
                "When the user mentions relative dates (like today, yesterday, this week, this month), "
                "convert them to YYYY-MM-DD using today's date. "
                "Reply in the same language the user used (Arabic or English)."
            ),
            tools=AGENT_TOOLS,
        ),
    )

    save_message(session_id, "user", question)
    save_message(session_id, "model", response.text)
    return response.text