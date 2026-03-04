#!/usr/bin/env python3

"""
Simple tracker script

This keeps a tiny daily log of what you worked on. It stores rows in a
small file database next to this script called `tracker.db`.

Dates are saved in `yymmdd` format (no spaces) so they are short and easy
to read. If you haven't added an entry in a while, the script will ask
you about the missing days so you can fill them in.

Run with `python tracker.py` and follow the simple prompts.
"""

import sqlite3
from datetime import datetime, date, timedelta
from pathlib import Path
import sys
from typing import Optional, List


# Where the small database file lives (beside this script)
DB_FILE = Path(__file__).parent / "tracker.db"


def init_db(db_path: Path):
    # Make the table if it is not already there.
    # The table keeps: date, task, hours, optional notes, and when it was made.
    """
    Create the `logs` table if it doesn't already exist.
    The simplified schema stores `hours` only (no percent column).
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_date TEXT NOT NULL,
            task TEXT,
            hours REAL,
            notes TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def save_entry(db_path: Path, entry_date: str, task: str, hours: float, notes: str):
    # Save one row into the database and return the new row id.
    # entry_date should be a short string like '260304' (yymmdd).
    """Insert a new log row and return the row id."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO logs (entry_date, task, hours, notes, created_at) VALUES (?, ?, ?, ?, ?)",
        (entry_date, task, hours, notes, datetime.utcnow().isoformat()),
    )
    conn.commit()
    rowid = cur.lastrowid
    conn.close()
    return rowid


def _parse_entry_date(value: Optional[str]) -> Optional[date]:
    # Try to turn a stored date string into a real date object.
    # We accept short form yymmdd (example: 260304) or full ISO dates.
    """Try to parse stored entry date into a date object.

    Accepts `yymmdd` (e.g. 260304) or ISO `YYYY-MM-DD`. Returns None if
    parsing fails.
    """
    if not value:
        return None
    for fmt in ("%y%m%d", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value).date()
    except Exception:
        return None


def get_last_entry_date(db_path: Path) -> Optional[date]:
    # Look up the newest row and give back its date as a date object.
    """Return the date of the most recent entry, or None if no rows exist."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT entry_date, created_at FROM logs ORDER BY id DESC LIMIT 1")
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    entry_date_str, created_at = row
    d = _parse_entry_date(entry_date_str)
    if d:
        return d
    try:
        return datetime.fromisoformat(created_at).date()
    except Exception:
        return None


def _format_yymmdd(d: date) -> str:
    # Make a short date string with two-digit year, month, day: yymmdd
    return d.strftime("%y%m%d")


def prompt_hours_or_percent() -> float:
    # Ask the user for either hours or a percent number.
    # If they type 0..10 we treat that as hours. If they type a bigger
    # number we treat that as a percent of an 8-hour day (e.g. 75 -> 6 hours).
    """Prompt for a single numeric value and return hours (float).

    Rules:
    - If user enters a value between 0 and 10 (inclusive) it is treated as
      hours and returned directly.
    - If user enters a value greater than 10 it is treated as a percent
      (e.g. 75 means 75% of an 8-hour day); hours = percent/100 * 8.
    - Negative values are rejected and the prompt repeats.
    """
    while True:
        s = input("Enter number (0-10 for hours, >10 for percent of 8 hours): ").strip()
        try:
            v = float(s)
        except ValueError:
            print("Please enter a numeric value.")
            continue

        if v < 0:
            print("Negative values are not allowed. Try again.")
            continue

        if v <= 10.0:
            return v
        else:
            percent = v
            hours = (percent / 100.0) * 8.0
            return hours


def main():
    # This is the short, friendly entry loop.
    # It decides which dates we should ask about and then asks for each one.
    print("Tracker - record a daily work log entry")

    init_db(DB_FILE)

    last = get_last_entry_date(DB_FILE)
    today = date.today()

    # Make a list of dates we will ask about.
    dates_to_prompt: List[date] = []
    if last is None:
        # No previous rows, only ask about today
        dates_to_prompt = [today]
    else:
        if last < today:
            # We missed some days. Ask for each missing day in order.
            cur = last + timedelta(days=1)
            while cur <= today:
                dates_to_prompt.append(cur)
                cur = cur + timedelta(days=1)
        else:
            # Already have an entry for today, but still allow adding another
            dates_to_prompt = [today]

    for d in dates_to_prompt:
        dlabel = _format_yymmdd(d)
        if d < today:
            # For past days allow skipping if user doesn't want to fill them
            choice = input(f"Add entry for {dlabel}? [Y/n]: ").strip().lower()
            if choice and choice.startswith("n"):
                print(f"Skipping {dlabel}.")
                continue

        # Short header so the user knows which date they are entering.
        print(f"\n--- Entry for {dlabel} ---")
        task = input("Task description (what did you work on?): ").strip()
        hours = prompt_hours_or_percent()
        notes = input("Optional notes (press Enter to skip): ").strip()

        rowid = save_entry(DB_FILE, dlabel, task, hours, notes)
        print(f"Saved entry id={rowid} for date {dlabel} into {DB_FILE}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(1)
