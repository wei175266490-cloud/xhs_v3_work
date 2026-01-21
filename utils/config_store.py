from __future__ import annotations

from typing import Any, Dict

from storage.repo import get_json_setting, set_json_setting, get_setting, set_setting


DEFAULT_MODEL_CONFIG = {
    "provider": "doubao",
    "openai_api_key": "",
    "openai_model": "gpt-4o-2024-08-06",
    "base_url": "https://api.openai.com/v1",
    "doubao_api_key": "",
    "doubao_endpoint": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
    "doubao_model": "",
}


def get_model_config() -> Dict[str, Any]:
    cfg = get_json_setting("model_config", DEFAULT_MODEL_CONFIG)
    # ensure keys
    for k, v in DEFAULT_MODEL_CONFIG.items():
        cfg.setdefault(k, v)
    return cfg


def set_model_config(cfg: Dict[str, Any]) -> None:
    set_json_setting("model_config", cfg)


def get_export_root() -> str:
    return get_setting("export_root", "") or ""


def set_export_root(path: str) -> None:
    set_setting("export_root", path)
