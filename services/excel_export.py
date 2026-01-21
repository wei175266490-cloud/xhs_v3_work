from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import pandas as pd

from services.generate import GeneratedNote


def export_notes_to_excel(notes: List[GeneratedNote], out_path: Path) -> Path:
    rows = []
    for i, n in enumerate(notes, start=1):
        rows.append({
            "序号": i,
            "笔记标题": n.title,
            "笔记内容": n.content,
            "笔记视频/图片/图片分组名称": n.media_names,
            "内容摘要": n.summary,
        })
    df = pd.DataFrame(rows)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(out_path, index=False)
    return out_path
