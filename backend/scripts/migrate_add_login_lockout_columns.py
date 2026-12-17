"""One-off migration: adds the brute-force lockout columns to the existing `users`
table. Base.metadata.create_all() only creates missing tables — it never alters
an existing one — so this needs to run once, by hand, after pulling this change.

Safe to re-run: each ALTER is guarded so an already-applied column is skipped.
"""
from sqlalchemy import text
from app.database import engine

STATEMENTS = [
    "ALTER TABLE users ADD COLUMN failed_login_attempts INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN locked_until DATETIME NULL",
]

def column_exists(conn, table: str, column: str) -> bool:
    row = conn.execute(text(
        "SELECT COUNT(*) FROM information_schema.columns "
        "WHERE table_schema = DATABASE() AND table_name = :table AND column_name = :column"
    ), {"table": table, "column": column}).scalar()
    return bool(row)

def main():
    with engine.begin() as conn:
        if not column_exists(conn, "users", "failed_login_attempts"):
            conn.execute(text(STATEMENTS[0]))
            print("Added users.failed_login_attempts")
        else:
            print("users.failed_login_attempts already exists — skipped")

        if not column_exists(conn, "users", "locked_until"):
            conn.execute(text(STATEMENTS[1]))
            print("Added users.locked_until")
        else:
            print("users.locked_until already exists — skipped")

if __name__ == "__main__":
    main()
