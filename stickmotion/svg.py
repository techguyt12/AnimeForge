"""Dependency-free SVG renderer for expressive stick-figure animation."""

from __future__ import annotations

import html
import math

from .model import Actor, Scene
from .pose import Pose


def _segment(origin: tuple[float, float], length: float, angle_down: float, side: float = 1.0) -> tuple[float, float]:
    """Return an endpoint; zero angle points down, positive angles swing outward."""
    return (
        origin[0] + side * math.sin(angle_down) * length,
        origin[1] + math.cos(angle_down) * length,
    )


def _line(a: tuple[float, float], b: tuple[float, float], color: str, width: float, extra: str = "") -> str:
    return (
        f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" '
        f'stroke="{color}" stroke-width="{width:.2f}" stroke-linecap="round" {extra}/>'
    )


def _circle(point: tuple[float, float], radius: float, color: str) -> str:
    return f'<circle cx="{point[0]:.2f}" cy="{point[1]:.2f}" r="{radius:.2f}" fill="{color}"/>'


def render_actor(actor: Actor, pose: Pose, floor_y: float, background: str = "#ffffff") -> str:
    s = actor.scale
    color = html.escape(actor.color, quote=True)
    w = actor.line_width * s
    pelvis = (pose.x, floor_y - 79 * s + pose.lift + pose.body_bob + pose.sitting * 23 * s)
    body_height = 51 * s * pose.body_scale_y
    shoulder = (pelvis[0] + pose.torso_lean * 12 * s, pelvis[1] - body_height)
    neck = (shoulder[0], shoulder[1] - 7 * s)
    head = (neck[0] + pose.head_turn * 7 * s, neck[1] - 17 * s)

    parts: list[str] = []
    # A soft ground shadow communicates height during jumps and bounces.
    shadow_width = max(5.0, (15.0 - pose.lift * 0.045) * s)
    shadow_opacity = max(0.07, 0.20 - pose.lift * 0.0012)
    parts.append(
        f'<ellipse cx="{pose.x:.2f}" cy="{floor_y + 3*s:.2f}" rx="{shadow_width:.2f}" '
        f'ry="{3.4*s:.2f}" fill="#18202b" opacity="{shadow_opacity:.3f}"/>'
    )

    # Rear limbs first, then torso, arms and face for clear overlap ordering.
    for side, leg_angle, knee_bend in (
        (-1.0, pose.left_leg, pose.left_knee),
        (1.0, pose.right_leg, pose.right_knee),
    ):
        hip = (pelvis[0] + side * 5.5 * s, pelvis[1])
        thigh_len = 38 * s
        shin_len = 38 * s
        knee = _segment(hip, thigh_len, leg_angle + pose.sitting * 0.42, side)
        shin_angle = leg_angle - knee_bend + pose.sitting * 0.30
        ankle = _segment(knee, shin_len, shin_angle, side)
        foot_toe = (ankle[0] + side * 9.5 * s, ankle[1] + 1.5 * s)
        parts.append(_line(hip, knee, color, w * 1.02))
        parts.append(_line(knee, ankle, color, w * 0.96))
        parts.append(_line(ankle, foot_toe, color, w * 1.10))
        parts.append(_circle(knee, 2.0 * s, color))

    # A solid hip segment joins the two leg roots. Without it, the rounded ends of the
    # thigh strokes stack into a pointed "V" above the pelvis.
    hip_half = 5.5 * s
    parts.append(_line((pelvis[0] - hip_half, pelvis[1]), (pelvis[0] + hip_half, pelvis[1]), color, w * 1.12))

    # Torso is intentionally simple, but a small chest joint improves readability.
    parts.append(_line(pelvis, shoulder, color, w * 1.16))
    parts.append(_line(shoulder, neck, color, w * 0.92))
    parts.append(_circle(shoulder, 2.2 * s, color))

    for side, upper_angle, lower_angle in (
        (-1.0, pose.left_arm, pose.left_elbow),
        (1.0, pose.right_arm, pose.right_elbow),
    ):
        arm_root = (shoulder[0] + side * 9 * s, shoulder[1] + 2 * s)
        elbow = _segment(arm_root, 27 * s, upper_angle, side)
        hand = _segment(elbow, 25 * s, lower_angle, side)
        parts.append(_line(arm_root, elbow, color, w * 0.98))
        parts.append(_line(elbow, hand, color, w * 0.92))
        parts.append(_circle(elbow, 1.9 * s, color))
        parts.append(_circle(hand, 2.6 * s, color))

    # Head and facial features are grouped so the head can tilt independently.
    radius = 12.5 * s
    parts.append(f'<g transform="rotate({math.degrees(pose.head_tilt):.2f} {head[0]:.2f} {head[1]:.2f})">')
    parts.append(
        f'<circle cx="{head[0]:.2f}" cy="{head[1]:.2f}" r="{radius:.2f}" '
        f'fill="{html.escape(background, quote=True)}" stroke="{color}" stroke-width="{w:.2f}"/>'
    )
    eye_y = head[1] - 1.8 * s
    eye_spread = 4.1 * s
    eye_height = max(0.35, 2.15 * s * pose.eye_open)
    for eye_side in (-1.0, 1.0):
        eye_x = head[0] + eye_side * eye_spread + pose.head_turn * 1.0 * s
        parts.append(
            f'<ellipse cx="{eye_x:.2f}" cy="{eye_y:.2f}" rx="{1.05*s:.2f}" '
            f'ry="{eye_height:.2f}" fill="{color}"/>'
        )
    # Mouth moves during talk/jump/punch/celebrate rather than remaining a static smile.
    mouth_y = head[1] + 5.0 * s
    if pose.mouth_open > 0.16:
        mouth_h = 1.4 * s + 4.0 * s * min(1.0, pose.mouth_open)
        parts.append(
            f'<ellipse cx="{head[0]:.2f}" cy="{mouth_y:.2f}" rx="{3.0*s:.2f}" '
            f'ry="{mouth_h:.2f}" fill="{color}"/>'
        )
    else:
        parts.append(
            f'<path d="M {head[0]-3.4*s:.2f} {mouth_y:.2f} Q {head[0]:.2f} {mouth_y+3.4*s:.2f} '
            f'{head[0]+3.4*s:.2f} {mouth_y:.2f}" fill="none" stroke="{color}" '
            f'stroke-width="{max(1.1,w*0.43):.2f}" stroke-linecap="round"/>'
        )
    parts.append('</g>')
    return "\n".join(parts)


def render_frame(scene: Scene, time_seconds: float) -> str:
    from .animator import pose_at

    floor_y = scene.height - 45
    content = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{scene.width}" height="{scene.height}" viewBox="0 0 {scene.width} {scene.height}">',
        f'<rect width="100%" height="100%" fill="{html.escape(scene.background, quote=True)}"/>',
        f'<line x1="0" y1="{floor_y}" x2="{scene.width}" y2="{floor_y}" stroke="#d6dbe2" stroke-width="2"/>',
    ]
    for actor in scene.actors:
        content.append(render_actor(actor, pose_at(scene, actor, time_seconds), floor_y, scene.background))
    content.append(
        f'<text x="20" y="30" font-family="Segoe UI, system-ui, Arial, sans-serif" font-size="16" font-weight="600" fill="#687180">'
        f'{html.escape(scene.title)}</text>'
    )
    content.append('</svg>')
    return "\n".join(content)
