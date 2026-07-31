"""Simple storage layer for expenses.

Keeps expenses in memory for fast access and mirrors them to a local JSON
file so data survives a server restart. No database is used, per the
assignment spec.
"""
import json
import threading
from pathlib import Path
from typing import Dict, List, Optional

from .models import Expense, ExpenseCreate

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "expenses.json"


class ExpenseStore:
    def __init__(self, data_file: Path = DATA_FILE) -> None:
        self._data_file = data_file
        self._lock = threading.Lock()
        self._expenses: Dict[int, Expense] = {}
        self._next_id = 1
        self._load()

    # -- persistence -------------------------------------------------
    def _load(self) -> None:
        if not self._data_file.exists():
            return
        try:
            raw = json.loads(self._data_file.read_text())
        except (json.JSONDecodeError, OSError):
            return
        for item in raw:
            expense = Expense(**item)
            self._expenses[expense.id] = expense
        if self._expenses:
            self._next_id = max(self._expenses) + 1

    def _persist(self) -> None:
        self._data_file.parent.mkdir(parents=True, exist_ok=True)
        payload = [json.loads(e.model_dump_json()) for e in self._expenses.values()]
        self._data_file.write_text(json.dumps(payload, indent=2, default=str))

    # -- CRUD ----------------------------------------------------------
    def add(self, payload: ExpenseCreate) -> Expense:
        with self._lock:
            expense = Expense(id=self._next_id, **payload.model_dump())
            self._expenses[expense.id] = expense
            self._next_id += 1
            self._persist()
            return expense

    def list(self, category: Optional[str] = None) -> List[Expense]:
        items = list(self._expenses.values())
        if category is not None:
            items = [e for e in items if e.category.lower() == category.lower()]
        return sorted(items, key=lambda e: e.id)

    def get(self, expense_id: int) -> Optional[Expense]:
        return self._expenses.get(expense_id)

    def delete(self, expense_id: int) -> bool:
        with self._lock:
            if expense_id not in self._expenses:
                return False
            del self._expenses[expense_id]
            self._persist()
            return True

    def total(self, category: Optional[str] = None) -> float:
        items = self.list(category=category)
        return round(sum(e.amount for e in items), 2)

    def totals_by_category(self) -> Dict[str, float]:
        totals: Dict[str, float] = {}
        for e in self._expenses.values():
            totals[e.category] = round(totals.get(e.category, 0.0) + e.amount, 2)
        return totals

    def clear(self) -> None:
        """Used by tests to reset state."""
        with self._lock:
            self._expenses.clear()
            self._next_id = 1
            if self._data_file.exists():
                self._data_file.unlink()
