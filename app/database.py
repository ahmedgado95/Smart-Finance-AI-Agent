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
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                currency TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                raw_text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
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
def get_spending_by_date_range(
    start_date: str,
    end_date: Optional[str] = None,
) -> dict:
    """Calculate total spending and list expenses between start_date and end_date (inclusive).

    Args:
        start_date: Start date in YYYY-MM-DD format.
        end_date: Optional end date in YYYY-MM-DD format. If omitted, defaults to start_date (single day).
    """
    effective_end = end_date or start_date
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, amount, currency, category, description, created_at
            FROM expenses
            WHERE DATE(created_at) BETWEEN ? AND ?
            ORDER BY created_at DESC
            """,
            (start_date, effective_end),
        ).fetchall()

        total_row = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count
            FROM expenses
            WHERE DATE(created_at) BETWEEN ? AND ?
            """,
            (start_date, effective_end),
        ).fetchone()

        return {
            "start_date": start_date,
            "end_date": effective_end,
            "total": total_row["total"],
            "count": total_row["count"],
            "expenses": [dict(row) for row in rows],
        }


def get_spending_breakdown(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> list[dict]:
    """Return total spending grouped by category, optionally filtered by date range.

    Args:
        start_date: Optional start date in YYYY-MM-DD format.
        end_date: Optional end date in YYYY-MM-DD format.
    """
    with get_connection() as conn:
        if start_date and end_date:
            rows = conn.execute(
                """
                SELECT category, COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count
                FROM expenses
                WHERE DATE(created_at) BETWEEN ? AND ?
                GROUP BY category
                ORDER BY total DESC
                """,
                (start_date, end_date),
            ).fetchall()
        elif start_date:
            rows = conn.execute(
                """
                SELECT category, COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count
                FROM expenses
                WHERE DATE(created_at) >= ?
                GROUP BY category
                ORDER BY total DESC
                """,
                (start_date,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT category, COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count
                FROM expenses
                GROUP BY category
                ORDER BY total DESC
                """
            ).fetchall()

        return [dict(row) for row in rows]