import pytest
import app.database as db


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Use an isolated temporary SQLite database for every test."""
    test_db_path = tmp_path / "test_expenses.db"
    monkeypatch.setattr(db, "DB_PATH", test_db_path)
    db.init_db()
    yield


def test_add_and_total_spending():
    res1 = db.add_expense(200, "EGP", "food", "Lunch")
    res2 = db.add_expense(50, "EGP", "transport", "Uber")

    assert res1["status"] == "saved"
    assert res2["status"] == "saved"
    summary = db.get_total_spending()
    assert summary["total"] == 250.0
    assert summary["count"] == 2

def test_update_expense_partial():
    added = db.add_expense(100, "EGP", "food", "Coffee")
    expense_id = added["id"]

    updated = db.update_expense(expense_id, amount=150)
    assert updated["status"] == "updated"
    assert updated["amount"] == 150
    assert updated["category"] == "food"
    assert updated["description"] == "Coffee"


def test_delete_expense_and_not_found():
    added = db.add_expense(300, "EGP", "shopping", "Shoes")
    expense_id = added["id"]

    deleted = db.delete_expense(expense_id)
    assert deleted["status"] == "deleted"

    missing = db.delete_expense(9999)
    assert missing["status"] == "not_found"


def test_spending_breakdown():
    db.add_expense(500, "EGP", "utilities", "Electricity")
    db.add_expense(100, "EGP", "utilities", "Water")
    db.add_expense(200, "EGP", "food", "Groceries")

    breakdown = db.get_spending_breakdown()
    assert breakdown[0]["category"] == "utilities"
    assert breakdown[0]["total"] == 600.0
    assert breakdown[1]["category"] == "food"
    assert breakdown[1]["total"] == 200.0


def test_chat_history_order_and_limit():
    for i in range(1, 5):
        role = "user" if i % 2 == 1 else "model"
        db.save_message("s1", role, f"msg {i}")

    history = db.get_chat_history("s1", limit=2)
    assert len(history) == 2
    assert history[0]["content"] == "msg 3"
    assert history[1]["content"] == "msg 4"