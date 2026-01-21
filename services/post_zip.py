from __future__ import annotations

import zipfile
from pathlib import Path
from typing import List

from utils.text import xhs_publish_format
from services.generate import GeneratedNote


def export_publish_zip(notes: List[GeneratedNote], zip_path: Path) -> Path:
    zip_path = Path(zip_path)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for i, n in enumerate(notes, start=1):
            name = f"{i:03d}_{n.title[:30] or '笔记'}.txt"
            # sanitize
            name = name.replace('/', '_').replace('\\', '_')
            z.writestr(name, xhs_publish_format(n.title, n.content))
    return zip_path
