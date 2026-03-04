#!/usr/bin/env python3

"""
Simple tracker script

This script is a small, beginner-friendly example that records daily work
log entries into a SQLite database (`tracker.db`). It's intended as a
learning exercise and will be extended later with a GUI and version control.

Features added here:
- prompt for a date (defaults to today)
- prompt for a task description
- prompt for hours worked (or accept a percent of an 8-hour day)
- optional free-text notes
- save entries into a local SQLite database

Notes for beginners:
- The database file `tracker.db` will be created next to this script.
- `hours` is stored as a number (float). `percent_of_day` is computed from
  `hours` using an 8-hour workday baseline.
"""

import sqlite3
from datetime import datetime, date
from pathlib import Path
import sys


# Database file path (placed next to this script)
DB_FILE = Path(__file__).parent / "tracker.db"


def init_db(db_path: Path):
    """Create the `logs` table if it doesn't already exist.

    The table contains columns for date, task description, hours worked,
    percent of an 8-hour day, free-text notes, and a timestamp of creation.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table with helpful columns for tracking work
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_date TEXT NOT NULL,
            task TEXT,
            hours REAL,
            percent REAL,
            notes TEXT,
            created_at TEXT NOT NULL
        )
        """
    )

    conn.commit()
    conn.close()


def save_entry(db_path: Path, entry_date: str, task: str, hours: float, percent: float, notes: str):
    """Insert a new log row and return the row id.

    Parameters are simple Python types so beginners can follow the flow.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO logs (entry_date, task, hours, percent, notes, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (entry_date, task, hours, percent, notes, datetime.utcnow().isoformat()),
    )
    conn.commit()
    rowid = cur.lastrowid
    conn.close()
    return rowid


def prompt_date(prompt: str = "Enter date (YYYY-MM-DD) [default: today]: ") -> str:
    """Ask the user for a date and return an ISO date string.

    If the user presses Enter without typing a date, today's date is used.
    """
    s = input(prompt).strip()
    if not s:
        return date.today().isoformat()
    try:
        # We expect the form YYYY-MM-DD for simplicity
        parsed = datetime.strptime(s, "%Y-%m-%d").date()
        return parsed.isoformat()
    except ValueError:
        print("Invalid date format. Using today's date.")
        return date.today().isoformat()


def prompt_hours_or_percent() -> tuple[float, float]:
    """Prompt the user to provide either hours worked or percent of 8 hours.

    Returns a tuple: (hours, percent_of_day). Both are floats.
    """
    # First, try to get hours directly
    s = input("Hours worked (e.g., 3.5) [leave blank to enter percent instead]: ").strip()
    if s:
        try:
            hours = float(s)
            percent = (hours / 8.0) * 100.0
            return hours, percent
        except ValueError:
            print("Couldn't parse hours. We'll ask for percent next.")

    # If hours were not provided or invalid, ask for percent of an 8-hour day
    while True:
        p = input("Percent of an 8-hour day (0-100): ").strip()
        try:
            percent = float(p)
            hours = (percent / 100.0) * 8.0
            return hours, percent
        except ValueError:
            print("Invalid percent. Try again with a number like 75 or 100.")


def main():
    """Main interactive entry point.

    This function walks a beginner through the prompts, computes any
    derived values, initializes the database, and saves the entry.
    """
    print("Tracker - record a daily work log entry")

    # Ask for the date (default today)
    entry_date = prompt_date()

    # Ask for the task description (short text describing the work)
    task = input("Task description (what did you work on?): ").strip()

    # Get hours and percent (user can enter either)
    hours, percent = prompt_hours_or_percent()

    # Optional free-text notes for anything extra the user wants to store
    notes = input("Optional notes (press Enter to skip): ").strip()

    # Ensure the DB and table exist, then save the row
    init_db(DB_FILE)
    rowid = save_entry(DB_FILE, entry_date, task, hours, percent, notes)

    print(f"\nSaved entry id={rowid} for date {entry_date} into {DB_FILE}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(1)
