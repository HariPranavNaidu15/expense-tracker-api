"""Pydantic models for the Expense Tracker API."""
from datetime import date as date_type
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ExpenseCreate(BaseModel):
    """Payload for creating a new expense. `id` is assigned by the server."""

    title: str = Field(..., min_length=1, description="Short description of the expense")
    amount: float = Field(..., gt=0, description="Expense amount, must be positive")
    category: str = Field(..., min_length=1, description="Category, e.g. 'Food', 'Travel'")
    date: date_type = Field(..., description="Date the expense occurred (YYYY-MM-DD)")

    @field_validator("title", "category")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("must not be blank")
        return v.strip()


class Expense(ExpenseCreate):
    """A stored expense, including its server-assigned id."""

    id: int


class TotalResponse(BaseModel):
    total: float
    category: Optional[str] = None
    count: int
