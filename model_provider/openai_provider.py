from __future__ import annotations

import os
from typing import Dict

import requests

from .base import NoteProvider, build_prompt


class OpenAIProvider(NoteProvider):
    """Uses OpenAI Responses API via HTTP (works with official or compatible gateways)."""

    def __init__(self, api_key: str, model: str = "gpt-4o-2024-08-06", base_url: str = "https://api.openai.com/v1"):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def generate_note(self, *, note_type: str, media_name: str, scene_desc: str, avoid_text: str = "") -> Dict[str, str]:
        prompt = build_prompt(note_type, media_name, scene_desc, avoid_text)
        url = f"{self.base_url}/responses"
        payload = {
            "model": self.model,
            "input": prompt,
        }
        r = requests.post(url, headers={"Authorization": f"Bearer {self.api_key}"}, json=payload, timeout=120)
        r.raise_for_status()
        data = r.json()
        text = data.get("output_text") or _extract_output_text(data) or ""
        return _parse_struct(text)


def _extract_output_text(data: dict) -> str:
    # fallback for different response shapes
    try:
        out = data.get("output") or []
        chunks = []
        for item in out:
            for c in item.get("content", []):
                if c.get("type") == "output_text":
                    chunks.append(c.get("text", ""))
        return "\n".join(chunks)
    except Exception:
        return ""


def _parse_struct(text: str) -> Dict[str, str]:
    title = ""
    body = ""
    summary = ""
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("标题"):
            title = s.split("：", 1)[-1].strip() if "：" in s else s.split(":", 1)[-1].strip()
        elif s.startswith("正文"):
            body = s.split("：", 1)[-1].strip() if "：" in s else s.split(":", 1)[-1].strip()
        elif s.startswith("摘要"):
            summary = s.split("：", 1)[-1].strip() if "：" in s else s.split(":", 1)[-1].strip()

    # If model didn't follow format, best-effort
    if not title:
        title = (text.splitlines()[0] if text else "未命名")[:40]
    if not body:
        body = text
    if not summary:
        summary = (text[:120] + "...") if len(text) > 120 else text
    return {"title": title.strip(), "content": body.strip(), "summary": summary.strip()}
