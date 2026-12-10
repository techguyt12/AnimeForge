import math
import unittest

from stickmotion.animator import pose_at
from stickmotion.model import Scene
from stickmotion.pose import sample_action


def scene_with_action(name, params=None):
    return Scene.from_dict({
        "duration": 1.0,
        "actors": [{"id": "hero"}],
        "actions": {
            "hero": [{
                "name": name,
                "start": 0.0,
                "duration": 1.0,
                "params": params or {},
            }]
        },
    })


class TravelEasingTests(unittest.TestCase):
    def test_all_travel_easings_work_for_walk_and_run(self):
        expected_x = {
            "linear": 200.0,
            "ease_in": 125.0,
            "ease_out": 275.0,
            "ease_in_out": 200.0,
        }
        for action in ("walk", "run"):
            for easing, expected in expected_x.items():
                with self.subTest(action=action, easing=easing):
                    pose = sample_action(
                        action, 0.5, 0.2, 100.0,
                        {"distance": 200, "travel_easing": easing},
                    )
                    self.assertAlmostEqual(pose.x, expected)

    def test_default_travel_matches_explicit_smoothstep(self):
        for action in ("walk", "run"):
            with self.subTest(action=action):
                default = sample_action(action, 0.37, 0.2, 100.0, {"distance": 230})
                explicit = sample_action(
                    action, 0.37, 0.2, 100.0,
                    {"distance": 230, "travel_easing": "ease_in_out"},
                )
                self.assertEqual(default, explicit)

    def test_gait_phase_changes_limbs_not_root_travel(self):
        cycles = {"walk": 0.72, "run": 0.42}
        for action, cycle_seconds in cycles.items():
            common = {"distance": 230, "cycle_seconds": cycle_seconds}
            phase_zero = sample_action(
                action, 0.4, cycle_seconds * 0.25, 100.0, common
            )
            phase_shifted = sample_action(
                action, 0.4, cycle_seconds * 0.25, 100.0,
                {**common, "gait_phase": 0.25},
            )
            with self.subTest(action=action):
                self.assertAlmostEqual(phase_zero.x, phase_shifted.x)
                self.assertNotAlmostEqual(phase_zero.left_leg, phase_shifted.left_leg)

    def test_scene_normalizes_easing_and_numeric_parameters(self):
        scene = scene_with_action(
            "walk", {"travel_easing": " EASE_OUT ", "distance": 230}
        )
        params = scene.actions["hero"][0].params
        self.assertEqual(params["travel_easing"], "ease_out")
        self.assertEqual(params["distance"], 230.0)

    def test_unknown_easing_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be one of"):
            scene_with_action("walk", {"travel_easing": "bounce"})

    def test_travel_easing_is_restricted_to_walk_and_run(self):
        with self.assertRaisesRegex(ValueError, "only supported for walk and run"):
            scene_with_action("wave", {"travel_easing": "linear"})


class MotionValidationTests(unittest.TestCase):
    def test_non_finite_action_parameters_are_rejected(self):
        cases = (
            ("walk", {"distance": math.nan}),
            ("run", {"cycle_seconds": math.inf}),
            ("walk", {"gait_phase": -math.inf}),
            ("wave", {"wave_rate": True}),
        )
        for action, params in cases:
            with self.subTest(action=action, params=params):
                with self.assertRaisesRegex(ValueError, "finite number"):
                    scene_with_action(action, params)

    def test_out_of_range_action_parameters_are_rejected(self):
        cases = (
            ("walk", {"distance": 100001}),
            ("walk", {"cycle_seconds": 60.01}),
            ("run", {"gait_phase": 10001}),
            ("jump", {"height": -0.1}),
            ("talk", {"speech_rate": 60.01}),
        )
        for action, params in cases:
            with self.subTest(action=action, params=params):
                with self.assertRaisesRegex(ValueError, "must be between"):
                    scene_with_action(action, params)

    def test_sample_action_rejects_non_finite_inputs(self):
        cases = (
            (math.nan, 0.2, 100.0),
            (0.5, math.inf, 100.0),
            (0.5, 0.2, -math.inf),
        )
        for progress, elapsed, actor_x in cases:
            with self.subTest(progress=progress, elapsed=elapsed, actor_x=actor_x):
                with self.assertRaisesRegex(ValueError, "must be finite numbers"):
                    sample_action("walk", progress, elapsed, actor_x, {})

    def test_pose_at_rejects_non_finite_animation_time(self):
        scene = Scene.from_dict({"actors": [{"id": "hero"}]})
        actor = scene.actors[0]
        for time_seconds in (math.nan, math.inf, -math.inf):
            with self.subTest(time_seconds=time_seconds):
                with self.assertRaisesRegex(ValueError, "finite number"):
                    pose_at(scene, actor, time_seconds)

    def test_missing_actor_id_and_action_name_are_reported(self):
        with self.assertRaisesRegex(ValueError, "missing an id"):
            Scene.from_dict({"actors": [{"name": "Hero"}]})
        with self.assertRaisesRegex(ValueError, "missing a name"):
            Scene.from_dict({
                "actors": [{"id": "hero"}],
                "actions": {"hero": [{"start": 0, "duration": 1}]},
            })


if __name__ == "__main__":
    unittest.main()
