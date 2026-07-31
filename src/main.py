"""Smart Expense Tracker API.

Endpoints:
  POST   /expenses              add an expense
  GET    /expenses              list expenses (optional ?category=)
  GET    /expenses/total        total expenses (optional ?category=), plus
                                 a full category breakdown
  DELETE /expenses/{id}         delete an expense

Bonus: GET /expenses/search?q=  simple case-insensitive title search
"""
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from .models import Expense, ExpenseCreate, TotalResponse
from .storage import ExpenseStore

app = FastAPI(
    title="Smart Expense Tracker API",
    description="A small REST API for tracking personal expenses.",
    version="1.0.0",
)

store = ExpenseStore()


@app.post("/expenses", response_model=Expense, status_code=201)
def add_expense(payload: ExpenseCreate) -> Expense:
    """Add a new expense."""
    return store.add(payload)


@app.get("/expenses", response_model=List[Expense])
def list_expenses(
    category: Optional[str] = Query(None, description="Filter by category, case-insensitive")
) -> List[Expense]:
    """List all expenses, optionally filtered by category."""
    return store.list(category=category)


@app.get("/expenses/search", response_model=List[Expense])
def search_expenses(
    q: str = Query(..., min_length=1, description="Search term matched against expense titles")
) -> List[Expense]:
    """Bonus endpoint: case-insensitive search over expense titles."""
    q_lower = q.lower()
    return [e for e in store.list() if q_lower in e.title.lower()]


@app.get("/expenses/total")
def get_total(
    category: Optional[str] = Query(None, description="Restrict the total to one category")
) -> TotalResponse:
    """Total expenses overall, or for a single category if `category` is given.

    Also returns a full per-category breakdown for convenience.
    """
    total = store.total(category=category)
    count = len(store.list(category=category))
    response = TotalResponse(total=total, category=category, count=count)
    body = response.model_dump()
    body["by_category"] = store.totals_by_category()
    return JSONResponse(content=body)


@app.get("/expenses/{expense_id}", response_model=Expense)
def get_expense(expense_id: int) -> Expense:
    """Fetch a single expense by id."""
    expense = store.get(expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail=f"Expense {expense_id} not found")
    return expense


@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int) -> None:
    """Delete an expense by id."""
    deleted = store.delete(expense_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Expense {expense_id} not found")
    return None


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
