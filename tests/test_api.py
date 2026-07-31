"""Tests for the Smart Expense Tracker API."""
import pytest
from fastapi.testclient import TestClient

from src.main import app, store


@pytest.fixture(autouse=True)
def reset_store():
    """Ensure each test starts with a clean, isolated store."""
    store.clear()
    yield
    store.clear()


@pytest.fixture
def client():
    return TestClient(app)


def make_expense(**overrides):
    payload = {
        "title": "Lunch",
        "amount": 12.50,
        "category": "Food",
        "date": "2026-07-01",
    }
    payload.update(overrides)
    return payload


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_add_expense_returns_created_expense_with_id(client):
    resp = client.post("/expenses", json=make_expense())
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] == 1
    assert body["title"] == "Lunch"
    assert body["amount"] == 12.50
    assert body["category"] == "Food"
    assert body["date"] == "2026-07-01"


def test_add_expense_ids_increment(client):
    client.post("/expenses", json=make_expense(title="Coffee"))
    resp2 = client.post("/expenses", json=make_expense(title="Taxi"))
    assert resp2.json()["id"] == 2


@pytest.mark.parametrize(
    "bad_field,bad_value",
    [
        ("amount", -5),
        ("amount", 0),
        ("title", ""),
        ("category", ""),
    ],
)
def test_add_expense_validation_errors(client, bad_field, bad_value):
    resp = client.post("/expenses", json=make_expense(**{bad_field: bad_value}))
    assert resp.status_code == 422


def test_add_expense_invalid_date_rejected(client):
    resp = client.post("/expenses", json=make_expense(date="not-a-date"))
    assert resp.status_code == 422


def test_list_expenses_empty(client):
    resp = client.get("/expenses")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_expenses_returns_all(client):
    client.post("/expenses", json=make_expense(title="Lunch", category="Food"))
    client.post("/expenses", json=make_expense(title="Bus ticket", category="Travel"))
    resp = client.get("/expenses")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_filter_expenses_by_category(client):
    client.post("/expenses", json=make_expense(title="Lunch", category="Food"))
    client.post("/expenses", json=make_expense(title="Bus ticket", category="Travel"))
    client.post("/expenses", json=make_expense(title="Dinner", category="food"))  # case-insensitive

    resp = client.get("/expenses", params={"category": "Food"})
    assert resp.status_code == 200
    titles = {e["title"] for e in resp.json()}
    assert titles == {"Lunch", "Dinner"}


def test_filter_by_unknown_category_returns_empty(client):
    client.post("/expenses", json=make_expense(category="Food"))
    resp = client.get("/expenses", params={"category": "Nonexistent"})
    assert resp.status_code == 200
    assert resp.json() == []


def test_get_single_expense(client):
    created = client.post("/expenses", json=make_expense()).json()
    resp = client.get(f"/expenses/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


def test_get_missing_expense_404(client):
    resp = client.get("/expenses/999")
    assert resp.status_code == 404


def test_delete_expense(client):
    created = client.post("/expenses", json=make_expense()).json()
    resp = client.delete(f"/expenses/{created['id']}")
    assert resp.status_code == 204

    resp = client.get(f"/expenses/{created['id']}")
    assert resp.status_code == 404


def test_delete_missing_expense_404(client):
    resp = client.delete("/expenses/999")
    assert resp.status_code == 404


def test_total_overall(client):
    client.post("/expenses", json=make_expense(amount=10, category="Food"))
    client.post("/expenses", json=make_expense(amount=25.5, category="Travel"))
    resp = client.get("/expenses/total")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 35.5
    assert body["count"] == 2
    assert body["by_category"] == {"Food": 10, "Travel": 25.5}


def test_total_by_category(client):
    client.post("/expenses", json=make_expense(amount=10, category="Food"))
    client.post("/expenses", json=make_expense(amount=5, category="Food"))
    client.post("/expenses", json=make_expense(amount=25.5, category="Travel"))
    resp = client.get("/expenses/total", params={"category": "Food"})
    body = resp.json()
    assert body["total"] == 15
    assert body["category"] == "Food"
    assert body["count"] == 2


def test_total_with_no_expenses_is_zero(client):
    resp = client.get("/expenses/total")
    body = resp.json()
    assert body["total"] == 0
    assert body["count"] == 0
    assert body["by_category"] == {}


def test_search_expenses_by_title(client):
    client.post("/expenses", json=make_expense(title="Grocery run"))
    client.post("/expenses", json=make_expense(title="Movie night"))
    resp = client.get("/expenses/search", params={"q": "grocery"})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["title"] == "Grocery run"


def test_persistence_across_store_instances(client, tmp_path):
    """Data written by the store is mirrored to the JSON file on disk."""
    from src.storage import ExpenseStore
    from src.models import ExpenseCreate
    import datetime

    data_file = tmp_path / "expenses.json"
    store1 = ExpenseStore(data_file=data_file)
    store1.add(ExpenseCreate(title="Test", amount=1, category="Misc", date=datetime.date(2026, 1, 1)))

    store2 = ExpenseStore(data_file=data_file)
    assert len(store2.list()) == 1
    assert store2.list()[0].title == "Test"
