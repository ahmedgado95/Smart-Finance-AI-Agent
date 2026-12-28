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