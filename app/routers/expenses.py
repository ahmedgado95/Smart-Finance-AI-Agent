from fastapi import APIRouter, HTTPException

from app.database import save_expense, get_all_expenses
from app.schemas import ExpenseRequest, ExpenseResponse
from app.services.agent_service import parse_expense_text

router = APIRouter(tags=["Expenses"])


@router.post("/parse-expense", response_model=ExpenseResponse)
def parse_expense(request: ExpenseRequest):
    try:
        parsed = parse_expense_text(request.text)
        save_expense(
            amount=parsed.amount,
            currency=parsed.currency,
            category=parsed.category,
            description=parsed.description,
            raw_text=request.text,
        )
        return parsed
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/expenses")
def list_expenses():
    return get_all_expenses()