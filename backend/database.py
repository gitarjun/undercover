"""SQLite persistence for the UnderCover backend."""

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"


def database_path() -> Path:
    """Return the configured SQLite database path."""
    return Path(os.getenv("UNDERCOVER_DB", ROOT / "undercover.db"))


def connect() -> sqlite3.Connection:
    """Open a configured SQLite connection."""
    connection = sqlite3.connect(database_path())
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_schema(connection: sqlite3.Connection) -> None:
    """Create the pilot database schema."""
    connection.executescript(
        """
        CREATE TABLE settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE customers (
            customer_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            previous_claims TEXT NOT NULL
        );

        CREATE TABLE policies (
            policy_id TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL REFERENCES customers(customer_id),
            plan TEXT NOT NULL,
            add_ons TEXT NOT NULL,
            purchased_on TEXT NOT NULL,
            sold_through TEXT NOT NULL,
            trip TEXT NOT NULL,
            travelers TEXT NOT NULL,
            status TEXT NOT NULL
        );

        CREATE TABLE handlers (
            handler_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            email TEXT NOT NULL,
            can_approve_over_limit INTEGER NOT NULL
        );

        CREATE TABLE claims (
            claim_id TEXT PRIMARY KEY,
            policy_id TEXT NOT NULL REFERENCES policies(policy_id),
            customer_id TEXT NOT NULL REFERENCES customers(customer_id),
            claim_type TEXT NOT NULL,
            submitted_on TEXT NOT NULL,
            incident_date TEXT NOT NULL,
            incident_location TEXT NOT NULL,
            summary TEXT NOT NULL,
            story TEXT NOT NULL,
            items TEXT NOT NULL,
            amount_claimed REAL NOT NULL,
            documents TEXT NOT NULL,
            status TEXT NOT NULL,
            thread_id TEXT
        );

        CREATE TABLE decisions (
            claim_id TEXT PRIMARY KEY REFERENCES claims(claim_id),
            decision TEXT NOT NULL,
            payout REAL NOT NULL,
            section TEXT NOT NULL,
            reason TEXT NOT NULL,
            decided_at TEXT NOT NULL
        );

        CREATE TABLE payments (
            claim_id TEXT PRIMARY KEY REFERENCES claims(claim_id),
            amount REAL NOT NULL,
            paid_at TEXT NOT NULL,
            signed_off_by TEXT REFERENCES handlers(handler_id),
            signed_off_at TEXT
        );

        CREATE TABLE steps (
            step_id INTEGER PRIMARY KEY AUTOINCREMENT,
            claim_id TEXT NOT NULL REFERENCES claims(claim_id),
            kind TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )


def load_json(name: str) -> Any:
    """Load one JSON seed file."""
    with (DATA_DIR / name).open(encoding="utf-8") as file:
        return json.load(file)


def seed_database() -> tuple[int, int, int, int]:
    """Rebuild and seed the configured database."""
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)

    company: dict[str, Any] = load_json("company.json")
    customers: list[dict[str, Any]] = load_json("customers.json")
    policies: list[dict[str, Any]] = load_json("policies.json")
    handlers: list[dict[str, Any]] = load_json("handlers.json")
    claims: list[dict[str, Any]] = load_json("claims.json")

    with connect() as connection:
        create_schema(connection)
        connection.executemany(
            "INSERT INTO settings (key, value) VALUES (?, ?)",
            [(key, json.dumps(value)) for key, value in company.items()],
        )
        connection.executemany(
            """
            INSERT INTO customers (customer_id, name, previous_claims)
            VALUES (:customer_id, :name, :previous_claims)
            """,
            [
                {
                    "customer_id": customer["customer_id"],
                    "name": customer["name"],
                    "previous_claims": json.dumps(customer["previous_claims"]),
                }
                for customer in customers
            ],
        )
        connection.executemany(
            """
            INSERT INTO policies (
                policy_id, customer_id, plan, add_ons, purchased_on,
                sold_through, trip, travelers, status
            ) VALUES (
                :policy_id, :customer_id, :plan, :add_ons, :purchased_on,
                :sold_through, :trip, :travelers, :status
            )
            """,
            [
                {
                    **policy,
                    "add_ons": json.dumps(policy["add_ons"]),
                    "trip": json.dumps(policy["trip"]),
                    "travelers": json.dumps(policy["travelers"]),
                }
                for policy in policies
            ],
        )
        connection.executemany(
            """
            INSERT INTO handlers (
                handler_id, name, role, email, can_approve_over_limit
            ) VALUES (
                :handler_id, :name, :role, :email, :can_approve_over_limit
            )
            """,
            [
                {
                    **handler,
                    "can_approve_over_limit": int(handler["can_approve_over_limit"]),
                }
                for handler in handlers
            ],
        )
        connection.executemany(
            """
            INSERT INTO claims (
                claim_id, policy_id, customer_id, claim_type, submitted_on,
                incident_date, incident_location, summary, story, items,
                amount_claimed, documents, status
            ) VALUES (
                :claim_id, :policy_id, :customer_id, :claim_type, :submitted_on,
                :incident_date, :incident_location, :summary, :story, :items,
                :amount_claimed, :documents, 'waiting'
            )
            """,
            [
                {
                    **claim,
                    "items": json.dumps(claim["items"]),
                    "documents": json.dumps(claim["documents"]),
                }
                for claim in claims
            ],
        )

    return len(claims), len(policies), len(customers), len(handlers)


def ensure_database() -> None:
    """Create and seed the database when it is missing."""
    if not database_path().exists():
        seed_database()


def decode_json(row: sqlite3.Row, *fields: str) -> dict[str, Any]:
    """Convert a row to a dictionary and decode selected JSON fields."""
    result = dict(row)
    for field in fields:
        result[field] = json.loads(result[field])
    return result
