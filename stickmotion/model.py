"""Typed scene model and JSON loading for StickMotion."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import math
from pathlib import Path
from typing import Any


SUPPORTED_ACTIONS = {
    "idle", "walk", "run", "wave", "jump", "look", "sit", "stand",
    "crouch", "point", "punch", "celebrate", "talk",
}


@dataclass(frozen=True)
class Actor:
    id: str
    name: str
    x: float = 150.0
    scale: float = 1.0
    color: str = "#20242b"
    line_width: float = 5.0


@dataclass(frozen=True)
class Action:
    name: str
    start: float
    duration: float
    params: dict[str, Any] = field(default_factory=dict)

    @property
    def end(self) -> float:
        return self.start + self.duration


@dataclass(frozen=True)
class Scene:
    title: str
    width: int
    height: int
    fps: int
    duration: float
    background: str
    actors: tuple[Actor, ...]
    actions: dict[str, tuple[Action, ...]]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Scene":
        if not isinstance(data, dict):
            raise ValueError("Scene JSON must contain an object at its top level.")
        canvas = data.get("canvas", {})
        if not isinstance(canvas, dict):
            raise ValueError("canvas must be a JSON object.")
        width = _read_number(canvas, "width", 960, int, "canvas")
        height = _read_number(canvas, "height", 540, int, "canvas")
        fps = _read_number(data, "fps", 24, int, "scene")
        duration = _read_number(data, "duration", 5.0, float, "scene")
        if width < 160 or height < 120:
            raise ValueError("Canvas must be at least 160x120 pixels.")
        if width > 4096 or height > 4096:
            raise ValueError("Canvas dimensions above 4096 are not supported.")
        if not 1 <= fps <= 60:
            raise ValueError("fps must be between 1 and 60.")
        if not math.isfinite(duration) or not 0.1 <= duration <= 600:
            raise ValueError("duration must be a finite value between 0.1 and 600 seconds.")

        raw_actors = data.get("actors", [])
        if not isinstance(raw_actors, list):
            raise ValueError("actors must be a JSON array.")
        actors = tuple(_actor_from_dict(item, index) for index, item in enumerate(raw_actors))
        if not actors:
            raise ValueError("A scene must contain at least one actor.")
        if len({a.id for a in actors}) != len(actors):
            raise ValueError("Actor IDs must be unique.")
        for actor in actors:
            if not actor.id.strip():
                raise ValueError("Actor IDs cannot be empty.")
            if not math.isfinite(actor.x):
                raise ValueError(f"Actor '{actor.id}' x must be finite.")
            if not math.isfinite(actor.scale) or not 0.1 <= actor.scale <= 8:
                raise ValueError(f"Actor '{actor.id}' scale must be between 0.1 and 8.")
            if not math.isfinite(actor.line_width) or not 0.5 <= actor.line_width <= 40:
                raise ValueError(f"Actor '{actor.id}' line_width must be between 0.5 and 40.")
            if not _valid_color(actor.color):
                raise ValueError(f"Actor '{actor.id}' has an invalid hex color.")

        raw_actions = data.get("actions", {})
        if not isinstance(raw_actions, dict):
            raise ValueError("actions must be a JSON object keyed by actor ID.")
        known_ids = {actor.id for actor in actors}
        action_map: dict[str, tuple[Action, ...]] = {}
        for actor_id, rows in raw_actions.items():
            if actor_id not in known_ids:
                raise ValueError(f"Actions reference unknown actor '{actor_id}'.")
            if not isinstance(rows, list):
                raise ValueError(f"Actions for '{actor_id}' must be an array.")
            parsed: list[Action] = []
            for row in rows:
                if not isinstance(row, dict):
                    raise ValueError(f"Actions for '{actor_id}' must contain objects.")
                name = str(row["name"]).lower().strip()
                start = float(row.get("start", 0))
                duration_value = float(row.get("duration", 1))
                if name not in SUPPORTED_ACTIONS:
                    raise ValueError(f"Unsupported action '{name}'. Supported: {', '.join(sorted(SUPPORTED_ACTIONS))}.")
                if not math.isfinite(start) or not math.isfinite(duration_value) or start < 0 or duration_value <= 0:
                    raise ValueError("Action start must be finite and >= 0; duration must be finite and > 0.")
                if start + duration_value > duration + 1e-9:
                    raise ValueError(f"Action '{name}' for '{actor_id}' ends after the scene duration.")
                params = row.get("params", {})
                if not isinstance(params, dict):
                    raise ValueError(f"Action '{name}' params must be a JSON object.")
                parsed.append(Action(name, start, duration_value, dict(params)))
            parsed.sort(key=lambda item: item.start)
            for previous, current in zip(parsed, parsed[1:]):
                if current.start < previous.end - 1e-9:
                    raise ValueError(f"Actions for '{actor_id}' overlap. This version uses sequential action blocks.")
            action_map[actor_id] = tuple(parsed)

        for actor in actors:
            action_map.setdefault(actor.id, tuple())

        background = str(data.get("background", "#f7f8fa"))
        if not _valid_color(background):
            raise ValueError("background must be a hex color such as #ffffff.")

        return cls(
            title=str(data.get("title", "Untitled scene")),
            width=width,
            height=height,
            fps=fps,
            duration=duration,
            background=background,
            actors=actors,
            actions=action_map,
        )

    @classmethod
    def load(cls, path: str | Path) -> "Scene":
        with Path(path).open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, dict):
            raise ValueError("Scene JSON must contain an object at its top level.")
        return cls.from_dict(data)


def _read_number(source: dict, key: str, default: float, cast, where: str):
    """Read a numeric field, reporting the field name instead of a bare Python error."""
    raw = source.get(key, default)
    if isinstance(raw, bool):
        raise ValueError(f"{where} '{key}' must be a number, not true/false.")
    try:
        return cast(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{where} '{key}' must be a number, got {raw!r}.") from None


def _actor_from_dict(item: object, index: int) -> "Actor":
    if not isinstance(item, dict):
        raise ValueError(f"actors[{index}] must be a JSON object.")
    if "id" not in item:
        raise ValueError(f"actors[{index}] is missing its 'id'.")
    actor_id = str(item["id"])
    return Actor(
        id=actor_id,
        name=str(item.get("name", actor_id)),
        x=_read_number(item, "x", 150, float, f"actor '{actor_id}'"),
        scale=_read_number(item, "scale", 1.0, float, f"actor '{actor_id}'"),
        color=str(item.get("color", "#20242b")),
        line_width=_read_number(item, "line_width", 5.0, float, f"actor '{actor_id}'"),
    )


def _valid_color(value: str) -> bool:
    if len(value) not in (4, 7) or not value.startswith("#"):
        return False
    digits = value[1:]
    return all(char in "0123456789abcdefABCDEF" for char in digits)
