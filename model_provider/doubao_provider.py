from __future__ import annotations

from typing import Dict

import requests

from .base import NoteProvider, build_prompt


class DoubaoProvider(NoteProvider):
    def __init__(self, api_key: str, endpoint: str, model: str):
        self.api_key = api_key
        self.endpoint = endpoint
        self.model = model

    def generate_note(self, *, note_type: str, media_name: str, scene_desc: str, avoid_text: str = "") -> Dict[str, str]:
        prompt = build_prompt(note_type, media_name, scene_desc, avoid_text)
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是资深的小红书汽车车主内容创作者（理想车主）。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.9,
        }
        r = requests.post(
            self.endpoint,
            headers={"Authorization": f"Bearer {self.api_key}"},
            json=payload,
            timeout=120,
        )
        r.raise_for_status()
        data = r.json()
        text = _extract(data)
        return _parse_struct(text)


def _extract(data: dict) -> str:
    try:
        return data["choices"][0]["message"]["content"]
    except Exception:
        return str(data)


def _parse_struct(text: str) -> Dict[str, str]:
    # same parser as openai_provider
    title = ""
    body = ""
    summary = ""
    for line in str(text).splitlines():
        s = line.strip()
        if s.startswith("标题"):
            title = s.split("：", 1)[-1].strip() if "：" in s else s.split(":", 1)[-1].strip()
        elif s.startswith("正文"):
            body = s.split("：", 1)[-1].strip() if "：" in s else s.split(":", 1)[-1].strip()
        elif s.startswith("摘要"):
            summary = s.split("：", 1)[-1].strip() if "：" in s else s.split(":", 1)[-1].strip()

    if not title:
        title = (str(text).splitlines()[0] if text else "未命名")[:40]
    if not body:
        body = str(text)
    if not summary:
        t = str(text)
        summary = (t[:120] + "...") if len(t) > 120 else t
    return {"title": title.strip(), "content": body.strip(), "summary": summary.strip()}
