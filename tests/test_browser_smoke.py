"""Real-browser smoke test for the Drawing Studio.

Needs Playwright (``pip install playwright && playwright install chromium``).
It is skipped automatically when Playwright or a browser is unavailable, so the
core install keeps zero third-party dependencies.
"""
import json
import tempfile
import threading
import unittest
import zlib
import struct
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

from stickmotion.studio import StudioRequestHandler, studio_directory

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None


def _tiny_png(width=40, height=30) -> bytes:
    raw = b"".join(b"\x00" + bytes([200, 80, 80]) * width for _ in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = struct.pack(">I", len(data)) + kind + data
        return body + struct.pack(">I", zlib.crc32(kind + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class BrowserSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = partial(StudioRequestHandler, directory=str(studio_directory()))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/"
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch()
        except Exception as exc:  # browser binary missing
            cls.pw.stop()
            cls.server.shutdown()
            raise unittest.SkipTest(f"Chromium unavailable: {exc}")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def _open(self, width=1280, height=720):
        page = self.browser.new_page(viewport={"width": width, "height": height}, accept_downloads=True)
        self.problems = []
        page.on("console", lambda m: self.problems.append(m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: self.problems.append(str(e)))
        page.goto(self.url)
        page.wait_for_selector("#stageCanvas")
        page.wait_for_timeout(250)
        return page

    def test_draw_add_frame_reference_and_export_without_errors(self):
        page = self._open()
        box = page.locator("#stageCanvas").bounding_box()
        page.mouse.move(box["x"] + 40, box["y"] + 40)
        page.mouse.down()
        for i in range(12):
            page.mouse.move(box["x"] + 40 + i * 12, box["y"] + 40 + i * 6)
        page.mouse.up()
        page.click("#addFrameBtn")
        page.click('.inspector-tab[data-tab="scene"]')
        with tempfile.TemporaryDirectory() as tmp:
            ref = Path(tmp) / "ref.png"
            ref.write_bytes(_tiny_png())
            with page.expect_file_chooser() as chooser:
                page.click("#importReferenceBtn")
            chooser.value.set_files(str(ref))
            page.wait_for_selector(".reference-row", state="visible")
        with page.expect_download(timeout=8000) as png:
            page.click("#exportFrameBtn")
        self.assertTrue(png.value.suggested_filename.endswith(".png"))
        with page.expect_download(timeout=8000) as saved:
            page.click("#saveProjectBtn")
        project = json.loads(Path(saved.value.path()).read_text(encoding="utf-8"))
        self.assertEqual(len(project["frames"]), 2)
        self.assertEqual(len(project["references"]), 1)
        strokes = sum(len(layer["strokes"]) for layer in project["frames"][0]["layers"])
        self.assertGreaterEqual(strokes, 1)
        self.assertEqual(self.problems, [], "console errors or CSP violations")
        page.close()

    def test_webm_export_produces_a_real_video_file(self):
        page = self._open()
        box = page.locator("#stageCanvas").bounding_box()
        page.mouse.move(box["x"] + 40, box["y"] + 40)
        page.mouse.down()
        for i in range(8):
            page.mouse.move(box["x"] + 40 + i * 20, box["y"] + 40 + i * 10)
        page.mouse.up()
        page.click("#addFrameBtn")
        with page.expect_download(timeout=20000) as video:
            page.click("#exportVideoBtn")
        path = Path(video.value.path())
        self.assertTrue(video.value.suggested_filename.endswith(".webm"))
        data = path.read_bytes()
        self.assertGreater(len(data), 500, "WebM export was empty")
        self.assertEqual(data[:4], b"\x1a\x45\xdf\xa3", "not a WebM/Matroska file")
        self.assertFalse(page.is_disabled("#exportVideoBtn"), "export button stayed disabled")
        page.close()

    def test_timeline_is_never_covered_by_the_canvas(self):
        for width, height in ((1280, 720), (1366, 768), (800, 600), (390, 844)):
            page = self._open(width, height)
            stage = page.locator(".stage-area").bounding_box()
            timeline = page.locator(".timeline").bounding_box()
            canvas = page.locator("#stageCanvas").bounding_box()
            self.assertLessEqual(stage["y"] + stage["height"], timeline["y"] + 1, (width, height))
            self.assertLessEqual(canvas["y"] + canvas["height"], timeline["y"] + 1, (width, height))
            page.close()


    def test_canvas_auto_fit_stays_stable_when_viewport_resizes(self):
        page = self._open()
        try:
            sizes = (
                (1280, 720),
                (1024, 768),
                (800, 600),
                (390, 844),
                (1366, 768),
            )
            for width, height in sizes:
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_timeout(180)

            resize_errors = [
                message for message in self.problems
                if "resizeobserver loop" in message.lower()
            ]
            self.assertEqual(
                resize_errors,
                [],
                "Canvas auto-fit caused a ResizeObserver loop",
            )
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
