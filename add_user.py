import argparse
import sqlite3
from pathlib import Path

from password_utils import hash_password

DB_PATH = Path("data/app.sqlite3")


def main() -> None:
    parser = argparse.ArgumentParser(description="Add or update a user in SQLite DB")
    parser.add_argument("account", help="Account/login name")
    parser.add_argument("password", help="Plain password to hash with PBKDF2-SHA256")
    args = parser.parse_args()

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
            """
        )
        password_hash = hash_password(args.password)
        conn.execute(
            """
            INSERT INTO users (account, password_hash)
            VALUES (?, ?)
            ON CONFLICT(account) DO UPDATE SET password_hash=excluded.password_hash
            """,
            (args.account, password_hash),
        )
        conn.commit()
    finally:
        conn.close()

    print(f"User '{args.account}' saved with hashed password.")


if __name__ == "__main__":
    main()
