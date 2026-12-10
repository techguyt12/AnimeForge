"""Rendering checks for the stick-figure SVG output."""
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from stickmotion.model import Scene
from stickmotion.svg import render_frame

ROOT = Path(__file__).resolve().parents[1]
SVG_NS = "{http://www.w3.org/2000/svg}"
SCENES = [ROOT / "examples" / "hello_stickmotion.json", ROOT / "examples" / "description_demo.json"]


class SvgRenderingTests(unittest.TestCase):
    def test_every_sampled_frame_is_well_formed_svg(self):
        for path in SCENES:
            scene = Scene.load(path)
            steps = 12
            for i in range(steps + 1):
                t = scene.duration * i / steps
                root = ET.fromstring(render_frame(scene, t))
                self.assertEqual(root.tag, SVG_NS + "svg", f"{path.name} at {t:.2f}s")

    def test_title_with_markup_characters_is_escaped(self):
        scene = Scene.from_dict({**_scene_dict(SCENES[0]), "title": 'Tom & Jerry <"test">'})
        svg = render_frame(scene, 0.5)
        root = ET.fromstring(svg)  # would raise if the title were not escaped
        texts = [el.text for el in root.iter(SVG_NS + "text")]
        self.assertEqual(texts, ['Tom & Jerry <"test">'])

    def test_hips_are_joined_by_a_solid_segment(self):
        scene = Scene.load(SCENES[0])
        svg = render_frame(scene, 0.6)
        horizontal = []
        for match in re.finditer(r'<line x1="([\d.\-]+)" y1="([\d.\-]+)" x2="([\d.\-]+)" y2="([\d.\-]+)"', svg):
            x1, y1, x2, y2 = map(float, match.groups())
            if abs(y1 - y2) < 0.01 and abs((x2 - x1) - 11.0) < 0.01:
                horizontal.append((x1, x2))
        self.assertEqual(len(horizontal), 1, "expected exactly one hip segment of width 11px at scale 1")


def _scene_dict(path):
    import json
    return json.loads(Path(path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
