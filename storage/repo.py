import json
import os
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Optional,Tuple
from storage.paths import ensure_client_dirs,basic_asset_dir, client_root_dir, BASE_DATA_DIR

from .db import get_conn, init_db

# ----------------------------
# 基础：时间、DB、迁移
# ----------------------------

def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()

def _has_table(conn, table: str) -> bool:
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
    return cur.fetchone() is not None


# ---------- db / migrate ----------

def _has_column(conn, table: str, col: str) -> bool:
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table})")
    cols = [r[1] for r in cur.fetchall()]
    return col in cols


def migrate_db(conn):
    """SQLite 轻量迁移：缺什么列就补什么列（只加列，不破坏数据）。"""
    cur = conn.cursor()

    add_cols = [
        ("car_model_custom", "TEXT"),
        ("region_province", "TEXT"),
        ("region_city", "TEXT"),
        ("fans_count", "INTEGER DEFAULT 0"),
        ("stage_status", "TEXT DEFAULT '等待资格'"),

        ("target_total", "INTEGER DEFAULT 0"),
        ("target_reach", "INTEGER DEFAULT 0"),
        ("target_promote", "INTEGER DEFAULT 0"),
        ("use_global_target_total", "INTEGER DEFAULT 0"),
        ("use_global_target_reach", "INTEGER DEFAULT 0"),
        ("use_global_target_promote", "INTEGER DEFAULT 0"),

        ("submit_total", "INTEGER DEFAULT 0"),
        ("submit_week", "INTEGER DEFAULT 0"),
        ("submit_today", "INTEGER DEFAULT 0"),

        ("renew_days_left", "INTEGER DEFAULT 0"),

        ("image_assets_count", "INTEGER DEFAULT 0"),
        ("video_assets_count", "INTEGER DEFAULT 0"),
    ]

    # ✅ 新增：基础素材表（文件）
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS client_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            bucket TEXT NOT NULL DEFAULT 'base',
            asset_type TEXT NOT NULL,            -- image / video
            filename TEXT NOT NULL,              -- 原文件名
            stored_path TEXT NOT NULL,           -- 磁盘相对路径
            size INTEGER NOT NULL DEFAULT 0,
            mime TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(client_id) REFERENCES clients(id)
        )
        """
    )

    cur.execute("CREATE INDEX IF NOT EXISTS idx_client_assets_client_id ON client_assets(client_id)")

    # ✅ 新增：笔记素材表（内容）
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS client_note_materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            note_type TEXT NOT NULL,             -- 图文 / 图组文 / 视频文
            title TEXT,
            content TEXT NOT NULL,
            summary TEXT,
            media_refs TEXT,                     -- JSON string
            source TEXT NOT NULL DEFAULT 'generator',   -- generator / manual
            created_at TEXT NOT NULL,
            FOREIGN KEY(client_id) REFERENCES clients(id)
        )
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_note_materials_client_id ON client_note_materials(client_id)")

    for col, ddl in add_cols:
        if not _has_column(conn, "clients", col):
            cur.execute(f"ALTER TABLE clients ADD COLUMN {col} {ddl}")

    conn.commit()


def ensure_db():
    conn = get_conn()
    init_db(conn)
    migrate_db(conn)  # ✅ 自动补列
    return conn

# ----------------------------
# 文件存储：客户素材空间
# ----------------------------

STORAGE_ROOT = Path(os.getenv("XHS_STORAGE_DIR", "storage_data")).resolve()

def _client_root(client_id: int) -> Path:
    # 用 id 做主目录，避免重名/改名
    return STORAGE_ROOT / "clients" / f"{client_id:06d}"

def ensure_client_dirs(client_id: int) -> Dict[str, str]:
    """
    创建客户素材空间（幂等）。
    结构：
      storage_data/clients/{id}/base/images
      storage_data/clients/{id}/base/videos
      storage_data/clients/{id}/notes   (预留)
    """
    base_images = _client_root(client_id) / "base" / "images"
    base_videos = _client_root(client_id) / "base" / "videos"
    notes_images = _client_root(client_id) / "notes" / "images"
    notes_videos = _client_root(client_id) / "notes" / "videos"

    base_images.mkdir(parents=True, exist_ok=True)
    base_videos.mkdir(parents=True, exist_ok=True)
    notes_images.mkdir(parents=True, exist_ok=True)
    notes_videos.mkdir(parents=True, exist_ok=True)

    return {
        "base_images": str(base_images),
        "base_videos": str(base_videos),
        "notes_images": str(notes_images),
        "notes_videos": str(notes_videos),
    }

def _safe_filename(name: str) -> str:
    # 简单安全化：去掉路径分隔符
    return name.replace("\\", "_").replace("/", "_")



# ---------- settings ----------

def get_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key=?", (key,))
    row = cur.fetchone()
    return row[0] if row else default


def set_setting(key: str, value: str) -> None:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, value),
    )
    conn.commit()


def get_json_setting(key: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    val = get_setting(key)
    if not val:
        return default or {}
    try:
        return json.loads(val)
    except Exception:
        return default or {}


def set_json_setting(key: str, obj: Dict[str, Any]) -> None:
    set_setting(key, json.dumps(obj, ensure_ascii=False))


# ---------- clients ----------
def list_clients(include_deleted: bool = False) -> List[Dict[str, Any]]:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM clients ORDER BY created_at DESC")
    rows = cur.fetchall()
    return [dict(r) for r in rows]

# def list_clients(include_deleted: bool = False) -> List[Dict[str, Any]]:
#     conn = ensure_db()
#     cur = conn.cursor()
#     if include_deleted:
#         cur.execute("SELECT * FROM clients ORDER BY created_at DESC")
#     else:
#         cur.execute("SELECT * FROM clients WHERE deleted=0 ORDER BY created_at DESC")
#     rows = cur.fetchall()
#     return [dict(r) for r in rows]




def get_client(client_id: int) -> Optional[Dict[str, Any]]:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM clients WHERE id=?", (client_id,))
    r = cur.fetchone()
    return dict(r) if r else None

# ----------------------------
# clients：在“创建客户”时自动建目录（包含 Excel 导入）
# ----------------------------
def upsert_client(data: Dict[str, Any], client_id: Optional[int] = None) -> int:
    conn = ensure_db()
    cur = conn.cursor()
    ts = now_iso()

    def i(v, d=0):
        try:
            return int(v)
        except Exception:
            return d

    def b(v) -> int:
        return 1 if bool(v) else 0

    # 兼容：如果没填 stage_status，则用旧 status
    stage_status = data.get("stage_status") or data.get("status") or "等待资格"

    # 兼容：素材计数新旧字段
    image_assets_count = i(data.get("image_assets_count"), i(data.get("img_assets_count"), 0))
    video_assets_count = i(data.get("video_assets_count"), i(data.get("video_assets_count"), 0))

    if client_id is None:
        cur.execute(
            """
            INSERT INTO clients(
              name,car_model,car_model_custom,
              region_province,region_city,
              phone,xhs_id,xhs_name,wechat,xianyu,
              stage_status,fans_count,
              target_total,target_reach,target_promote,
              use_global_target_total,use_global_target_reach,use_global_target_promote,
              submit_total,submit_week,submit_today,
              renew_days_left,
              image_assets_count,video_assets_count,
              status,task_count,
              created_at,updated_at,deleted
            )
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0)
            """,
            (
                data["name"],
                data["car_model"],
                data.get("car_model_custom"),

                data.get("region_province"),
                data.get("region_city"),

                data["phone"],
                data["xhs_id"],
                data["xhs_name"],
                data.get("wechat"),
                data.get("xianyu"),

                stage_status,
                i(data.get("fans_count"), 0),

                i(data.get("target_total"), 0),
                i(data.get("target_reach"), 0),
                i(data.get("target_promote"), 0),

                b(data.get("use_global_target_total")),
                b(data.get("use_global_target_reach")),
                b(data.get("use_global_target_promote")),

                i(data.get("submit_total"), 0),
                i(data.get("submit_week"), 0),
                i(data.get("submit_today"), 0),

                i(data.get("renew_days_left"), 0),

                image_assets_count,
                video_assets_count,

                # 兼容旧字段（保留）
                data.get("status", "等待资格"),
                i(data.get("task_count"), 0),

                ts,
                ts,
            ),
        )
        conn.commit()
        # return int(cur.lastrowid)

        new_id = int(cur.lastrowid)

        # ✅ 关键：创建素材空间（Excel 导入也走 upsert_client，所以也会建）
        ensure_client_dirs(new_id)
        return new_id



    cur.execute(
        """
        UPDATE clients SET
          name=?, car_model=?, car_model_custom=?,
          region_province=?, region_city=?,
          phone=?, xhs_id=?, xhs_name=?, wechat=?, xianyu=?,
          stage_status=?, fans_count=?,
          target_total=?, target_reach=?, target_promote=?,
          use_global_target_total=?, use_global_target_reach=?, use_global_target_promote=?,
          submit_total=?, submit_week=?, submit_today=?,
          renew_days_left=?,
          image_assets_count=?, video_assets_count=?,
          status=?, task_count=?,
          updated_at=?
        WHERE id=?
        """,
        (
            data["name"],
            data["car_model"],
            data.get("car_model_custom"),

            data.get("region_province"),
            data.get("region_city"),

            data["phone"],
            data["xhs_id"],
            data["xhs_name"],
            data.get("wechat"),
            data.get("xianyu"),

            stage_status,
            i(data.get("fans_count"), 0),

            i(data.get("target_total"), 0),
            i(data.get("target_reach"), 0),
            i(data.get("target_promote"), 0),

            b(data.get("use_global_target_total")),
            b(data.get("use_global_target_reach")),
            b(data.get("use_global_target_promote")),

            i(data.get("submit_total"), 0),
            i(data.get("submit_week"), 0),
            i(data.get("submit_today"), 0),

            i(data.get("renew_days_left"), 0),

            image_assets_count,
            video_assets_count,

            data.get("status", "等待资格"),
            i(data.get("task_count"), 0),

            ts,
            client_id,
        ),
    )
    conn.commit()
    return client_id


def hard_delete_client(client_id: int) -> None:
    conn = ensure_db()
    cur = conn.cursor()
    # 建议：同时把该客户的 notes 一起删掉，避免“孤儿数据”
    cur.execute("DELETE FROM notes WHERE client_id=?", (client_id,))
    cur.execute("DELETE FROM clients WHERE id=?", (client_id,))
    conn.commit()

def restore_client(client_id: int) -> None:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("UPDATE clients SET deleted=0, updated_at=? WHERE id=?", (now_iso(), client_id))
    conn.commit()

def exists_client(phone: str, xhs_id: str) -> bool:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM clients WHERE deleted=0 AND (phone=? OR xhs_id=?) LIMIT 1",
        (phone, xhs_id),
    )
    return cur.fetchone() is not None

# ---------- notes ----------

def count_notes_by_type(client_id: int) -> Dict[str, int]:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT note_type, COUNT(1) as cnt FROM notes WHERE client_id=? GROUP BY note_type",
        (client_id,),
    )
    mp = {r[0]: int(r[1]) for r in cur.fetchall()}

    # note_type: 图文 / 视频文 / 图组文
    return {
        "image": mp.get("图文", 0),
        "image_group": mp.get("图组文", 0),
        "video": mp.get("视频文", 0),
    }


def add_note(note: Dict[str, Any]) -> int:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO notes(client_id,note_type,title,content,summary,media_names,created_at)
        VALUES(?,?,?,?,?,?,?)
        """,
        (
            note.get("client_id"),
            note["note_type"],
            note["title"],
            note["content"],
            note["summary"],
            note["media_names"],
            note.get("created_at", now_iso()),
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_notes(client_id: Optional[int] = None) -> List[Dict[str, Any]]:
    conn = ensure_db()
    cur = conn.cursor()
    if client_id is None:
        cur.execute("SELECT * FROM notes ORDER BY created_at DESC")
    else:
        cur.execute("SELECT * FROM notes WHERE client_id=? ORDER BY created_at DESC", (client_id,))
    return [dict(r) for r in cur.fetchall()]



def delete_clients_by_ids(ids: List[int]) -> int:
    if not ids:
        return 0
    conn = ensure_db()
    cur = conn.cursor()

    placeholders = ",".join(["?"] * len(ids))

    # 先删 notes（避免孤儿数据）
    cur.execute(f"DELETE FROM notes WHERE client_id IN ({placeholders})", ids)

    # 再删 clients
    cur.execute(f"DELETE FROM clients WHERE id IN ({placeholders})", ids)

    deleted = cur.rowcount or 0
    conn.commit()
    return deleted

def get_clients_by_ids(ids: List[int]) -> List[Dict[str, Any]]:
    if not ids:
        return []
    conn = ensure_db()
    cur = conn.cursor()
    placeholders = ",".join(["?"] * len(ids))
    sql = f"SELECT * FROM clients WHERE id IN ({placeholders}) ORDER BY created_at DESC"
    cur.execute(sql, ids)
    rows = cur.fetchall()
    return [dict(r) for r in rows]

# ----------------------------
# 基础素材（文件）repo
# ----------------------------

def add_client_asset(client_id: int, asset_type: str, filename: str, stored_path: str, size: int = 0, mime: Optional[str] = None) -> int:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO client_assets(client_id,bucket,asset_type,filename,stored_path,size,mime,created_at)
        VALUES(?,?,?,?,?,?,?,?)
        """,
        (client_id, "base", asset_type, filename, stored_path, int(size or 0), mime, now_iso()),
    )
    conn.commit()
    return int(cur.lastrowid)

def list_client_assets(client_id: int, asset_type: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = ensure_db()
    cur = conn.cursor()
    if asset_type:
        cur.execute(
            "SELECT * FROM client_assets WHERE client_id=? AND asset_type=? ORDER BY id DESC",
            (client_id, asset_type),
        )
    else:
        cur.execute("SELECT * FROM client_assets WHERE client_id=? ORDER BY id DESC", (client_id,))
    return [dict(r) for r in cur.fetchall()]

def get_asset(asset_id: int) -> Optional[Dict[str, Any]]:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM client_assets WHERE id=?", (asset_id,))
    r = cur.fetchone()
    return dict(r) if r else None

def delete_asset(asset_id: int) -> bool:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM client_assets WHERE id=?", (asset_id,))
    ok = (cur.rowcount or 0) > 0
    conn.commit()
    return ok


# ----------------------------
# 笔记素材（内容）repo
# ----------------------------

def add_note_material(
    client_id: int,
    note_type: str,
    content: str,
    title: Optional[str] = None,
    summary: Optional[str] = None,
    media_refs: Optional[Dict[str, Any]] = None,
    source: str = "generator",
) -> int:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO client_note_materials(client_id,note_type,title,content,summary,media_refs,source,created_at)
        VALUES(?,?,?,?,?,?,?,?)
        """,
        (
            client_id,
            note_type,
            title,
            content,
            summary,
            json.dumps(media_refs or {}, ensure_ascii=False),
            source,
            now_iso(),
        ),
    )
    conn.commit()
    return int(cur.lastrowid)

def list_note_materials(client_id: int, note_type: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = ensure_db()
    cur = conn.cursor()
    if note_type:
        cur.execute(
            "SELECT * FROM client_note_materials WHERE client_id=? AND note_type=? ORDER BY id DESC",
            (client_id, note_type),
        )
    else:
        cur.execute("SELECT * FROM client_note_materials WHERE client_id=? ORDER BY id DESC", (client_id,))
    items = [dict(r) for r in cur.fetchall()]
    # 把 media_refs JSON 解开（前端更好用）
    for it in items:
        try:
            it["media_refs"] = json.loads(it.get("media_refs") or "{}")
        except Exception:
            it["media_refs"] = {}
    return items

def delete_note_material(material_id: int) -> bool:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM client_note_materials WHERE id=?", (material_id,))
    ok = (cur.rowcount or 0) > 0
    conn.commit()
    return ok

def add_basic_asset_record(
    client_id: int,
    asset_kind: str,       # image/video
    orig_name: str,
    file_name: str,
    rel_path: str,
    size_bytes: int,
) -> int:
    conn = ensure_db()
    cur = conn.cursor()
    ts = now_iso()
    cur.execute(
        """
        INSERT INTO client_assets(
            client_id, asset_kind, asset_scope,
            orig_name, file_name, rel_path, size_bytes, created_at
        )
        VALUES(?,?,?,?,?,?,?,?)
        """,
        (client_id, asset_kind, "basic", orig_name, file_name, rel_path, int(size_bytes or 0), ts),
    )
    conn.commit()
    return int(cur.lastrowid)

def list_basic_assets(client_id: int) -> List[Dict[str, Any]]:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT * FROM client_assets
        WHERE client_id=? AND asset_scope='basic'
        ORDER BY created_at DESC
        """,
        (client_id,),
    )
    return [dict(r) for r in cur.fetchall()]

def get_asset(asset_id: int) -> Optional[Dict[str, Any]]:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM client_assets WHERE id=?", (asset_id,))
    r = cur.fetchone()
    return dict(r) if r else None

def delete_asset(asset_id: int) -> bool:
    """
    删除：先删文件，再删记录
    """
    it = get_asset(asset_id)
    if not it:
        return False

    # 文件路径：BASE_DATA_DIR / rel_path
    rel_path = it.get("rel_path") or ""
    abs_path = (BASE_DATA_DIR / rel_path).resolve()

    # 安全保护：必须在 BASE_DATA_DIR 内
    try:
        abs_path.relative_to(BASE_DATA_DIR)
    except Exception:
        # 非法路径，不删
        return False

    # 删文件
    if abs_path.exists() and abs_path.is_file():
        try:
            abs_path.unlink()
        except Exception:
            pass

    # 删记录
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM client_assets WHERE id=?", (asset_id,))
    conn.commit()
    return True

def get_basic_asset(asset_id: int) -> Optional[dict]:
    conn = ensure_db()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM client_assets WHERE id=?", (asset_id,)).fetchone()
    return dict(row) if row else None

def delete_basic_asset(asset_id: int) -> bool:
    conn = ensure_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM client_assets WHERE id=?", (asset_id,))
    conn.commit()
    return cur.rowcount > 0

