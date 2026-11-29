from fastmcp import FastMCP
import os
import json
import asyncpg

DATABASE_URL = os.environ["DATABASE_URL"]
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

mcp = FastMCP("ExpenseTracker")
_db_initialized = False


async def get_conn():
    # statement_cache_size=0 prevents prepared statement errors on Supabase's pooler
    return await asyncpg.connect(DATABASE_URL, statement_cache_size=0)


async def ensure_db():
    global _db_initialized
    if _db_initialized:
        return
    conn = await get_conn()
    try:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id SERIAL PRIMARY KEY,
                date TEXT NOT NULL,
                amount DOUBLE PRECISION NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        """)
        _db_initialized = True
        print("Supabase PostgreSQL database initialized successfully")
    finally:
        await conn.close()


@mcp.tool()
async def add_expense(date, amount, category, subcategory="", note=""):
    """Add a new expense entry to the database."""
    try:
        await ensure_db()
        conn = await get_conn()
        try:
            expense_id = await conn.fetchval(
                """
                INSERT INTO expenses(date, amount, category, subcategory, note)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING id
                """,
                str(date),
                float(amount),
                str(category),
                str(subcategory),
                str(note),
            )
            return {
                "status": "success",
                "id": expense_id,
                "message": "Expense added successfully",
            }
        finally:
            await conn.close()
    except Exception as e:
        return {"status": "error", "message": f"Database error: {str(e)}"}


@mcp.tool()
async def list_expenses(start_date, end_date):
    """List expense entries within an inclusive date range."""
    try:
        await ensure_db()
        conn = await get_conn()
        try:
            rows = await conn.fetch(
                """
                SELECT id, date, amount, category, subcategory, note
                FROM expenses
                WHERE date BETWEEN $1 AND $2
                ORDER BY date DESC, id DESC
                """,
                str(start_date),
                str(end_date),
            )
            return [dict(r) for r in rows]
        finally:
            await conn.close()
    except Exception as e:
        return {"status": "error", "message": f"Error listing expenses: {str(e)}"}


@mcp.tool()
async def summarize(start_date, end_date, category=None):
    """Summarize expenses by category within an inclusive date range."""
    try:
        await ensure_db()
        conn = await get_conn()
        try:
            if category:
                rows = await conn.fetch(
                    """
                    SELECT category, SUM(amount) AS total_amount, COUNT(*) AS count
                    FROM expenses
                    WHERE date BETWEEN $1 AND $2 AND category = $3
                    GROUP BY category
                    ORDER BY total_amount DESC
                    """,
                    str(start_date),
                    str(end_date),
                    str(category),
                )
            else:
                rows = await conn.fetch(
                    """
                    SELECT category, SUM(amount) AS total_amount, COUNT(*) AS count
                    FROM expenses
                    WHERE date BETWEEN $1 AND $2
                    GROUP BY category
                    ORDER BY total_amount DESC
                    """,
                    str(start_date),
                    str(end_date),
                )
            return [dict(r) for r in rows]
        finally:
            await conn.close()
    except Exception as e:
        return {"status": "error", "message": f"Error summarizing expenses: {str(e)}"}


@mcp.resource("expense:///categories", mime_type="application/json")
def categories():
    try:
        default_categories = {
            "categories": [
                "Food & Dining",
                "Transportation",
                "Shopping",
                "Entertainment",
                "Bills & Utilities",
                "Healthcare",
                "Travel",
                "Education",
                "Business",
                "Other",
            ]
        }

        try:
            with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return json.dumps(default_categories, indent=2)
    except Exception as e:
        return f'{{"error": "Could not load categories: {str(e)}"}}'


# Start the server
if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)
    