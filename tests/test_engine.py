import json
import math
import tempfile
import unittest
from pathlib import Path

from stickmotion.animator import pose_at
from stickmotion.director import scene_from_description
from stickmotion.model import Scene
from stickmotion.pose import sample_action
from stickmotion.svg import render_frame
from stickmotion.render import render_sequence

ROOT = Path(__file__).resolve().parents[1]


class SceneModelTests(unittest.TestCase):
    def test_loads_demo_scene(self):
        scene = Scene.load(ROOT / "examples" / "hello_stickmotion.json")
        self.assertEqual(scene.fps, 24)
        self.assertEqual(scene.actors[0].id, "hero")

    def test_rejects_unknown_actor(self):
        with self.assertRaisesRegex(ValueError, "unknown actor"):
            Scene.from_dict({
                "actors": [{"id": "a"}],
                "actions": {"missing": [{"name": "walk", "start": 0, "duration": 1}]},
            })

    def test_rejects_overlapping_actions(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            Scene.from_dict({
                "duration": 4,
                "actors": [{"id": "a"}],
                "actions": {"a": [
                    {"name": "walk", "start": 0, "duration": 2},
                    {"name": "wave", "start": 1, "duration": 1},
                ]},
            })

    def test_rejects_action_past_scene_end(self):
        with self.assertRaisesRegex(ValueError, "after the scene duration"):
            Scene.from_dict({
                "duration": 2,
                "actors": [{"id": "a"}],
                "actions": {"a": [{"name": "walk", "start": 1, "duration": 2}]},
            })

    def test_rejects_nan_actor_position(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            Scene.from_dict({"actors": [{"id": "a", "x": float("nan")}]})

    def test_rejects_unknown_action(self):
        with self.assertRaisesRegex(ValueError, "Unsupported action"):
            Scene.from_dict({
                "duration": 2,
                "actors": [{"id": "a"}],
                "actions": {"a": [{"name": "teleport", "start": 0, "duration": 1}]},
            })


class AnimationTests(unittest.TestCase):
    def setUp(self):
        self.scene = Scene.load(ROOT / "examples" / "hello_stickmotion.json")
        self.actor = self.scene.actors[0]

    def test_walk_advances_root(self):
        start = pose_at(self.scene, self.actor, 0.1)
        end = pose_at(self.scene, self.actor, 1.7)
        self.assertGreater(end.x, start.x + 200)

    def test_walk_has_alternating_knee_bend(self):
        first = sample_action("walk", 0.25, 0.18, 100, {"cycle_seconds": 0.72})
        second = sample_action("walk", 0.75, 0.54, 100, {"cycle_seconds": 0.72})
        self.assertNotEqual(first.left_knee, second.left_knee)
        self.assertNotEqual(first.left_arm, second.left_arm)

    def test_wave_raises_right_arm(self):
        pose = sample_action("wave", 0.5, 0.65, 100, {})
        self.assertGreater(pose.right_arm, 2.0)

    def test_jump_has_airborne_apex(self):
        params = {"height": 110}
        early = sample_action("jump", 0.10, 0.10, 100, params)
        apex = sample_action("jump", 0.50, 0.50, 100, params)
        landing = sample_action("jump", 0.95, 0.95, 100, params)
        self.assertGreater(apex.lift, early.lift)
        self.assertGreater(apex.lift, landing.lift)
        self.assertLess(early.body_scale_y, 1.0)

    def test_run_is_faster_and_uses_more_body_lean(self):
        run = sample_action("run", 0.5, 0.2, 100, {})
        walk = sample_action("walk", 0.5, 0.2, 100, {})
        self.assertGreater(run.torso_lean, walk.torso_lean)
        self.assertGreater(max(run.left_knee, run.right_knee), 0.0)

    def test_celebrate_raises_both_arms(self):
        pose = sample_action("celebrate", 0.5, 0.4, 100, {})
        self.assertGreater(pose.left_arm, 1.8)
        self.assertGreater(pose.right_arm, 1.8)

    def test_talk_animates_mouth(self):
        pose = sample_action("talk", 0.5, 0.12, 100, {"speech_rate": 3.6})
        self.assertGreater(pose.mouth_open, 0.08)

    def test_sit_persists_until_another_action(self):
        data = {
            "duration": 3,
            "actors": [{"id": "a"}],
            "actions": {"a": [
                {"name": "sit", "start": 0, "duration": 1},
                {"name": "stand", "start": 2, "duration": 1},
            ]},
        }
        scene = Scene.from_dict(data)
        sitting = pose_at(scene, scene.actors[0], 1.5)
        standing = pose_at(scene, scene.actors[0], 2.9)
        self.assertGreater(sitting.sitting, 0.9)
        self.assertLess(standing.sitting, 0.1)

    def test_evaluation_is_deterministic(self):
        self.assertEqual(pose_at(self.scene, self.actor, 2.35), pose_at(self.scene, self.actor, 2.35))

    def test_svg_has_face_shadow_and_named_character(self):
        svg = render_frame(self.scene, 2.5)
        self.assertIn('<svg', svg)
        self.assertIn('<ellipse', svg)
        self.assertIn('<g transform="rotate(', svg)
        self.assertIn('stroke-linecap="round"', svg)

    def test_director_recognises_actions_in_text_order(self):
        data = scene_from_description("A stick figure walks in, looks around, waves, then jumps.")
        names = [item["name"] for item in data["actions"]["hero"]]
        self.assertEqual(names, ["walk", "look", "wave", "jump"])

    def test_director_recognises_new_actions(self):
        data = scene_from_description("The hero runs, crouches, talks and celebrates.")
        names = [item["name"] for item in data["actions"]["hero"]]
        self.assertEqual(names, ["run", "crouch", "talk", "celebrate"])

    def test_render_sequence_creates_preview_and_all_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            preview = render_sequence(self.scene, tmp)
            self.assertTrue(preview.exists())
            frames = list((Path(tmp) / "frames").glob("*.svg"))
            self.assertEqual(len(frames), round(self.scene.duration * self.scene.fps))
            html = preview.read_text(encoding="utf-8")
            self.assertIn("scrubber", html)
            self.assertIn("ArrowRight", html)


if __name__ == "__main__":
    unittest.main()
