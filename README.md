#  Remote MCP — Expense Tracker (Local Server)

A **remote MCP (Model Context Protocol) server** that lets an AI assistant like Claude track your expenses. You just talk in plain English — *"Add ₹250 for lunch today"* or *"How much did I spend on travel this month?"* — and the server saves and reads the data from a **Supabase PostgreSQL** database.

Built with **Python**, **FastMCP**, and **asyncpg**.

---

##  Table of Contents

- [What is this project?](#-what-is-this-project)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Architecture](#-architecture)
- [How it works (step by step)](#-how-it-works-step-by-step)
- [Tools & Resource](#-tools--resource)
- [Database Schema](#-database-schema)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [Connect to Claude](#-connect-to-claude)
- [Example Prompts](#-example-prompts)
- [Author](#-author)

---

##  What is this project?

**MCP (Model Context Protocol)** is a standard way for AI apps to use external tools.

Think of it like this:

> Claude is the **brain**. This server is the **hands**. The database is the **notebook**.

Claude understands what you say, the server does the actual work (add / read / summarize expenses), and the database stores everything permanently.

Because the server is **remote** (runs over HTTP), you can host it online and connect to it from anywhere — not just your own laptop.

---

##  Features

-  **Add expenses** with date, amount, category, subcategory and a note
-  **List expenses** between any two dates
-  **Summarize spending** by category (total amount + number of entries)
-  **Category list** available as an MCP resource (with a built-in default list)
-  **Cloud database** — data is stored in Supabase PostgreSQL, so nothing is lost on restart
-  **Async** — fully async code for fast responses
-  **Safe queries** — all SQL uses parameters (`$1, $2, ...`), so no SQL injection

---

##  Tech Stack

| Part | Technology |
|------|-----------|
| Language | Python 3 |
| MCP framework | [FastMCP](https://gofastmcp.com) |
| Database | Supabase (PostgreSQL) |
| DB driver | [asyncpg](https://github.com/MagicStack/asyncpg) |
| Package manager | [uv](https://docs.astral.sh/uv/) |
| Transport | HTTP (remote server) |

---

##  Architecture

The project has three simple layers: the **AI client**, the **MCP server**, and the **database**. Below are 3 diagrams that explain it from different angles.

### 1. End to end

How a message travels from you to the database and back.

```mermaid
flowchart LR
    A["User<br/>(chat message)"] --> B["Claude<br/>(MCP client)"]
    B -->|"MCP over HTTP"| C["FastMCP server<br/>main.py (port 8000)"]
    C -->|"asyncpg"| D[("Supabase<br/>PostgreSQL")]
    D -->|"rows"| C
    C -->|"tool result"| B
    B -->|"plain English answer"| A
```

### 2. Inside the server

What lives inside `main.py` and how the pieces connect.

```mermaid
flowchart TB
    subgraph Server["main.py - FastMCP server"]
        T1["add_expense"]
        T2["list_expenses"]
        T3["summarize"]
        R1["resource<br/>expense:///categories"]
        H1["ensure_db()<br/>creates table once"]
        H2["get_conn()<br/>opens DB connection"]
    end

    T1 --> H1
    T2 --> H1
    T3 --> H1
    H1 --> H2
    T1 --> H2
    T2 --> H2
    T3 --> H2
    H2 --> DB[("Supabase PostgreSQL<br/>expenses table")]
    R1 --> F["categories.json<br/>(fallback: built-in list)"]
```

### 3. Request lifecycle

What happens when you say *"Add 250 for lunch today"*.

```mermaid
sequenceDiagram
    participant U as User
    participant C as Claude
    participant S as FastMCP Server
    participant DB as Supabase PostgreSQL

    U->>C: Add 250 for lunch today
    C->>S: call add_expense(date, amount, category, ...)
    S->>S: ensure_db() - create table if first run
    S->>DB: INSERT INTO expenses ... RETURNING id
    DB-->>S: new expense id
    S-->>C: status success + id
    C-->>U: Done! Lunch expense added.
```

---

##  How it works (step by step)

1. **You talk to Claude** in normal language.
2. **Claude picks the right tool** (`add_expense`, `list_expenses` or `summarize`) and fills in the arguments (date, amount, category...).
3. The call reaches the **FastMCP server** over HTTP.
4. The server calls `ensure_db()`. On the very first request it creates the `expenses` table if it doesn't exist (after that it skips this step).
5. The server opens a connection to **Supabase PostgreSQL** with `get_conn()` and runs a parameterized SQL query.
6. The result is returned to Claude as JSON.
7. Claude explains the result to you in simple words.

> **Note:** `statement_cache_size=0` is set in the connection because Supabase's connection pooler does not support prepared statement caching.

**Error handling:** every tool is wrapped in `try/except`. If something goes wrong, it returns `{"status": "error", "message": "..."}` instead of crashing the server.

---

##  Tools & Resource

### Tools

| Tool | What it does | Arguments |
|------|-------------|-----------|
| `add_expense` | Saves a new expense and returns its `id` | `date`, `amount`, `category`, `subcategory` (optional), `note` (optional) |
| `list_expenses` | Returns all expenses between two dates (newest first) | `start_date`, `end_date` |
| `summarize` | Total amount and count per category, highest first | `start_date`, `end_date`, `category` (optional) |

Dates use the format **`YYYY-MM-DD`** (example: `2026-11-29`).

### Resource

| Resource | Description |
|----------|------------|
| `expense:///categories` | JSON list of expense categories. Reads `categories.json`; if the file is missing, falls back to a default list (Food & Dining, Transportation, Shopping, Entertainment, Bills & Utilities, Healthcare, Travel, Education, Business, Other). |

---

##  Database Schema

Table name: **`expenses`** (created automatically on first use)

| Column | Type | Notes |
|--------|------|-------|
| `id` | `SERIAL` | Primary key, auto increments |
| `date` | `TEXT` | Format `YYYY-MM-DD` |
| `amount` | `DOUBLE PRECISION` | Expense amount |
| `category` | `TEXT` | Required |
| `subcategory` | `TEXT` | Default empty |
| `note` | `TEXT` | Default empty |

---

##  Project Structure

```
Remote_MCP/
├── main.py            # MCP server: tools, resource, DB logic
├── categories.json    # Expense categories
├── pyproject.toml     # Project config & dependencies
├── uv.lock            # Locked dependency versions
├── .python-version    # Python version used
├── .gitignore
├── README.md
└── src/expensive/     # Project package folder
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/) installed
- A free [Supabase](https://supabase.com) project (for the PostgreSQL database)

### 1. Clone the repo

```bash
git clone https://github.com/Vivek-ML001/Remote_MCP.git
cd Remote_MCP
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Set the database URL

Get the connection string from **Supabase → Project Settings → Database → Connection string** (use the pooler URL), then set it as an environment variable.

**Linux / macOS**
```bash
export DATABASE_URL="postgresql://USER:PASSWORD@HOST:6543/postgres"
```

**Windows (PowerShell)**
```powershell
$env:DATABASE_URL="postgresql://USER:PASSWORD@HOST:6543/postgres"
```

>  Never commit your real database URL or password to GitHub.

### 4. Run the server

```bash
uv run python main.py
```

The server starts on **http://localhost:8000/mcp**.

### 5. (Optional) Test with MCP Inspector

```bash
npx @modelcontextprotocol/inspector
```

Choose **Streamable HTTP**, enter `http://localhost:8000/mcp`, and try the tools.

---

##  Connect to Claude

1. Deploy the server anywhere that can run Python (for example FastMCP Cloud, Render, Railway) and set the `DATABASE_URL` environment variable there.
2. Open **Claude → Settings → Connectors → Add custom connector**.
3. Paste your server URL, for example:
   ```
   https://<your-app>/mcp
   ```
4. Start a chat and ask Claude to add or summarize expenses.

---

## 💬 Example Prompts

- *"Add an expense of 250 for lunch today under Food & Dining."*
- *"Show all my expenses from 2026-11-01 to 2026-11-30."*
- *"Summarize my spending for this month."*
- *"How much did I spend on Travel in November?"*

---

##  Author

**Vivek Kumar**
- GitHub: [@Vivek-ML001](https://github.com/Vivek-ML001)
- LinkedIn: [vivek-kumar-9895a8254](https://www.linkedin.com/in/vivek-kumar-9895a8254/)

---

 If you found this useful, give the repo a star!
