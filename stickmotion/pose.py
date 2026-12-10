"""Procedural, deterministic stick-figure action poses.

The animation evaluator is intentionally dependency-free.  Every pose is a
pure function of the action name, its local time and its parameters, so frames
can be rendered in any order and on low-memory devices.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any


_TRAVEL_EASINGS = {"linear", "ease_in", "ease_out", "ease_in_out"}
_ACTION_PARAMETER_LIMITS: dict[str, dict[str, tuple[float, float]]] = {
    "walk": {
        "distance": (-100_000.0, 100_000.0),
        "cycle_seconds": (0.01, 60.0),
        "gait_phase": (-10_000.0, 10_000.0),
    },
    "run": {
        "distance": (-100_000.0, 100_000.0),
        "cycle_seconds": (0.01, 60.0),
        "gait_phase": (-10_000.0, 10_000.0),
    },
    "wave": {"wave_rate": (-60.0, 60.0)},
    "jump": {"height": (0.0, 1_000.0)},
    "talk": {"speech_rate": (-60.0, 60.0)},
}


def validate_action_params(name: str, params: dict[str, Any]) -> dict[str, Any]:
    """Return action parameters with finite, bounded engine values normalized."""
    if not isinstance(params, dict):
        raise ValueError(f"Action '{name}' params must be a JSON object.")

    normalized = dict(params)
    for key, (minimum, maximum) in _ACTION_PARAMETER_LIMITS.get(name, {}).items():
        if key not in normalized:
            continue
        raw_value = normalized[key]
        if isinstance(raw_value, bool):
            raise ValueError(f"Action '{name}' parameter '{key}' must be a finite number.")
        try:
            value = float(raw_value)
        except (TypeError, ValueError, OverflowError):
            raise ValueError(f"Action '{name}' parameter '{key}' must be a finite number.") from None
        if not math.isfinite(value):
            raise ValueError(f"Action '{name}' parameter '{key}' must be a finite number.")
        if not minimum <= value <= maximum:
            raise ValueError(
                f"Action '{name}' parameter '{key}' must be between {minimum:g} and {maximum:g}."
            )
        normalized[key] = value

    if "travel_easing" in normalized:
        if name not in {"walk", "run"}:
            raise ValueError("travel_easing is only supported for walk and run actions.")
        easing = normalized["travel_easing"]
        if not isinstance(easing, str) or easing.strip().lower() not in _TRAVEL_EASINGS:
            choices = ", ".join(sorted(_TRAVEL_EASINGS))
            raise ValueError(f"Action '{name}' parameter 'travel_easing' must be one of: {choices}.")
        normalized["travel_easing"] = easing.strip().lower()

    return normalized


@dataclass(frozen=True)
class Pose:
    x: float
    lift: float = 0.0
    body_bob: float = 0.0
    body_scale_y: float = 1.0
    torso_lean: float = 0.0
    head_turn: float = 0.0
    head_tilt: float = 0.0
    eye_open: float = 1.0
    mouth_open: float = 0.0
    left_leg: float = 0.0
    right_leg: float = 0.0
    left_knee: float = 0.0
    right_knee: float = 0.0
    left_arm: float = 0.22
    right_arm: float = 0.22
    left_elbow: float = 0.12
    right_elbow: float = 0.12
    sitting: float = 0.0


def clamp01(value: float) -> float:
    if not math.isfinite(value):
        raise ValueError("Animation values must be finite numbers.")
    return max(0.0, min(1.0, value))


def smoothstep(value: float) -> float:
    t = clamp01(value)
    return t * t * (3.0 - 2.0 * t)


def ease_out(value: float) -> float:
    t = clamp01(value)
    return 1.0 - (1.0 - t) ** 3


def _travel_progress(value: float, easing: str) -> float:
    t = clamp01(value)
    if easing == "linear":
        return t
    if easing == "ease_in":
        return t * t * t
    if easing == "ease_out":
        return ease_out(t)
    return smoothstep(t)


def _blink(elapsed: float, interval: float = 3.2) -> float:
    """Return eye openness, with a short deterministic blink every interval."""
    local = elapsed % interval
    if local < 0.10:
        return 0.12 + 0.88 * abs(local - 0.05) / 0.05
    return 1.0


def sample_action(name: str, progress: float, elapsed: float, actor_x: float, params: dict[str, Any]) -> Pose:
    """Return a stable pose for an action at a normalized progress value."""
    try:
        progress = float(progress)
        elapsed = float(elapsed)
        actor_x = float(actor_x)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Animation progress, time and actor position must be finite numbers.") from None
    if not all(math.isfinite(value) for value in (progress, elapsed, actor_x)):
        raise ValueError("Animation progress, time and actor position must be finite numbers.")

    params = validate_action_params(name, params)
    u = clamp01(progress)
    t = max(0.0, elapsed)

    if name == "walk":
        distance = float(params.get("distance", 220.0))
        cycle_seconds = max(float(params.get("cycle_seconds", 0.72)), 0.25)
        phase = math.tau * (t / cycle_seconds + float(params.get("gait_phase", 0.0)))
        stride = math.sin(phase)
        opposite = -stride
        knee_left = max(0.0, math.sin(phase + math.pi / 2.0)) * 0.72
        knee_right = max(0.0, math.sin(phase - math.pi / 2.0)) * 0.72
        arm_swing = -stride * 0.46
        # Smooth starts/stops, but keep the gait cyclic inside the action.
        return Pose(
            x=actor_x + distance * _travel_progress(u, params.get("travel_easing", "ease_in_out")),
            lift=1.5 + abs(math.sin(phase * 2.0)) * 2.0,
            body_bob=math.sin(phase * 2.0) * 1.2,
            torso_lean=0.10,
            head_tilt=math.sin(phase) * 0.035,
            left_leg=stride * 0.56,
            right_leg=stride * 0.56,
            left_knee=knee_left,
            right_knee=knee_right,
            left_arm=0.20 + arm_swing,
            right_arm=0.20 + arm_swing,
            left_elbow=0.18 + max(0.0, opposite) * 0.18,
            right_elbow=0.18 + max(0.0, stride) * 0.18,
            eye_open=_blink(t),
        )

    if name == "run":
        distance = float(params.get("distance", 280.0))
        cycle_seconds = max(float(params.get("cycle_seconds", 0.42)), 0.18)
        phase = math.tau * (t / cycle_seconds + float(params.get("gait_phase", 0.0)))
        stride = math.sin(phase)
        knee_left = max(0.0, math.sin(phase + math.pi / 2.0)) * 1.08
        knee_right = max(0.0, math.sin(phase - math.pi / 2.0)) * 1.08
        arm_swing = -stride * 0.78
        return Pose(
            x=actor_x + distance * _travel_progress(u, params.get("travel_easing", "ease_in_out")),
            lift=3.0 + abs(math.sin(phase * 2.0)) * 5.0,
            body_bob=math.sin(phase * 2.0) * 1.8,
            torso_lean=0.22,
            head_tilt=-0.06,
            left_leg=stride * 0.86,
            right_leg=stride * 0.86,
            left_knee=knee_left,
            right_knee=knee_right,
            left_arm=0.22 + arm_swing,
            right_arm=0.22 + arm_swing,
            left_elbow=0.42,
            right_elbow=0.42,
            mouth_open=0.10,
            eye_open=_blink(t, 4.0),
        )

    if name == "wave":
        wave_rate = float(params.get("wave_rate", 2.8))
        wave = math.sin(t * math.tau * wave_rate)
        raise_amount = smoothstep(min(u * 5.0, 1.0))
        return Pose(
            x=actor_x,
            body_bob=math.sin(t * math.tau * 1.4) * 0.7,
            head_tilt=-0.08 + math.sin(t * 2.0) * 0.035,
            right_arm=0.22 + (2.30 - 0.22) * raise_amount,
            right_elbow=2.05 + 0.40 * wave,
            left_arm=0.28,
            left_elbow=0.15,
            eye_open=_blink(t),
        )

    if name == "jump":
        height = float(params.get("height", 110.0))
        anticipation = 1.0 - smoothstep(u / 0.20)
        flight = clamp01((u - 0.16) / 0.66)
        airborne = math.sin(math.pi * flight) if 0.0 < flight < 1.0 else 0.0
        landing = smoothstep((u - 0.82) / 0.18)
        compression = max(anticipation, landing * (1.0 - u) * 2.0)
        tuck = math.sin(math.pi * clamp01(flight))
        return Pose(
            x=actor_x,
            lift=height * airborne,
            body_bob=-7.0 * compression + 2.0 * airborne,
            body_scale_y=1.0 - 0.12 * compression + 0.04 * airborne,
            torso_lean=0.04 + 0.08 * airborne,
            head_tilt=-0.04 * airborne,
            left_leg=-0.42 * tuck,
            right_leg=-0.42 * tuck,
            left_knee=0.85 * tuck + 0.18 * compression,
            right_knee=0.85 * tuck + 0.18 * compression,
            left_arm=1.15 + 0.52 * (1.0 - anticipation),
            right_arm=1.15 + 0.52 * (1.0 - anticipation),
            left_elbow=0.45,
            right_elbow=0.45,
            mouth_open=0.35 * airborne,
        )

    if name == "look":
        turn = math.sin(math.tau * 0.85 * u) * 0.78
        return Pose(
            x=actor_x,
            head_turn=turn,
            head_tilt=math.sin(math.tau * 0.85 * u + 0.7) * 0.11,
            body_bob=math.sin(t * math.tau * 0.6) * 0.5,
            eye_open=_blink(t),
        )

    if name in {"sit", "crouch"}:
        amount = smoothstep(u)
        target = 1.0 if name == "sit" else 0.72
        return Pose(
            x=actor_x,
            sitting=amount * target,
            body_bob=-2.0 * amount,
            body_scale_y=1.0 - 0.035 * amount,
            left_leg=-0.68 * amount,
            right_leg=-0.68 * amount,
            left_knee=0.92 * amount,
            right_knee=0.92 * amount,
            left_arm=0.42 * amount + 0.22,
            right_arm=0.42 * amount + 0.22,
            left_elbow=0.38 * amount,
            right_elbow=0.38 * amount,
            eye_open=_blink(t),
        )

    if name == "stand":
        amount = 1.0 - smoothstep(u)
        return Pose(
            x=actor_x,
            sitting=amount,
            body_bob=-2.0 * amount,
            body_scale_y=1.0 - 0.035 * amount,
            left_leg=-0.68 * amount,
            right_leg=-0.68 * amount,
            left_knee=0.92 * amount,
            right_knee=0.92 * amount,
            eye_open=_blink(t),
        )

    if name == "point":
        return Pose(
            x=actor_x,
            right_arm=1.56,
            right_elbow=1.56,
            left_arm=0.26,
            left_elbow=0.18,
            head_turn=0.10,
            eye_open=_blink(t),
        )

    if name == "punch":
        # Pull back, extend quickly, then recoil. This reads more clearly than
        # a single sine pulse and keeps the pose deterministic at every frame.
        if u < 0.24:
            windup = smoothstep(u / 0.24)
            extension = 0.0
            recovery = 0.0
        elif u < 0.48:
            windup = 1.0
            extension = ease_out((u - 0.24) / 0.24)
            recovery = 0.0
        else:
            windup = 1.0
            extension = 1.0 - smoothstep((u - 0.48) / 0.52)
            recovery = smoothstep((u - 0.48) / 0.52)
        return Pose(
            x=actor_x,
            torso_lean=0.17 * extension - 0.11 * windup * (1.0 - extension),
            body_bob=-2.0 * windup * (1.0 - extension) + 1.0 * extension,
            right_arm=0.12 + 1.47 * extension - 0.30 * windup * (1.0 - extension),
            right_elbow=0.24 + 1.35 * extension - 0.12 * recovery,
            left_arm=0.40,
            left_elbow=0.28,
            head_tilt=-0.08 * extension,
            mouth_open=0.24 * extension,
        )

    if name == "celebrate":
        bounce = abs(math.sin(t * math.tau * 1.8))
        arm_wave = math.sin(t * math.tau * 1.8) * 0.30
        return Pose(
            x=actor_x,
            lift=2.0 + bounce * 5.0,
            body_bob=-bounce * 2.5,
            left_arm=2.15 + arm_wave,
            right_arm=2.15 - arm_wave,
            left_elbow=2.10 - arm_wave,
            right_elbow=2.10 + arm_wave,
            left_leg=-0.20 * bounce,
            right_leg=-0.20 * bounce,
            mouth_open=0.28 + 0.12 * bounce,
            head_tilt=math.sin(t * math.tau * 0.9) * 0.06,
        )

    if name == "talk":
        mouth = abs(math.sin(t * math.tau * float(params.get("speech_rate", 3.6))))
        return Pose(
            x=actor_x,
            mouth_open=0.08 + 0.48 * mouth,
            head_tilt=math.sin(t * math.tau * 1.2) * 0.045,
            right_arm=0.22 + 0.18 * math.sin(t * math.tau * 0.8),
            right_elbow=0.16,
            eye_open=_blink(t),
        )

    # idle: breathing, a tiny head motion and an occasional blink.
    breath = math.sin(t * math.tau * 0.72)
    return Pose(
        x=actor_x,
        body_bob=breath * 1.6,
        body_scale_y=1.0 + breath * 0.012,
        head_tilt=math.sin(t * math.tau * 0.24) * 0.035,
        eye_open=_blink(t),
    )
