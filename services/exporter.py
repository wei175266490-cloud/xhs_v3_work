import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from utils.text import xhs_publish_format


CAR_OPTIONS = [
    "理想one",
    "理想L6",
    "理想L7",
    "理想L8",
    "理想L9",
    "理想i6",
    "理想i8",
    "理想MEGA",
    "自定义",
]


def sanitize(s: str) -> str:
    s = (s or "").strip()
    illegal = '<>:/\\|?*"\n\r\t'
    for ch in illegal:
        s = s.replace(ch, '_')
    s = s.replace(' ', '_')
    return s


@dataclass
class ExportPaths:
    root: Path
    all_assets: Path
    client_root: Path
    img_root: Path
    video_root: Path
    group_root: Path


def ensure_client_dirs(export_root: Path, client_name: str, car_model: str) -> ExportPaths:
    """Ensure directory structure. Create '全部素材' if missing."""
    root = Path(export_root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)

    all_assets = root / "全部素材"
    all_assets.mkdir(parents=True, exist_ok=True)

    client_folder = f"{sanitize(client_name)}_{sanitize(car_model)}"
    client_root = all_assets / client_folder
    client_root.mkdir(parents=True, exist_ok=True)

    img_root = client_root / f"{client_folder}_图文"
    video_root = client_root / f"{client_folder}_视频文"
    group_root = client_root / f"{client_folder}_图组文"
    img_root.mkdir(parents=True, exist_ok=True)
    video_root.mkdir(parents=True, exist_ok=True)
    group_root.mkdir(parents=True, exist_ok=True)

    return ExportPaths(
        root=root,
        all_assets=all_assets,
        client_root=client_root,
        img_root=img_root,
        video_root=video_root,
        group_root=group_root,
    )


def next_index(dir_path: Path, prefix: str) -> int:
    """Find next incremental index based on existing folders prefix_prefix_i"""
    existing = [p.name for p in dir_path.iterdir() if p.is_dir()]
    max_i = 0
    for name in existing:
        if name.startswith(prefix + "_"):
            try:
                i = int(name.split("_")[-1])
                max_i = max(max_i, i)
            except Exception:
                pass
    return max_i + 1


def export_note_to_fs(
    export_root: Path,
    client: Dict,
    note_type: str,
    title: str,
    content: str,
    media_files: List[Path],
    media_names_for_excel: str,
    group_name: Optional[str] = None,
) -> Path:
    """Export a single note into nested folders and create an Excel content file.

    Returns created note folder.
    """
    paths = ensure_client_dirs(export_root, client["name"], client["car_model"])
    client_folder = f"{sanitize(client['name'])}_{sanitize(client['car_model'])}"

    if note_type == "图文":
        parent = paths.img_root
        sub_prefix = f"{client_folder}_图文"
        idx = next_index(parent, sub_prefix)
        note_dir = parent / f"{sub_prefix}_{idx}"
    elif note_type == "视频文":
        parent = paths.video_root
        sub_prefix = f"{client_folder}_视频文"
        idx = next_index(parent, sub_prefix)
        note_dir = parent / f"{sub_prefix}_{idx}"
    else:
        parent = paths.group_root
        sub_prefix = f"{client_folder}_图组文"
        idx = next_index(parent, sub_prefix)
        note_dir = parent / f"{sub_prefix}_{idx}"

    note_dir.mkdir(parents=True, exist_ok=True)

    # copy media
    copied_names: List[str] = []
    for i, f in enumerate(media_files, start=1):
        ext = f.suffix.lower()
        if note_type == "视频文":
            dst_name = f"{client_folder}_视频{i}{ext}"
        else:
            dst_name = f"{client_folder}_图{i}{ext}"
        dst = note_dir / dst_name
        try:
            shutil.copy2(str(f), str(dst))
        except Exception:
            # if f is already in place, ignore
            try:
                shutil.copy(str(f), str(dst))
            except Exception:
                pass
        copied_names.append(dst_name)

    # content excel
    excel_path = note_dir / f"{sub_prefix}_内容.xlsx"
    row = {
        "客户名称": client["name"],
        "类型": note_type,
        "标题": title,
        "内容": content,
    }
    if note_type == "图组文":
        # store joined file names
        row["图片文件名"] = "|".join(copied_names)
        if group_name:
            row["图组名称"] = group_name
    elif note_type == "图文":
        row["图文文件名"] = "|".join(copied_names)
    else:
        row["视频文件名"] = "|".join(copied_names)

    df = pd.DataFrame([row])
    df.to_excel(excel_path, index=False)

    # publish txt
    publish_path = note_dir / "小红书发布文案.txt"
    publish_path.write_text(xhs_publish_format(title, content), encoding="utf-8")

    return note_dir
