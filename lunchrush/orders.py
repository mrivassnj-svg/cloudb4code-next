"""Simulated database (Stage 2 storage): order records in local SQLite.

Orders are structured, searchable records — the thing a database is for.
Each row carries customer, items, total, delivery address, timestamp and
status, so the rubric can check queries by time and by customer.
"""

import sqlite3

from . import iam, telemetry

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    customer TEXT NOT NULL,
    items TEXT NOT NULL,
    total REAL NOT NULL,
    address TEXT NOT NULL,
    ts TEXT NOT NULL,
    status TEXT NOT NULL
)
"""


def connect(state):
    state.ensure_dirs()
    conn = sqlite3.connect(state.db_path)
    conn.execute(SCHEMA)
    conn.commit()
    return conn


def insert(state, order):
    """Insert one order dict. Returns the row id."""
    if not iam.allowed(state, "app", "db:write"):
        raise PermissionError("db:write denied for role 'app' by IAM policy")
    with telemetry.timed(state, "db-write", telemetry.RATE_DB_WRITE,
                         detail=f"order for {order['customer']}"):
        conn = connect(state)
        cur = conn.execute(
            "INSERT INTO orders (customer, items, total, address, ts, status)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (order["customer"], order["items"], order["total"],
             order["address"], order["ts"], order["status"]),
        )
        conn.commit()
        row_id = cur.lastrowid
        conn.close()
        return row_id


def query_by_time(state, start_ts, end_ts):
    """All orders with ts in [start_ts, end_ts], oldest first."""
    if not iam.allowed(state, "app", "db:read"):
        raise PermissionError("db:read denied for role 'app' by IAM policy")
    with telemetry.timed(state, "db-query", telemetry.RATE_DB_QUERY,
                         detail=f"ts {start_ts}..{end_ts}"):
        conn = connect(state)
        rows = conn.execute(
            "SELECT id, customer, items, total, address, ts, status FROM orders"
            " WHERE ts >= ? AND ts <= ? ORDER BY ts",
            (start_ts, end_ts),
        ).fetchall()
        conn.close()
        return rows


def query_by_customer(state, customer):
    """All orders for one customer, oldest first."""
    if not iam.allowed(state, "app", "db:read"):
        raise PermissionError("db:read denied for role 'app' by IAM policy")
    with telemetry.timed(state, "db-query", telemetry.RATE_DB_QUERY,
                         detail=f"customer={customer}"):
        conn = connect(state)
        rows = conn.execute(
            "SELECT id, customer, items, total, address, ts, status FROM orders"
            " WHERE customer = ? ORDER BY ts",
            (customer,),
        ).fetchall()
        conn.close()
        return rows


def count(state):
    conn = connect(state)
    n = conn.execute("SELECT count(*) FROM orders").fetchone()[0]
    conn.close()
    return n


def all_rows(state):
    conn = connect(state)
    rows = conn.execute(
        "SELECT id, customer, items, total, address, ts, status FROM orders ORDER BY id"
    ).fetchall()
    conn.close()
    return rows


def delete_all(state):
    conn = connect(state)
    conn.execute("DELETE FROM orders")
    conn.commit()
    conn.close()
