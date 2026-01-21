from __future__ import annotations

import os
from pathlib import Path

# 默认在项目根目录创建一个 data 目录（你也可以改成绝对路径）
BASE_DATA_DIR = Path(os.getenv("XHS_DATA_DIR", "./data")).resolve()

def client_root_dir(client_id: int) -> Path:
    return BASE_DATA_DIR / "clients" / str(client_id)

def ensure_client_dirs(client_id: int) -> dict:
    """
    你要的目录结构：
      data/clients/{id}/
        basic_assets/
          images/
          videos/
        note_assets/
          image_notes/
          video_notes/
    """
    root = client_root_dir(client_id)
    basic_images = root / "basic_assets" / "images"
    basic_videos = root / "basic_assets" / "videos"
    note_image = root / "note_assets" / "image_notes"
    note_video = root / "note_assets" / "video_notes"

    for p in [basic_images, basic_videos, note_image, note_video]:
        p.mkdir(parents=True, exist_ok=True)

    return {
        "root": str(root),
        "basic_images": str(basic_images),
        "basic_videos": str(basic_videos),
        "note_image": str(note_image),
        "note_video": str(note_video),
    }

def basic_asset_dir(client_id: int, kind: str) -> Path:
    # kind: "image" | "video"
    root = client_root_dir(client_id) / "basic_assets"
    if kind == "video":
        return root / "videos"
    return root / "images"
