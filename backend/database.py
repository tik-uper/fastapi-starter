import sqlite3
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "event.db"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Membuka koneksi ke SQLite dengan row_factory agar hasil query bisa diakses seperti dict."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    """Membuat tabel participants jika belum ada (dengan constraint email UNIQUE)."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS participants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                gender TEXT NOT NULL,
                city TEXT NOT NULL,
                status TEXT NOT NULL,
                source TEXT NOT NULL,
                registered_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
