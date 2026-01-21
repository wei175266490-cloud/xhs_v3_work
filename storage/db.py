import os
import sqlite3
from pathlib import Path
from typing import Optional

DEFAULT_DB = Path(os.getenv("XHS_DB_PATH", ".xhs_note_tool.db")).resolve()


def get_conn(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Get a sqlite connection (thread-safe for Streamlit)."""
    path = (db_path or DEFAULT_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # settings table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )

    # client assets (basic)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS client_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            asset_kind TEXT NOT NULL,      -- image / video
            asset_scope TEXT NOT NULL,     -- basic / note (先用 basic)
            orig_name TEXT NOT NULL,
            file_name TEXT NOT NULL,
            rel_path TEXT NOT NULL,        -- 相对 data 目录的路径
            size_bytes INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY(client_id) REFERENCES clients(id)
        )
        """
    )

    # clients
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            car_model TEXT NOT NULL,
            phone TEXT NOT NULL,
            xhs_id TEXT NOT NULL,
            xhs_name TEXT NOT NULL,
            wechat TEXT,
            xianyu TEXT,
            status TEXT NOT NULL DEFAULT '等待资格',
            task_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            deleted INTEGER NOT NULL DEFAULT 0
        )
        """
    )

    # notes generated
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            note_type TEXT NOT NULL, -- 图文/视频文/图组文
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            summary TEXT NOT NULL,
            media_names TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(client_id) REFERENCES clients(id)
        )
        """
    )

    # client assets (basic)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS client_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            asset_kind TEXT NOT NULL,      -- image / video
            asset_scope TEXT NOT NULL,     -- basic / note (先用 basic)
            orig_name TEXT NOT NULL,
            file_name TEXT NOT NULL,
            rel_path TEXT NOT NULL,        -- 相对 data 目录的路径
            size_bytes INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY(client_id) REFERENCES clients(id)
        )
        """
    )

    conn.commit()
