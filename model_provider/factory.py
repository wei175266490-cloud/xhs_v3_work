import os
from typing import Any, Dict

from .doubao_provider import DoubaoProvider
from .openai_provider import OpenAIProvider


def get_provider(cfg: Dict[str, Any]):
    provider = (cfg.get("provider") or os.getenv("XHS_PROVIDER") or "openai").lower()
    if provider == "doubao":
        return DoubaoProvider(
            api_key=cfg.get("doubao_api_key") or os.getenv("DOUBAO_API_KEY", ""),
            endpoint=cfg.get("doubao_endpoint") or os.getenv("DOUBAO_ENDPOINT", ""),
            model=cfg.get("doubao_model") or os.getenv("DOUBAO_MODEL", ""),
        )
    # openai or openai_compatible
    return OpenAIProvider(
        api_key=cfg.get("openai_api_key") or cfg.get("api_key") or os.getenv("OPENAI_API_KEY") or os.getenv("XHS_API_KEY", ""),
        model=cfg.get("openai_model") or cfg.get("model") or os.getenv("OPENAI_MODEL", "gpt-4o-2024-08-06"),
        base_url=cfg.get("base_url") or os.getenv("XHS_BASE_URL", "https://api.openai.com/v1"),
    )
