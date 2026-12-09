"""Clear, field-specific errors for malformed scene files."""
import unittest

from stickmotion.model import Scene


def _base(**overrides):
    data = {
        "canvas": {"width": 960, "height": 540},
        "fps": 24,
        "duration": 2.0,
        "actors": [{"id": "hero", "x": 150}],
        "actions": {"hero": []},
    }
    data.update(overrides)
    return data


class SceneValidationMessageTests(unittest.TestCase):
    def assertRejects(self, data, fragment):
        with self.assertRaises(ValueError) as ctx:
            Scene.from_dict(data)
        self.assertIn(fragment, str(ctx.exception))

    def test_non_numeric_fps_names_the_field(self):
        self.assertRejects(_base(fps="fast"), "scene 'fps' must be a number, got 'fast'")

    def test_boolean_duration_is_rejected(self):
        self.assertRejects(_base(duration=True), "scene 'duration' must be a number, not true/false")

    def test_non_numeric_canvas_names_the_field(self):
        self.assertRejects(_base(canvas={"width": "wide", "height": 540}), "canvas 'width' must be a number")

    def test_actor_without_id_reports_its_position(self):
        self.assertRejects(_base(actors=[{"x": 1}]), "actors[0] is missing its 'id'")

    def test_actor_that_is_not_an_object(self):
        self.assertRejects(_base(actors=["hero"]), "actors[0] must be a JSON object")

    def test_non_numeric_actor_field_names_the_actor(self):
        self.assertRejects(_base(actors=[{"id": "hero", "scale": "big"}]), "actor 'hero' 'scale' must be a number")

    def test_valid_scene_still_loads(self):
        scene = Scene.from_dict(_base())
        self.assertEqual(scene.actors[0].id, "hero")


if __name__ == "__main__":
    unittest.main()
