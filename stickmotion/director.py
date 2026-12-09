"""Small rule-based text director for the first StickMotion milestone.

This is deliberately transparent and does not require a language model. It
converts action phrases into the same JSON scene format an optional AI director
can produce later.
"""

from __future__ import annotations

import re
from typing import Any

_ACTIONS = {
    "walk": (r"\bwalk(?:s|ed|ing)?\b|\bstroll(?:s|ed|ing)?\b|\benter(?:s|ed|ing)?\b", 1.8, {"distance": 230, "cycle_seconds": 0.72}),
    "run": (r"\brun(?:s|ning)?\b|\bsprint(?:s|ed|ing)?\b", 1.2, {"distance": 300, "cycle_seconds": 0.40}),
    "look": (r"\blook(?:s|ed|ing)?\b|\bturn(?:s|ed|ing)?\s+(?:his|her|their)?\s*head\b", 1.0, {}),
    "wave": (r"\bwave(?:s|d|ing)?\b|\bwaves?\s+hello\b|\bsay(?:s|ing)?\s+hello\b", 1.3, {"wave_rate": 2.8}),
    "jump": (r"\bjump(?:s|ed|ing)?\b|\bleap(?:s|ed|ing)?\b", 1.0, {"height": 110}),
    "punch": (r"\bpunch(?:es|ed|ing)?\b|\bhit(?:s|ting)?\b|\bstrike(?:s|d|ing)?\b", 0.8, {}),
    "crouch": (r"\bcrouch(?:es|ed|ing)?\b|\bduck(?:s|ed|ing)?\b", 0.8, {}),
    "sit": (r"\bsit(?:s|ting)?\s+down\b|\bsits\b", 1.0, {}),
    "stand": (r"\bstand(?:s|ing)?\s+up\b|\bget(?:s|ting)?\s+up\b", 0.9, {}),
    "point": (r"\bpoint(?:s|ed|ing)?\b", 0.8, {}),
    "celebrate": (r"\bcelebrat(?:e|es|ed|ing)\b|\bcheer(?:s|ed|ing)?\b|\bthrow(?:s|ing)?\s+(?:his|her|their)\s+arms\s+up\b", 1.4, {}),
    "talk": (r"\btalk(?:s|ed|ing)?\b|\bspeak(?:s|ing)?\b", 1.5, {"speech_rate": 3.6}),
}


def scene_from_description(description: str, title: str = "Directed stick scene") -> dict[str, Any]:
    """Convert a short description into a sequential scene plan."""
    if not description.strip():
        raise ValueError("Please provide a non-empty animation description.")

    found: list[tuple[int, int, str, float, dict[str, Any]]] = []
    for priority, (action_name, (pattern, duration, params)) in enumerate(_ACTIONS.items()):
        for match in re.finditer(pattern, description, flags=re.IGNORECASE):
            found.append((match.start(), match.end(), action_name, duration, dict(params)))
    found.sort(key=lambda row: (row[0], row[1]))

    actions: list[dict[str, Any]] = []
    cursor = 0.0
    previous_span_end = -1
    for start, end, name, duration, params in found:
        # Avoid double-counting overlapping phrases (e.g. "wave hello").
        if start < previous_span_end:
            continue
        if actions and actions[-1]["name"] == name and start - previous_span_end < 12:
            previous_span_end = max(previous_span_end, end)
            continue
        actions.append({"name": name, "start": round(cursor, 3), "duration": duration, "params": params})
        cursor += duration
        previous_span_end = end

    if not actions:
        actions = [{"name": "idle", "start": 0.0, "duration": 3.0, "params": {}}]
        cursor = 3.0

    return {
        "title": title,
        "canvas": {"width": 960, "height": 540},
        "fps": 24,
        "duration": round(cursor + 0.25, 3),
        "background": "#f7f8fa",
        "actors": [{"id": "hero", "name": "Hero", "x": 145, "scale": 1.0, "color": "#20242b", "line_width": 5}],
        "actions": {"hero": actions},
        "source_description": description,
    }
