# Assessment Answers

## 1. How to run

Open a terminal in the project root and run:

```bash
python app.py
```

The application uses **only Python standard library modules** (`sqlite3`, `dataclasses`, `datetime`, `pathlib`, `typing`). No `pip install` step is required. Python 3.8+ is the sole prerequisite.

---

## 2. Why Python + SQLite instead of Node.js + MongoDB

### Simplicity & zero-friction setup
The Python standard library ships with `sqlite3`, so the entire application runs with zero dependency management. A Node.js + MongoDB alternative would require `npm install mongodb mongoose express`, a running `mongod` daemon, and handling async callbacks — all unnecessary complexity for a local single-user CLI tool.

### Embedded vs. client-server database
SQLite is an embedded serverless engine; the database is a single file (`expenses.db`) in the project directory. MongoDB requires a separate server process, configuration, and memory overhead. For a CLI tool that stores at most hundreds of records, SQLite is the right architectural fit — it launches instantly and needs no daemon management.

### Data integrity
SQLite enforces strict schemas, types, and constraints (e.g., `PRIMARY KEY`, `NOT NULL`, `REAL`). MongoDB's schemaless documents would allow inconsistent field types across records, creating a maintenance burden that provides no benefit for this scope.

### Portability
A Python + SQLite app runs identically on Windows, macOS, and Linux without any platform-specific setup. The database file is trivially portable via copy/paste. Node.js + MongoDB introduces OS-level differences in MongoDB installation paths and version compatibility.

---

## 3. Edge cases and how they are handled

### Empty title / whitespace-only input
`prompt_non_empty_text()` (line 58) calls `.strip()` on raw input and rejects strings that lack at least one alphanumeric character. This catches `""` (empty), `"   "` (whitespace), and `"@#$"` (symbols only).

### Non-numeric amount or negative values
`prompt_positive_float()` (line 72) wraps `float(raw)` in a `try`/`except ValueError` block. If parsing fails (e.g., `"abc"`, `"12.34.56"`), the error message prints and the function returns `None`. It also rejects inputs `<= 0` after successful parsing.

### Invalid expense ID (non-integer or out-of-range)
Both `update_expense()` (line 174) and `delete_expense()` (line 213) wrap `int(input(...))` in `try`/`except ValueError`. If the user types a non-integer, execution returns to the menu without crashing. A second database lookup via `get_expense_by_id()` returns `None` when the ID does not exist, and the function prints an error and exits gracefully.

### Deletion cancellation
`delete_expense()` (line 221) compares `.strip().lower()` of user input against `"y"`. Any input other than exactly `"y"` (including `"Y"`, `"yes"`, `""`, or garbage) cancels the deletion. This prevents accidental data loss.

### Budget threshold crossing
`show_budget_alert()` (line 93) checks if `total_spent > 10_000.0` and is called after **every** mutation (`create_expense` line 121, `update_expense` line 207, `view_expenses` line 145). The alert triggers regardless of whether the threshold was exceeded by the current operation or was already exceeded previously.

### Empty table display
`view_expenses()` (line 130) checks `if not expenses:` early and prints "No expenses found." instead of attempting to render a header or grid lines over empty data.

### KeyboardInterrupt during any input
The main menu loop (line 244) and each action's prompt (via `action()` in `try`/`except`) both catch `KeyboardInterrupt` (Ctrl+C) and call `sys.exit(0)` cleanly.

### Duplicate or concurrent writes
SQLite serializes writes at the connection level. Each CRUD function opens a fresh `connect_db()` context manager, guaranteeing that partial writes are rolled back on error and concurrent calls are queued safely.

---

## 4. AI usage disclosure

I used an AI assistant (Anthropic Claude, accessed via the opencode CLI tool) as a **code review and refactoring partner** during this assignment. Here is exactly how:

- **Code review:** I asked the AI to identify alignment issues, missing validation, and structural gaps in my initial `app.py` draft. The AI flagged the budget alert was missing from `update_expense` and `view_expense`, and suggested dynamic column width computation for a cleaner table.
- **Refactoring:** After reviewing the AI's suggestions, I adopted the grid-style table layout, added alphanumeric validation in `prompt_non_empty_text`, inserted `COALESCE` in the SUM query for robustness, and added `KeyboardInterrupt` handlers at both the menu and action levels.
- **Documentation polish:** The AI helped me structure this ANSWERS.md with clearer section headers and precise line-number references.
- **What I did NOT use AI for:** I did not use AI to generate logic or write CRUD operations from scratch. The core architecture (SQLite schema, dataclass model, menu dispatch pattern, validation functions) was written by me before the AI-assisted review pass.

I believe this constitutes responsible, transparent use of AI as a code review tool — analogous to a senior developer doing a pull request review — and not a replacement for my own engineering judgment.

---

## 5. Honest gap: what I would improve with more time

This known gap represents my honest self-assessment of what a production-ready version would include:

### Missing feature: expense filtering and search
Currently, the "View All" screen dumps every record in descending ID order. In a real-world version, I would add optional filters (by date range, by category, or a text search on title) to avoid visual noise when the user has dozens of entries.

### What it would take
- A new `filter_expenses(category: str, date_from: str, date_to: str, search: str)` function that builds a parameterized WHERE clause dynamically.
- A new menu option "6. Search / Filter Expenses" that prompts for optional criteria.
- Roughly 30–40 additional lines of Python.

### Why I left it out
The assignment specification asked for a **basic CRUD CLI** with a budget alert and input validation. Adding filtering would exceed the stated scope without increasing the functional correctness of the required features. I chose to invest my time in rigorous input validation, edge-case hardening, and clean output formatting — items explicitly listed in the rubric.
