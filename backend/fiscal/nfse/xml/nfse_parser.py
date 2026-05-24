from __future__ import annotations

from typing import Any
from xml.etree import ElementTree


def parse_nfse_response(raw: Any) -> dict[str, Any]:
    text = str(raw or "")
    parsed: dict[str, Any] = {"raw": text}

    try:
        root = ElementTree.fromstring(text)
        parsed["root_tag"] = root.tag
    except Exception:
        parsed["root_tag"] = None

    return parsed
