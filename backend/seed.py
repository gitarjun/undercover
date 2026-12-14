"""Rebuild the UnderCover SQLite database from seed data."""

from backend.database import database_path, seed_database


def main() -> None:
    """Seed the configured database and report the record counts."""
    claims, policies, customers, handlers = seed_database()
    print(
        f"Seeded {claims} claims, {policies} policies, {customers} customers "
        f"and {handlers} handlers into {database_path()}"
    )


if __name__ == "__main__":
    main()
