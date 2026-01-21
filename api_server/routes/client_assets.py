from __future__ import annotations

from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, File, HTTPException, UploadFile, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from storage import repo
import os

import mimetypes
import os
import re
import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from storage import repo
from storage.paths import ensure_client_dirs, basic_asset_dir, BASE_DATA_DIR

router = APIRouter(prefix="/clients", tags=["client_assets"])
BASE_DATA_DIR = Path(BASE_DATA_DIR).resolve()  # ✅强制绝对路径
class AssetOut(BaseModel):
    id: int
    client_id: int
    bucket: str
    asset_type: str
    filename: str
    stored_path: str
    size: int
    mime: Optional[str] = None
    created_at: str

def _guess_asset_type(file: UploadFile) -> str:
    ct = (file.content_type or "").lower()
    name = (file.filename or "").lower()
    if ct.startswith("image/") or name.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")):
        return "image"
    return "video"

@router.post("/{client_id}/assets/upload")
async def upload_assets(
    client_id: int,
    files: List[UploadFile] = File(...),
):
    # 确认 client 存在
    c = repo.get_client(client_id)
    if not c:
        raise HTTPException(status_code=404, detail="client not found")

    # 确保目录存在（幂等）
    dirs = repo.ensure_client_dirs(client_id)

    created_ids = []
    for f in files:
        if not f.filename:
            continue

        asset_type = _guess_asset_type(f)
        target_dir = Path(dirs["base_images"] if asset_type == "image" else dirs["base_videos"])
        safe_name = f.filename.replace("\\", "_").replace("/", "_")

        # 防止重名覆盖：加一个前缀
        # 你也可以改成 uuid，这里用简单 id 时间戳
        stored_name = f"{repo.now_iso().replace(':','-')}_{safe_name}"
        abs_path = target_dir / stored_name

        data = await f.read()
        abs_path.write_bytes(data)

        rel_path = str(abs_path.relative_to(repo.STORAGE_ROOT))

        asset_id = repo.add_client_asset(
            client_id=client_id,
            asset_type=asset_type,
            filename=safe_name,
            stored_path=rel_path,
            size=len(data),
            mime=f.content_type,
        )
        created_ids.append(asset_id)

    return {"created": len(created_ids), "asset_ids": created_ids}

@router.get("/{client_id}/assets", response_model=List[AssetOut])
def list_assets(
    client_id: int,
    asset_type: Optional[str] = Query(default=None, description="image|video"),
):
    c = repo.get_client(client_id)
    if not c:
        raise HTTPException(status_code=404, detail="client not found")

    items = repo.list_client_assets(client_id, asset_type=asset_type)
    return [AssetOut(**it) for it in items]

@router.get("/assets/{asset_id}/download")
def download_asset(asset_id: int):
    it = repo.get_asset(asset_id)
    if not it:
        raise HTTPException(status_code=404, detail="asset not found")

    abs_path = repo.STORAGE_ROOT / it["stored_path"]
    if not abs_path.exists():
        raise HTTPException(status_code=404, detail="file missing on disk")

    return FileResponse(
        path=str(abs_path),
        filename=it["filename"],
        media_type=it.get("mime") or "application/octet-stream",
    )

@router.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):
    it = repo.get_asset(asset_id)
    if not it:
        raise HTTPException(status_code=404, detail="asset not found")

    # 先删磁盘
    abs_path = repo.STORAGE_ROOT / it["stored_path"]
    try:
        if abs_path.exists():
            abs_path.unlink()
    except Exception:
        # 磁盘删失败不阻断 DB 删除（你也可以选择阻断）
        pass

    ok = repo.delete_asset(asset_id)
    return {"ok": ok}

def _safe_filename(name: str) -> str:
    # 简单清理：去掉路径符号/特殊字符
    name = name.strip().replace("\\", "_").replace("/", "_")
    name = re.sub(r"[^\w\-.()\u4e00-\u9fff]+", "_", name)
    return name[:180] if len(name) > 180 else name

def _guess_kind(file: UploadFile) -> str:
    ct = (file.content_type or "").lower()
    if ct.startswith("video/"):
        return "video"
    if ct.startswith("image/"):
        return "image"
    # 兜底：按后缀
    ext = (Path(file.filename or "").suffix or "").lower()
    if ext in [".mp4", ".mov", ".avi", ".mkv", ".webm"]:
        return "video"
    return "image"

@router.post("/{client_id}/assets/basic/upload")
async def upload_basic_assets(client_id: int, files: List[UploadFile] = File(...)):
    # client 是否存在
    c = repo.get_client(client_id)
    if not c:
        raise HTTPException(status_code=404, detail="client not found")

    ensure_client_dirs(client_id)

    created_ids = []
    saved = 0

    for f in files:
        if not f.filename:
            continue

        kind = _guess_kind(f)
        out_dir = basic_asset_dir(client_id, kind)
        out_dir.mkdir(parents=True, exist_ok=True)

        orig = _safe_filename(f.filename)
        ext = Path(orig).suffix.lower()
        if not ext:
            # content-type 推断一下
            guess_ext = mimetypes.guess_extension(f.content_type or "") or ""
            ext = guess_ext if guess_ext else ""

        # 生成唯一文件名，避免覆盖
        file_name = f"{uuid.uuid4().hex}{ext}"
        abs_path = (out_dir / file_name).resolve()

        # 保存
        data = await f.read()
        abs_path.write_bytes(data)

        # 计算 rel_path（相对 BASE_DATA_DIR）
        rel_path = abs_path.relative_to(BASE_DATA_DIR).as_posix()

        asset_id = repo.add_basic_asset_record(
            client_id=client_id,
            asset_kind=kind,
            orig_name=orig,
            file_name=file_name,
            rel_path=rel_path,
            size_bytes=len(data),
        )

        created_ids.append(asset_id)
        saved += 1

    return {"ok": True, "saved": saved, "asset_ids": created_ids}

@router.get("/{client_id}/assets/basic")
def list_basic_assets(client_id: int):
    c = repo.get_client(client_id)
    if not c:
        raise HTTPException(status_code=404, detail="client not found")

    items = repo.list_basic_assets(client_id)

    # 给前端一个可用的 url（用静态目录方式时）
    # 你如果不用静态，这里可以换成 download 路由
    for it in items:
        it["url"] = f"/api/clients/assets/file/{it['id']}"  # ✅关键修复
    return {"items": items}

@router.delete("/{client_id}/assets/basic/{asset_id}")
def delete_basic_asset(client_id: int, asset_id: int):
    c = repo.get_client(client_id)
    if not c:
        raise HTTPException(status_code=404, detail="client not found")

    it = repo.get_basic_asset(asset_id)  # ✅basic 表
    if not it or int(it["client_id"]) != int(client_id):
        raise HTTPException(status_code=404, detail="asset not found")

    # 先删磁盘（兜底：文件不存在也不炸）
    try:
        abs_path = (BASE_DATA_DIR / it["rel_path"]).resolve()
        if abs_path.exists():
            abs_path.unlink()
    except Exception:
        pass

    ok = repo.delete_basic_asset(asset_id)  # ✅basic 表
    return {"ok": ok}

# 统一文件读取接口（前端可直接 <img src="..."> ）
@router.get("/assets/file/{asset_id}")
def get_asset_file(asset_id: int):
    it = repo.get_asset(asset_id)
    if not it:
        raise HTTPException(status_code=404, detail="asset not found")

    rel_path = it.get("rel_path") or ""
    abs_path = (BASE_DATA_DIR / rel_path).resolve()

    if not abs_path.exists():
        raise HTTPException(status_code=404, detail="file missing")

    # 根据原名猜 content-type
    orig = it.get("orig_name") or it.get("file_name") or "file"
    media_type, _ = mimetypes.guess_type(orig)
    return FileResponse(str(abs_path), media_type=media_type or "application/octet-stream", filename=orig)