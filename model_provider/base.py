from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Optional


class NoteProvider(ABC):
    """Unified interface for different LLM providers."""

    @abstractmethod
    def generate_note(self, *, note_type: str, media_name: str, scene_desc: str, avoid_text: str = "") -> Dict[str, str]:
        """Return dict: title, content, summary"""
        raise NotImplementedError


def build_prompt(note_type: str, media_name: str, scene_desc: str, avoid_text: str = "") -> str:
    tags = "#有理想的生活 #我的智系车"
    must_scene = (
        "对视频文，必须以‘场景描写/具体情境’为主：时间地点人物动作、镜头关键画面、情绪氛围、转折；"
        "少写泛泛参数堆砌。"
    )
    anti_repeat = (
        "生成内容必须明显不同于已生成内容：避免复用相同开头句式、段落结构、口头禅、关键词堆叠；"
        "不要雷同。"
    )
    avoid = f"\n\n以下片段是已生成内容，请不要复用或改写：\n{avoid_text}\n" if avoid_text else ""

    prompt = f"""
你是资深的小红书汽车车主内容创作者（理想车主）。

素材名称：{media_name}
类型：{note_type}
素材情景描述：
{scene_desc}

要求：
1) 输出：标题、正文、内容摘要。
2) 正文真实口吻、像车主日常记录，不要夸张营销。
3) {must_scene}
4) {anti_repeat}
5) 正文末尾必须追加话题：{tags}（只出现一次）。
{avoid}

输出格式：
标题：xxx
正文：xxx
摘要：xxx
"""
    return prompt.strip()
