import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("data/expenses.db")


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def save_expense(amount: float, currency: str, category: str, description: str, raw_text: str) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO expenses (amount, currency, category, description, raw_text)
            VALUES (?, ?, ?, ?, ?)
            """,
            (amount, currency, category, description, raw_text),
        )
        conn.commit()
        return cursor.lastrowid


def get_all_expenses() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM expenses ORDER BY created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]

def get_total_spending(category: Optional[str] = None) -> dict:
    """Calculate total spending across all expenses, optionally filtered by category.

    Args:
        category: Optional category filter (food, transport, utilities, shopping, entertainment, other).
    """
    with get_connection() as conn:
        if category:
            row = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count FROM expenses WHERE category = ?",
                (category,),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count FROM expenses"
            ).fetchone()

        return {
            "category": category or "all",
            "total": row["total"],
            "count": row["count"],
        }


def get_expenses_by_category(category: str) -> list[dict]:
    """Return all saved expenses belonging to a specific category.

    Args:
        category: One of food, transport, utilities, shopping, entertainment, other.
    """
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, amount, currency, category, description, created_at FROM expenses WHERE category = ? ORDER BY created_at DESC",
            (category,),
        ).fetchall()
        return [dict(row) for row in rows]
def save_message(session_id: str, role: str, content: str) -> None:
    """Save a single chat message (role: 'user' or 'model') to chat_history."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_history (session_id, role, content) VALUES (?, ?, ?)",
            (session_id, role, content),
        )
        conn.commit()


def get_chat_history(session_id: str, limit: int = 10) -> list[dict]:
    """Return the most recent messages for a session ordered from oldest to newest."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT role, content FROM (
                SELECT id, role, content FROM chat_history
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
            ) ORDER BY id ASC
            """,
            (session_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]
def add_expense(
    amount: float,
    currency: str,
    category: str,
    description: str,
) -> dict:
    """Save a new expense to the database.

    Args:
        amount: The numeric amount spent (must be positive).
        currency: Currency code such as EGP, USD, or EUR. Default to EGP if not mentioned.
        category: One of food, transport, utilities, shopping, entertainment, other.
        description: Short description of what was paid for.
    """
    raw_text = f"Added via chat: {amount} {currency} - {description}"
    expense_id = save_expense(amount, currency, category, description, raw_text)
    return {
        "status": "saved",
        "id": expense_id,
        "amount": amount,
        "currency": currency,
        "category": category,
        "description": description,
    }


def delete_expense(expense_id: int) -> dict:
    """Delete an expense from the database by its ID.

    Args:
        expense_id: The numeric ID of the expense to delete.
    """
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        conn.commit()
        if cursor.rowcount == 0:
            return {"status": "not_found", "id": expense_id}
        return {"status": "deleted", "id": expense_id}


def update_expense(
    expense_id: int,
    amount: Optional[float] = None,
    category: Optional[str] = None,
    description: Optional[str] = None,
) -> dict:
    """Update one or more fields of an existing expense by its ID.

    Args:
        expense_id: The numeric ID of the expense to update.
        amount: New amount if changing it.
        category: New category if changing it (food, transport, utilities, shopping, entertainment, other).
        description: New description if changing it.
    """
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT * FROM expenses WHERE id = ?", (expense_id,)
        ).fetchone()
        if not existing:
            return {"status": "not_found", "id": expense_id}

        new_amount = amount if amount is not None else existing["amount"]
        new_category = category if category is not None else existing["category"]
        new_description = description if description is not None else existing["description"]

        conn.execute(
            """
            UPDATE expenses
            SET amount = ?, category = ?, description = ?
            WHERE id = ?
            """,
            (new_amount, new_category, new_description, expense_id),
        )
        conn.commit()
        return {
            "status": "updated",
            "id": expense_id,
            "amount": new_amount,
            "category": new_category,
            "description": new_description,
        }