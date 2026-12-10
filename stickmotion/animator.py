"""Timeline sampling and actor pose evaluation."""

from __future__ import annotations

import math

from .model import Action, Actor, Scene
from .pose import Pose, sample_action


def pose_at(scene: Scene, actor: Actor, time_seconds: float) -> Pose:
    """Evaluate an actor at a time without mutating scene state."""
    try:
        requested_time = float(time_seconds)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Animation time must be a finite number.") from None
    if not math.isfinite(requested_time):
        raise ValueError("Animation time must be a finite number.")
    t = max(0.0, min(requested_time, scene.duration))
    actions = scene.actions.get(actor.id, ())

    accumulated_x = 0.0
    active: Action | None = None
    previous: Action | None = None
    for action in actions:
        if action.start <= t < action.end:
            active = action
            break
        if action.end <= t:
            previous = action
            if action.name in {"walk", "run"}:
                accumulated_x += float(action.params.get("distance", 220.0 if action.name == "walk" else 280.0))

    root_x = actor.x + accumulated_x
    if active is not None:
        elapsed = t - active.start
        progress = elapsed / active.duration
        return sample_action(active.name, progress, elapsed, root_x, active.params)

    # Preserve persistent seated/crouched states after those actions complete.
    if previous and previous.name in {"sit", "crouch"}:
        return sample_action(previous.name, 1.0, previous.duration, root_x, previous.params)

    # Idle breathing continues after the last action. Use scene time to keep
    # blinking/breathing continuous rather than restarting after each block.
    return sample_action("idle", 0.0, t, root_x, {})
