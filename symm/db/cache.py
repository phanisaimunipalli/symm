import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import dataclass

DB_PATH = Path.home() / ".symm" / "cache.db"


@dataclass
class APISignature:
    library: str
    call: str               # e.g. "openai.ChatCompletion.create"
    status: str             # "active" | "deprecated" | "removed"
    replacement: str | None
    since_version: str | None
    source_url: str | None


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    _init(conn)
    return conn


def _init(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS api_signatures (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            library     TEXT NOT NULL,
            call        TEXT NOT NULL,
            status      TEXT NOT NULL,
            replacement TEXT,
            since_version TEXT,
            source_url  TEXT,
            cached_at   TEXT NOT NULL,
            UNIQUE(library, call)
        );

        CREATE TABLE IF NOT EXISTS library_meta (
            library         TEXT PRIMARY KEY,
            latest_version  TEXT,
            last_checked    TEXT NOT NULL
        );
    """)
    conn.commit()


def upsert_signature(conn: sqlite3.Connection, sig: APISignature) -> None:
    now = datetime.now(timezone.utc).isoformat()
    conn.execute("""
        INSERT INTO api_signatures (library, call, status, replacement, since_version, source_url, cached_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(library, call) DO UPDATE SET
            status        = excluded.status,
            replacement   = excluded.replacement,
            since_version = excluded.since_version,
            source_url    = excluded.source_url,
            cached_at     = excluded.cached_at
    """, (sig.library, sig.call, sig.status, sig.replacement, sig.since_version, sig.source_url, now))
    conn.commit()


def get_signatures(conn: sqlite3.Connection, library: str) -> list[APISignature]:
    rows = conn.execute(
        "SELECT * FROM api_signatures WHERE library = ?", (library,)
    ).fetchall()
    return [
        APISignature(
            library=r["library"],
            call=r["call"],
            status=r["status"],
            replacement=r["replacement"],
            since_version=r["since_version"],
            source_url=r["source_url"],
        )
        for r in rows
    ]


def upsert_library_meta(conn: sqlite3.Connection, library: str, latest_version: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    conn.execute("""
        INSERT INTO library_meta (library, latest_version, last_checked)
        VALUES (?, ?, ?)
        ON CONFLICT(library) DO UPDATE SET
            latest_version = excluded.latest_version,
            last_checked   = excluded.last_checked
    """, (library, latest_version, now))
    conn.commit()


def get_all_library_meta(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM library_meta ORDER BY library").fetchall()
    return [dict(r) for r in rows]


def get_library_meta(conn: sqlite3.Connection, library: str) -> dict | None:
    row = conn.execute(
        "SELECT * FROM library_meta WHERE library = ?", (library,)
    ).fetchone()
    return dict(row) if row else None
