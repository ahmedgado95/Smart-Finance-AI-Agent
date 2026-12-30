import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google import genai
from google.genai import types
from datetime import date

from app.schemas import ExpenseRequest, ExpenseResponse, AskRequest, AskResponse
from app.database import (
    init_db,
    save_expense,
    get_all_expenses,
    get_total_spending,
    get_expenses_by_category,
    save_message,
    get_chat_history,
    add_expense,
    delete_expense,
    update_expense,
    get_spending_by_date_range,
    get_spending_breakdown,
)

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY is not set in .env")

client = genai.Client(api_key=api_key)

app = FastAPI(title="Smart Finance AI Agent")

init_db()


@app.get("/")
def root():
    return {"status": "running", "message": "Smart Finance AI Agent is live"}


@app.post("/parse-expense", response_model=ExpenseResponse)
def parse_expense(request: ExpenseRequest):
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"Extract the expense details from this message: {request.text}",
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ExpenseResponse,
            ),
        )
        expense = ExpenseResponse.model_validate_json(response.text)

        save_expense(
            amount=expense.amount,
            currency=expense.currency,
            category=expense.category,
            description=expense.description,
            raw_text=request.text,
        )

        return expense
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/expenses")
def list_expenses():
    return get_all_expenses()

@app.post("/ask", response_model=AskResponse)
def ask_agent(request: AskRequest):
    try:
        history = get_chat_history(request.session_id, limit=10)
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
                parts=[types.Part.from_text(text=request.question)],
            )
        )
        today = date.today().isoformat()
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=(
                    f"You are a helpful personal finance assistant. Today's date is {today}. "
                    "Always use the provided tools to answer questions about the user's expenses. "
                    "When the user mentions relative dates (like today, yesterday, this week, this month), "
                    "convert them to YYYY-MM-DD using today's date. "
                    "Reply in the same language the user used (Arabic or English)."
                ),
                tools=[
                    get_total_spending,
                    get_expenses_by_category,
                    add_expense,
                    delete_expense,
                    update_expense,
                    get_spending_by_date_range,
                    get_spending_breakdown,
                ],
            ),
        )
        save_message(request.session_id, "user", request.question)
        save_message(request.session_id, "model", response.text)

        return AskResponse(answer=response.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))