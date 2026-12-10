import unittest
from pathlib import Path

from stickmotion.studio import studio_directory


class DrawingStudioTests(unittest.TestCase):
    def test_studio_ui_is_packaged(self):
        index = studio_directory() / "index.html"
        self.assertTrue(index.is_file())
        source = index.read_text(encoding="utf-8")
        self.assertIn('id="stageCanvas"', source)
        self.assertIn('v0.9.1', source)
        self.assertIn('id="framesStrip"', source)
        self.assertIn('id="saveProjectBtn"', source)
        self.assertIn('id="exportVideoBtn"', source)
        self.assertIn("animeforge.drawing-project", source)
        self.assertIn('id="exportMenu"', source)
        self.assertNotIn("AI Director · planned", source)
        self.assertIn('data-tool="select"', source)
        self.assertIn('data-tool="reference"', source)
        self.assertIn('id="importReferenceBtn"', source)
        self.assertIn('id="frameExposure"', source)
        self.assertIn('id="pressureToggle"', source)
        self.assertIn('id="toggleInspectorBtn"', source)
        self.assertIn('RECOVERY_KEY', source)
        self.assertIn('function duplicateSelectedStroke()', source)
        self.assertIn('function deleteSelectedStroke()', source)
        self.assertIn('function finishSelection()', source)
        self.assertIn('frame.duration||1', source)

    def test_animeforge_brand_mark_is_packaged_and_used_by_studio(self):
        studio = studio_directory()
        mark = studio / "assets" / "animeforge-mark.svg"
        self.assertTrue(mark.is_file())
        svg = mark.read_text(encoding="utf-8")
        self.assertIn("<svg", svg)
        self.assertIn("linearGradient", svg)

        source = (studio / "index.html").read_text(encoding="utf-8")
        self.assertIn('src="assets/animeforge-mark.svg"', source)
        self.assertIn('aria-label="AnimeForge 2D Animation Studio"', source)
        self.assertIn('<span>Anime</span><span>Forge</span>', source)
        self.assertIn("2D Animation Studio", source)
        self.assertNotIn("2D Studio · v0.9.1", source)

    def test_first_doodle_example_uses_supported_document_shape(self):
        import json
        root = Path(__file__).resolve().parents[1]
        project = json.loads((root / "examples" / "first_doodle.animeforge.json").read_text(encoding="utf-8"))
        self.assertEqual(project["schema"], "animeforge.drawing-project")
        self.assertEqual(project["schema_version"], 1)
        self.assertEqual(len(project["frames"]), 8)
        layer_ids = [layer["id"] for layer in project["frames"][0]["layers"]]
        for frame in project["frames"]:
            self.assertEqual([layer["id"] for layer in frame["layers"]], layer_ids)
            for layer in frame["layers"]:
                for stroke in layer["strokes"]:
                    self.assertIn(stroke["tool"], {"pencil", "eraser", "line", "rectangle", "ellipse"})
                    self.assertTrue(stroke["points"])


if __name__ == "__main__":
    unittest.main()
