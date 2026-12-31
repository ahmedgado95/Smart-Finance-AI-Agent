import functools
import time
from datetime import date
from google import genai
from google.genai import types
from app.tools.rag_tools import search_finance_docs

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
from app.logger import get_logger
from app.schemas import ExpenseResponse

logger = get_logger("agent_service")
client = genai.Client(api_key=GEMINI_API_KEY)


def log_tool_call(func):
    """Wrap a tool function to log its name, arguments, result, and execution time."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        logger.info(f"TOOL CALLED -> {func.__name__}(args={args}, kwargs={kwargs})")
        try:
            result = func(*args, **kwargs)
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info(f"TOOL SUCCESS -> {func.__name__} ({elapsed_ms:.1f} ms) | result={result}")
            return result
        except Exception as e:
            logger.error(f"TOOL ERROR -> {func.__name__}: {e}")
            raise

    return wrapper


RAW_TOOLS = [
    get_total_spending,
    get_expenses_by_category,
    add_expense,
    delete_expense,
    update_expense,
    get_spending_by_date_range,
    get_spending_breakdown,
    search_finance_docs,
]

# Wrap each tool while preserving its original signature and docstring via functools.wraps
AGENT_TOOLS = [log_tool_call(tool) for tool in RAW_TOOLS]


def parse_expense_text(text: str) -> ExpenseResponse:
    logger.info(f"Parsing expense text: {text!r}")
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
    req_start = time.perf_counter()
    logger.info(f"ASK [session={session_id}] -> {question!r}")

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
                "Use search_finance_docs for questions about budget policies, spending limits, rules, or uploaded documents, and cite the source filename. "
                "Grounding rule: When calling search_finance_docs, if it returns 'found': false, explicitly state that this information is not covered in the uploaded finance documents. Never guess or fabricate numbers, policies, or tax rates. "
                "When the user mentions relative dates (like today, yesterday, this week, this month), "
                "convert them to YYYY-MM-DD using today's date. "
                "Reply in the same language the user used (Arabic or English)."
            ),
            tools=AGENT_TOOLS,
        ),
    )

    save_message(session_id, "user", question)
    save_message(session_id, "model", response.text)

    total_ms = (time.perf_counter() - req_start) * 1000
    logger.info(f"ANSWER [session={session_id}] ({total_ms:.1f} ms) -> {response.text!r}")
    return response.text

async def stream_agent(question: str, session_id: str):
    """Run tool calling via Gemini async API, then stream the response via SSE."""
    import asyncio
    req_start = time.perf_counter()
    logger.info(f"ASK STREAM [session={session_id}] -> {question!r}")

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
    response = await client.aio.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=(
                f"You are a helpful personal finance assistant. Today's date is {today}. "
                "Always use the provided tools to answer questions about the user's expenses. "
                "Use search_finance_docs for questions about budget policies, spending limits, rules, or uploaded documents, and cite the source filename. "
                "When the user mentions relative dates (like today, yesterday, this week, this month), "
                "convert them to YYYY-MM-DD using today's date. "
                "Reply in the same language the user used (Arabic or English)."
            ),
            tools=AGENT_TOOLS,
        ),
    )

    full_answer = response.text or ""
    # Stream word by word over SSE
    for word in full_answer.split(" "):
        if word:
            yield f"data: {word} \n\n"
            await asyncio.sleep(0.03)

    save_message(session_id, "user", question)
    save_message(session_id, "model", full_answer)

    total_ms = (time.perf_counter() - req_start) * 1000
    logger.info(f"STREAM COMPLETE [session={session_id}] ({total_ms:.1f} ms)")
    yield "data: [DONE]\n\n"