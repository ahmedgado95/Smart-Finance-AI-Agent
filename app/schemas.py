from typing import Literal
from pydantic import BaseModel, Field


class ExpenseRequest(BaseModel):
    text: str = Field(..., description="The raw user message describing an expense")


class ExpenseResponse(BaseModel):
    amount: float = Field(..., description="The numeric amount spent")
    currency: str = Field(default="EGP", description="Currency code, e.g. EGP, USD")
    category: Literal["food", "transport", "utilities", "shopping", "entertainment", "other"] = Field(
        ..., description="Best matching category for the expense"
    )
    description: str = Field(..., description="Short clean description of what was bought or paid")