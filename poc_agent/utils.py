"""Utility helpers for parsing and formatting."""

from __future__ import annotations

import json
from typing import Any, Dict


class JsonExtractError(ValueError):
    pass


def extract_json(text: str) -> Dict[str, Any]:
    """Extract the first valid JSON object from text."""
    text = text.strip()
    if not text:
        raise JsonExtractError("Empty output.")

    decoder = json.JSONDecoder()
    for idx, ch in enumerate(text):
        if ch != "{":
            continue
        try:
            obj, end = decoder.raw_decode(text[idx:])
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        return obj

    raise JsonExtractError("No JSON object found in output.")


def pretty_json(data: Dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=True, sort_keys=False)
