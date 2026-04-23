import sqlite3
from pathlib import Path

from password_utils import hash_password

DB_PATH = Path("data/app.sqlite3")


def _table_has_column(conn: sqlite3.Connection, table: str, column: str) -> bool:
    cursor = conn.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row is not None


def _create_users_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
        """
    )


def _migrate_users_table(conn: sqlite3.Connection) -> None:
    has_password = _table_has_column(conn, "users", "password")
    has_account = _table_has_column(conn, "users", "account")
    has_password_hash = _table_has_column(conn, "users", "password_hash")
    has_id = _table_has_column(conn, "users", "id")

    # Already in target format.
    if has_id and has_account and has_password_hash and not has_password:
        return

    if not has_account:
        raise RuntimeError("Unsupported users table schema: missing 'account' column")

    rows: list[tuple[str, str]]
    if has_password_hash and not has_password:
        rows = conn.execute("SELECT account, password_hash FROM users").fetchall()
    elif has_password:
        legacy_rows = conn.execute("SELECT account, password FROM users").fetchall()
        rows = [(account, hash_password(password)) for account, password in legacy_rows]
    else:
        raise RuntimeError(
            "Unsupported users table schema: expected password_hash or password column"
        )

    conn.execute("ALTER TABLE users RENAME TO users_old")
    _create_users_table(conn)
    conn.executemany(
        "INSERT INTO users (account, password_hash) VALUES (?, ?)",
        rows,
    )
    conn.execute("DROP TABLE users_old")


def _ensure_users_schema(conn: sqlite3.Connection) -> None:
    if not _table_exists(conn, "users"):
        _create_users_table(conn)
        return

    _migrate_users_table(conn)


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        _ensure_users_schema(conn)
        conn.commit()
    finally:
        conn.close()

    print(f"SQLite DB initialized: {DB_PATH.resolve()}")


if __name__ == "__main__":
    main()
