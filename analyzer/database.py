"""
Saves scenarios to a small SQLite database so you can compare runs later.

SQLite is a full SQL database stored in a single file (scenarios.db).
No server to install; it ships with Python.
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "scenarios.db"


def _connect(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS scenarios (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            saved_at        TEXT    NOT NULL,
            name            TEXT    NOT NULL,
            years           INTEGER NOT NULL,
            expected_return REAL    NOT NULL,
            volatility      REAL    NOT NULL,
            investment      REAL    NOT NULL,
            product_params  TEXT    NOT NULL,   -- caps, buffers, etc. stored as JSON
            best_median     TEXT    NOT NULL    -- product with the highest median return
        )
        """
    )
    return conn


def save_scenario(name, years, expected_return, volatility, investment,
                  product_params, best_median, db_path=DB_PATH):
    """Insert one scenario. Uses ? placeholders, which prevents SQL injection."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO scenarios
                (saved_at, name, years, expected_return, volatility,
                 investment, product_params, best_median)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (datetime.now().isoformat(timespec="seconds"), name, years,
             expected_return, volatility, investment,
             json.dumps(product_params), best_median),
        )


def load_scenarios(db_path=DB_PATH) -> pd.DataFrame:
    """Read every saved scenario, newest first."""
    with _connect(db_path) as conn:
        return pd.read_sql_query(
            """
            SELECT id, saved_at, name, years, expected_return, volatility,
                   investment, best_median
            FROM scenarios
            ORDER BY id DESC
            """,
            conn,
        )
