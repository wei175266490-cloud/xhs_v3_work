import re


def normalize_ws(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def ensure_hashtags(content: str) -> str:
    """Force append hashtags exactly once at the end."""
    tags = "#有理想的生活 #我的智系车"
    c = (content or "").rstrip()
    # remove any trailing occurrences
    c = re.sub(r"(\n\s*)?#有理想的生活\s*#我的智系车\s*$", "", c).rstrip()
    return f"{c}\n\n{tags}"


def xhs_publish_format(title: str, content: str) -> str:
    """XHS publish text: title line + blank line + content."""
    t = (title or "").strip()
    c = ensure_hashtags(content or "")
    return f"{t}\n\n{c}\n"
