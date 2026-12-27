import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google import genai
from google.genai import types

from app.schemas import ExpenseRequest, ExpenseResponse

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY is not set in .env")

client = genai.Client(api_key=api_key)

app = FastAPI(title="Smart Finance AI Agent")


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
        return ExpenseResponse.model_validate_json(response.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))