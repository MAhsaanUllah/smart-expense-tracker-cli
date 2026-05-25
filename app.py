import sqlite3
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional
# ANSI escape color codes
BOLD = "\033[1m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"
DB_FILE = Path(__file__).resolve().with_name("expenses.db")
DATETIME_FORMAT = "%Y-%m-%d %H:%M"
BUDGET_WARNING_THRESHOLD = 10_000.0
@dataclass
class Expense:
    id: int
    title: str
    amount: float
    category: str
    date: str
def connect_db() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    return connection
def init_db() -> None:
    with connect_db() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL
            )
            """
        )
def get_total_budget_used() -> float:
    with connect_db() as connection:
        cursor = connection.execute("SELECT COALESCE(SUM(amount), 0.0) AS total FROM expenses")
        return float(cursor.fetchone()["total"])
def fetch_expenses() -> list[Expense]:
    with connect_db() as connection:
        cursor = connection.execute("SELECT * FROM expenses ORDER BY id DESC")
        return [Expense(**dict(row)) for row in cursor.fetchall()]
def prompt_non_empty_text(message: str, default: Optional[str] = None) -> Optional[str]:
    value = input(message).strip()
    if not value:
        return default
    if not any(c.isalnum() for c in value):
        print(f"{RED}Error: Text must contain at least one letter or digit.{RESET}")
        return None
    return value
def prompt_positive_float(message: str, default: Optional[float] = None) -> Optional[float]:
    raw_value = input(message).strip()
    if not raw_value:
        return default
    try:
        value = float(raw_value)
        if value <= 0:
            print(f"{RED}Error: Amount must be greater than 0.{RESET}")
            return None
        return value
    except ValueError:
        print(f"{RED}Error: Invalid number format. Please enter a numeric value (e.g. 1500.50).{RESET}")
        return None
def show_budget_alert(total_spent: float) -> None:
    if total_spent > BUDGET_WARNING_THRESHOLD:
        print(
            f"{YELLOW}\n  BUDGET ALERT: Total spending is PKR {total_spent:.2f}, "
            f"which exceeds the warning threshold of PKR {BUDGET_WARNING_THRESHOLD:.2f}.{RESET}"
        )
def create_expense() -> None:
    print(f"\n{CYAN}--- Add New Expense ---{RESET}")
    title = prompt_non_empty_text("  Title / item name: ")
    if not title:
        print(f"{RED}  Error: Title cannot be empty.{RESET}")
        return
    amount = prompt_positive_float("  Amount (PKR): ")
    if amount is None:
        return
    category = prompt_non_empty_text(
        "  Category (e.g. Food, Transport, Bills) [General]: ", default="General"
    )
    category = category or "General"
    date_text = datetime.now().strftime(DATETIME_FORMAT)
    with connect_db() as connection:
        connection.execute(
            "INSERT INTO expenses (title, amount, category, date) VALUES (?, ?, ?, ?)",
            (title, amount, category, date_text),
        )
    print(f"{GREEN}  Expense added successfully.{RESET}")
    show_budget_alert(get_total_budget_used())
def view_expenses() -> None:
    print(f"\n{CYAN}--- All Expenses ---{RESET}")
    expenses = fetch_expenses()
    if not expenses:
        print(f"{YELLOW}  No expenses found.{RESET}")
        return
    total_spent = get_total_budget_used()
    col_id = "ID"
    col_title = "Title"
    col_amount = "Amount (PKR)"
    col_cat = "Category"
    col_date = "Date"
    max_id = max(len(str(e.id)) for e in expenses) if expenses else 0
    max_title = max((len(e.title) for e in expenses), default=0)
    max_cat = max((len(e.category) for e in expenses), default=0)
    w_id = max(len(col_id), max_id, 3) + 1
    w_title = max(len(col_title), min(max_title, 30), 5) + 1
    w_amount = max(len(col_amount), 10) + 1
    w_cat = max(len(col_cat), min(max_cat, 18), 8) + 1
    w_date = max(len(col_date), 16) + 1
    sep = (
        f"{CYAN}+{'-' * w_id}"
        f"+{'-' * w_title}"
        f"+{'-' * w_amount}"
        f"+{'-' * w_cat}"
        f"+{'-' * w_date}+{RESET}"
    )
    header = (
        f"{BOLD}{CYAN}| {'ID':<{w_id - 1}}"
        f"| {'Title':<{w_title - 1}}"
        f"| {'Amount (PKR)':>{w_amount - 1}}"
        f"| {'Category':<{w_cat - 1}}"
        f"| {'Date':<{w_date - 1}}|{RESET}"
    )
    print(sep)
    print(header)
    print(sep)
    for e in expenses:
        title_cell = e.title if len(e.title) <= w_title - 1 else e.title[: w_title - 4] + "..."
        cat_cell = (
            e.category
            if len(e.category) <= w_cat - 1
            else e.category[: w_cat - 4] + "..."
        )
        print(
            f"| {e.id:<{w_id - 1}}"
            f"| {title_cell:<{w_title - 1}}"
            f"| {e.amount:>{w_amount - 1}.2f}"
            f"| {cat_cell:<{w_cat - 1}}"
            f"| {e.date:<{w_date - 1}}|"
        )
    print(sep)
    print(f"{BOLD}\n  Total spending: PKR {total_spent:.2f}{RESET}")
    show_budget_alert(total_spent)
def get_expense_by_id(expense_id: int) -> Optional[Expense]:
    with connect_db() as connection:
        cursor = connection.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,))
        row = cursor.fetchone()
        return Expense(**dict(row)) if row else None
def update_expense() -> None:
    print(f"\n{CYAN}--- Update Expense ---{RESET}")
    try:
        expense_id = int(input("  Expense ID to update: ").strip())
    except ValueError:
        print(f"{RED}  Error: ID must be an integer.{RESET}")
        return
    expense = get_expense_by_id(expense_id)
    if not expense:
        print(f"{RED}  Error: Expense ID not found.{RESET}")
        return
    print(
        f"{CYAN}  Current -> Title: {expense.title}, Amount: PKR {expense.amount:.2f}, "
        f"Category: {expense.category}{RESET}"
    )
    updated_title = prompt_non_empty_text(
        f"  New title (Enter to keep '{expense.title}'): ",
        default=expense.title,
    )
    if updated_title is None:
        return
    updated_amount = prompt_positive_float(
        f"  New amount (Enter to keep {expense.amount:.2f}): ",
        default=expense.amount,
    )
    if updated_amount is None:
        return
    updated_category = prompt_non_empty_text(
        f"  New category (Enter to keep '{expense.category}'): ",
        default=expense.category,
    )
    if updated_category is None:
        return
    with connect_db() as connection:
        connection.execute(
            "UPDATE expenses SET title = ?, amount = ?, category = ? WHERE id = ?",
            (updated_title, updated_amount, updated_category, expense_id),
        )
    print(f"{GREEN}  Expense updated successfully.{RESET}")
    show_budget_alert(get_total_budget_used())
def delete_expense() -> None:
    print(f"\n{CYAN}--- Delete Expense ---{RESET}")
    try:
        expense_id = int(input("  Expense ID to delete: ").strip())
    except ValueError:
        print(f"{RED}  Error: ID must be an integer.{RESET}")
        return
    expense = get_expense_by_id(expense_id)
    if not expense:
        print(f"{RED}  Error: Expense ID not found.{RESET}")
        return
    confirm = (
        input(
            f"  Confirm deletion of '{expense.title}' for PKR {expense.amount:.2f}? (y/N): "
        )
        .strip()
        .lower()
    )
    if confirm != "y":
        print(f"{YELLOW}  Deletion canceled.{RESET}")
        return
    with connect_db() as connection:
        connection.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    print(f"{GREEN}  Expense deleted successfully.{RESET}")
def main() -> None:
    init_db()
    actions = {
        "1": create_expense,
        "2": view_expenses,
        "3": update_expense,
        "4": delete_expense,
        "5": lambda: sys.exit(0),
    }
    while True:
        print()
        print(f"{YELLOW}{'=' * 45}{RESET}")
        print(f"{BOLD}{CYAN}       SMART EXPENSE TRACKER{RESET}")
        print(f"{YELLOW}{'=' * 45}{RESET}")
        print(f"{YELLOW}   1. Add Expense{RESET}")
        print(f"{YELLOW}   2. View All Expenses{RESET}")
        print(f"{YELLOW}   3. Update Expense{RESET}")
        print(f"{YELLOW}   4. Delete Expense{RESET}")
        print(f"{YELLOW}   5. Exit{RESET}")
        print(f"{YELLOW}{'-' * 45}{RESET}")
        try:
            choice = input("   Choose an option (1-5): ").strip()
        except KeyboardInterrupt:
            print(f"\n{YELLOW}   Interrupted. Exiting.{RESET}")
            sys.exit(0)
        action = actions.get(choice)
        if action is None:
            print(f"{RED}   Invalid option. Please choose a valid menu number (1-5).{RESET}")
            continue
        try:
            action()
        except KeyboardInterrupt:
            print(f"\n{YELLOW}   Interrupted. Exiting.{RESET}")
            sys.exit(0)
if __name__ == "__main__":
    main()