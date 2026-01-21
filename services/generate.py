from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

from model_provider.factory import get_provider
from utils.dedupe import DedupeGuard
from utils.text import ensure_hashtags


@dataclass
class GeneratedNote:
    note_type: str
    title: str
    content: str
    summary: str
    media_label: str  # file name or group name
    media_names: str  # for excel


def generate_notes_for_items(
    *,
    cfg: Dict[str, Any],
    items: List[Dict[str, Any]],
    note_type: str,
    global_scene_hint: str = "",
    max_retries: int = 4,
) -> List[GeneratedNote]:
    """items: each item has keys: media_name, scene_desc, media_names"""
    provider = get_provider(cfg)
    guard = DedupeGuard()
    out: List[GeneratedNote] = []

    for it in items:
        media_name = it.get("media_name", "")
        scene_desc = it.get("scene_desc", "")
        if global_scene_hint:
            scene_desc = f"{scene_desc}\n\n补充要求：{global_scene_hint}".strip()

        avoid_text = "\n\n".join([n.content for n in out][-3:])  # show last 3 to avoid

        best = None
        for _ in range(max_retries):
            res = provider.generate_note(
                note_type=note_type,
                media_name=media_name,
                scene_desc=scene_desc,
                avoid_text=avoid_text,
            )
            title = (res.get("title") or "").strip()
            content = ensure_hashtags((res.get("content") or "").strip())
            summary = (res.get("summary") or "").strip()

            combined = f"{title}\n{content}\n{summary}"
            if not guard.is_too_similar(combined):
                best = (title, content, summary)
                guard.add(combined)
                break

        if best is None:
            # accept last one even if similar
            best = (title, content, summary)
            guard.add(f"{title}\n{content}\n{summary}")

        out.append(
            GeneratedNote(
                note_type=note_type,
                title=best[0],
                content=best[1],
                summary=best[2],
                media_label=it.get("media_label") or media_name,
                media_names=it.get("media_names") or media_name,
            )
        )

    return out
