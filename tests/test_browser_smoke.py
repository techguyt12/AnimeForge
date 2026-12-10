"""Real-browser smoke test for the Drawing Studio.

Needs Playwright (``pip install playwright && playwright install chromium``).
It is skipped automatically when Playwright or a browser is unavailable, so the
core install keeps zero third-party dependencies.
"""
import base64
import json
import tempfile
import threading
import unittest
import zlib
import struct
import zipfile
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
        # Chromium blocks several legacy service ports, so avoid low ports that
        # Windows may return for port=0 in restricted test environments.
        for port in range(49152, 65536):
            try:
                cls.server = ThreadingHTTPServer(("127.0.0.1", port), handler)
                break
            except OSError:
                continue
        else:
            raise RuntimeError("Could not reserve a safe loopback port for browser tests")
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

    def _open_sample(self):
        page = self._open()
        page.click("#sampleProjectBtn")
        page.wait_for_function("document.querySelectorAll('.frame-card').length === 8")
        return page

    def _save_project(self, page):
        with page.expect_download(timeout=10000) as saved:
            page.click("#saveProjectBtn")
        return json.loads(Path(saved.value.path()).read_text(encoding="utf-8"))

    def test_brand_header_export_menu_and_timeline_layout_at_desktop_sizes(self):
        page = self._open(width=1920, height=1080)
        try:
            logo = page.locator(".brand-logo")
            page.wait_for_function(
                """() => { const image = document.querySelector('.brand-logo');
                    return image && image.complete && image.naturalWidth > 0; }"""
            )
            self.assertEqual(logo.get_attribute("src"), "assets/animeforge-mark.svg")
            self.assertEqual(page.locator(".brand").get_attribute("aria-label"), "AnimeForge 2D Animation Studio")
            self.assertEqual(page.locator(".brand-wordmark").inner_text().replace("\n", ""), "AnimeForge")
            self.assertEqual(page.locator(".brand small").inner_text(), "2D Animation Studio")
            self.assertEqual(page.locator(".ai-chip").count(), 0)

            sizes = ((1920, 1080, "204px", 280), (1366, 768, "204px", 280), (900, 768, "184px", 280))
            for width, height, expected_label_width, expected_inspector_width in sizes:
                page.set_viewport_size({"width": width, "height": height})
                layout = page.evaluate(
                    """() => {
                      const rect = selector => {
                        const r = document.querySelector(selector).getBoundingClientRect();
                        return {left:r.left,right:r.right,width:r.width,height:r.height};
                      };
                      const topbar = document.querySelector('.topbar');
                      const firstRow = document.querySelector('.timeline-track-row');
                      const firstCel = document.querySelector('.timeline-cel');
                      return {
                        topbar: rect('.topbar'), brand: rect('.brand'), project: rect('.project-title'),
                        status: rect('#saveStatus'), actions: rect('.top-actions'),
                        scrollWidth: topbar.scrollWidth, clientWidth: topbar.clientWidth,
                        labelWidth: getComputedStyle(document.querySelector('.frames-strip')).getPropertyValue('--timeline-label-width').trim(),
                        rowHeight: firstRow.getBoundingClientRect().height,
                        celHeight: getComputedStyle(firstCel).height,
                        inspectorWidth: Number(document.querySelector('#inspectorResizeHandle').getAttribute('aria-valuenow')),
                        timelineHeight: Number(document.querySelector('#timelineResizeHandle').getAttribute('aria-valuenow')),
                        logoWidth: getComputedStyle(document.querySelector('.brand-logo')).width,
                        logoHeight: getComputedStyle(document.querySelector('.brand-logo')).height
                      };
                    }"""
                )
                self.assertAlmostEqual(layout["topbar"]["height"], 60, delta=1)
                self.assertEqual(layout["labelWidth"], expected_label_width)
                self.assertGreaterEqual(layout["rowHeight"], 42)
                self.assertEqual(layout["celHeight"], "32px")
                self.assertEqual(layout["inspectorWidth"], expected_inspector_width)
                self.assertEqual(layout["timelineHeight"], 280)
                self.assertLessEqual(layout["scrollWidth"], layout["clientWidth"] + 1)
                self.assertLessEqual(layout["brand"]["right"], layout["project"]["left"])
                self.assertLessEqual(layout["project"]["right"], layout["status"]["left"])
                self.assertLessEqual(layout["status"]["right"], layout["actions"]["left"])
                self.assertLessEqual(layout["actions"]["right"], layout["topbar"]["right"])
                if width > 980:
                    self.assertEqual(layout["logoWidth"], "38px")
                    self.assertEqual(layout["logoHeight"], "29px")

            page.locator("#exportMenu summary").click()
            self.assertTrue(page.locator("#exportMenu").evaluate("el => el.open"))
            self.assertTrue(page.locator("#exportSequenceBtn").is_visible())
            self.assertTrue(page.locator("#exportVideoBtn").is_visible())
            with page.expect_download(timeout=10000):
                page.click("#exportFrameBtn")
            self.assertFalse(page.locator("#exportMenu").evaluate("el => el.open"))
        finally:
            page.close()

    @staticmethod
    def _current_frame_index(page):
        return int(page.locator(".frame-card.selected").get_attribute("data-frame-index"))

    def test_frame_selection_navigation_and_playback_keep_one_active_frame(self):
        page = self._open_sample()
        cards = page.locator(".frame-card")
        cards.nth(1).click()
        page.locator(".frame-card").nth(4).click(modifiers=["Shift"])
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 4)
        self.assertEqual(self._current_frame_index(page), 4)

        page.locator(".frame-card").nth(2).click(modifiers=["Control"])
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 3)
        self.assertEqual(self._current_frame_index(page), 4)
        page.locator(".frame-card").nth(0).click(modifiers=["Meta"])
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 4)
        self.assertEqual(self._current_frame_index(page), 0)
        page.locator(".frame-card").nth(0).click(modifiers=["Control"])
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 3)
        self.assertEqual(self._current_frame_index(page), 1)

        page.keyboard.press("ArrowRight")
        self.assertEqual(self._current_frame_index(page), 2)
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 1)
        page.click("#nextFrameBtn")
        self.assertEqual(self._current_frame_index(page), 3)
        page.click("#previousFrameBtn")
        self.assertEqual(self._current_frame_index(page), 2)
        page.locator("#frameScrubber").evaluate(
            "el => { el.value = '5'; el.dispatchEvent(new Event('input', {bubbles:true})); }"
        )
        self.assertEqual(self._current_frame_index(page), 5)
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 1)

        page.click('.inspector-tab[data-tab="layers"]')
        page.locator(".cel-track .cel-cell").nth(7).click()
        self.assertEqual(self._current_frame_index(page), 7)
        page.click("#playBtn")
        page.locator('.frame-card.selected:not([data-frame-index="7"])').wait_for(timeout=3000)
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 1)
        self.assertEqual(page.locator('.frame-card.selected[aria-pressed="true"]').count(), 1)
        page.click("#playBtn")
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 1)
        page.close()

    def test_once_playback_catchup_selects_only_final_frame_and_hold_target(self):
        page = self._open_sample()
        page.locator(".frame-card").nth(2).click()
        page.click('.inspector-tab[data-tab="scene"]')
        page.locator("#frameExposure").fill("4")
        page.locator("#frameExposure").press("Tab")
        page.locator(".frame-card").nth(4).click()
        page.locator("#frameExposure").fill("3")
        page.locator("#frameExposure").press("Tab")
        page.locator(".frame-card").nth(0).click()

        page.click("#loopBtn")
        self.assertEqual(page.locator("#loopBtn").inner_text(), "Once")
        page.evaluate(
            """() => {
              window.__animeForgeNativeRaf = window.requestAnimationFrame;
              window.__animeForgeNativeCancelRaf = window.cancelAnimationFrame;
              window.__animeForgeRafQueue = [];
              window.requestAnimationFrame = callback => {
                window.__animeForgeRafQueue.push(callback);
                return window.__animeForgeRafQueue.length;
              };
              window.cancelAnimationFrame = () => {};
              document.querySelector('#playBtn').click();
              if (window.__animeForgeRafQueue.length !== 1) throw new Error('Playback did not queue one frame callback');
            }"""
        )
        page.evaluate(
            """() => {
              const delayedFrame = window.__animeForgeRafQueue.shift();
              delayedFrame(1000000);
              window.requestAnimationFrame = window.__animeForgeNativeRaf;
              window.cancelAnimationFrame = window.__animeForgeNativeCancelRaf;
            }"""
        )

        self.assertEqual(self._current_frame_index(page), 7)
        self.assertEqual(page.locator("#currentFrameLabel").inner_text(), "8 / 8")
        self.assertEqual(page.locator("#frameScrubber").input_value(), "7")
        self.assertEqual(page.locator(".frame-card.selected").count(), 1)
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 1)
        pressed = page.locator('.frame-card[aria-pressed="true"]')
        self.assertEqual(pressed.count(), 1)
        self.assertEqual(pressed.get_attribute("data-frame-index"), "7")

        page.locator("#frameExposure").fill("5")
        page.locator("#frameExposure").press("Tab")
        project = self._save_project(page)
        self.assertEqual(
            [frame["duration"] for frame in project["frames"]],
            [1, 1, 4, 1, 3, 1, 1, 5],
        )
        page.close()

    def test_hold_duration_targets_current_frame_or_explicit_selection(self):
        page = self._open_sample()
        page.locator(".frame-card").nth(2).click()
        page.click('.inspector-tab[data-tab="scene"]')
        page.locator("#frameExposure").fill("4")
        page.locator("#frameExposure").press("Tab")
        project = self._save_project(page)
        self.assertEqual([f["duration"] for f in project["frames"]], [1, 1, 4, 1, 1, 1, 1, 1])

        page.locator(".frame-card").nth(3).click()
        page.locator(".frame-card").nth(4).click(modifiers=["Shift"])
        self.assertIn("2 selected", page.locator("#frameHoldLabel").inner_text())
        page.locator("#frameExposure").fill("2")
        page.locator("#frameExposure").press("Tab")
        project = self._save_project(page)
        self.assertEqual([f["duration"] for f in project["frames"]], [1, 1, 4, 2, 2, 1, 1, 1])
        page.close()

    def test_batch_duplicate_reorder_clear_delete_and_single_step_undo_redo(self):
        page = self._open_sample()
        page.locator(".frame-card").nth(1).click()
        page.locator(".frame-card").nth(2).click(modifiers=["Shift"])
        page.click("#duplicateSelectedFramesBtn")
        self.assertEqual(page.locator(".frame-card").count(), 10)
        page.click("#undoBtn")
        self.assertEqual(page.locator(".frame-card").count(), 8)
        page.click("#redoBtn")
        self.assertEqual(page.locator(".frame-card").count(), 10)
        page.click("#undoBtn")
        self.assertEqual(page.locator(".frame-card").count(), 8)

        page.locator(".frame-card").nth(1).click()
        page.locator(".frame-card").nth(3).click(modifiers=["Control"])
        page.locator(".frame-card").nth(1).drag_to(page.locator(".frame-card").nth(6))
        project = self._save_project(page)
        centers = []
        for frame in project["frames"]:
            a, b = frame["layers"][1]["strokes"][0]["points"]
            centers.append(round((a["x"] + b["x"]) / 2))
        reordered = [280, 380, 480, 530, 330, 430, 580, 630]
        original = [280, 330, 380, 430, 480, 530, 580, 630]
        self.assertEqual(centers, reordered)
        self.assertEqual(page.locator(".frame-card.multi-selected").count(), 2)

        page.click("#undoBtn")
        project = self._save_project(page)
        self.assertEqual(
            [round((f["layers"][1]["strokes"][0]["points"][0]["x"] + f["layers"][1]["strokes"][0]["points"][1]["x"]) / 2) for f in project["frames"]],
            original,
        )
        page.click("#redoBtn")
        project = self._save_project(page)
        self.assertEqual(
            [round((f["layers"][1]["strokes"][0]["points"][0]["x"] + f["layers"][1]["strokes"][0]["points"][1]["x"]) / 2) for f in project["frames"]],
            reordered,
        )

        page.locator(".frame-card").nth(4).click()
        page.locator(".frame-card").nth(5).click(modifiers=["Shift"])
        cells = page.locator(".cel-track .cel-cell")
        self.assertTrue("has-art" in (cells.nth(4).get_attribute("class") or ""))
        self.assertTrue("has-art" in (cells.nth(5).get_attribute("class") or ""))
        page.click("#clearLayerSelectedFramesBtn")
        self.assertEqual(page.locator(".cel-cell.has-art").count(), 6)
        self.assertFalse("has-art" in (page.locator(".cel-track .cel-cell").nth(4).get_attribute("class") or ""))
        self.assertFalse("has-art" in (page.locator(".cel-track .cel-cell").nth(5).get_attribute("class") or ""))
        page.click("#undoBtn")
        self.assertEqual(page.locator(".cel-cell.has-art").count(), 8)
        page.click("#redoBtn")
        self.assertEqual(page.locator(".cel-cell.has-art").count(), 6)

        page.locator(".frame-card").nth(4).click()
        page.locator(".frame-card").nth(5).click(modifiers=["Shift"])
        page.click("#deleteSelectedFramesBtn")
        self.assertEqual(page.locator(".frame-card").count(), 6)
        page.click("#undoBtn")
        self.assertEqual(page.locator(".frame-card").count(), 8)
        page.click("#redoBtn")
        self.assertEqual(page.locator(".frame-card").count(), 6)
        page.close()

    def test_layer_controls_receive_expected_computed_styles(self):
        page = self._open_sample()
        page.click('.inspector-tab[data-tab="layers"]')
        page.once("dialog", lambda dialog: dialog.accept("Browser regression group"))
        page.click("#addGroupBtn")
        page.wait_for_selector(".layer-group")
        styles = page.locator(".layer-group").evaluate(
            """el => {
              const style = node => getComputedStyle(node);
              const group = style(el), row = style(document.querySelector('.layer-row'));
              const actions = style(document.querySelector('.layer-actions'));
              const settings = style(document.querySelector('.layer-settings'));
              return {
                groupDisplay: group.display,
                groupPaddingTop: group.paddingTop,
                groupBorderStyle: group.borderTopStyle,
                rowDisplay: row.display,
                rowGap: row.gap,
                actionsDisplay: actions.display,
                settingsDisplay: settings.display
              };
            }"""
        )
        self.assertEqual(styles["groupDisplay"], "flex")
        self.assertEqual(styles["groupPaddingTop"], "6px")
        self.assertEqual(styles["groupBorderStyle"], "solid")
        self.assertEqual(styles["rowDisplay"], "flex")
        self.assertEqual(styles["rowGap"], "5px")
        self.assertEqual(styles["actionsDisplay"], "flex")
        self.assertEqual(styles["settingsDisplay"], "flex")
        page.close()

    def test_png_sequence_zip_manifest_frames_content_and_cache_isolation(self):
        page = self._open_sample()
        page.locator(".frame-card").nth(2).click()
        page.click('.inspector-tab[data-tab="scene"]')
        page.locator("#frameExposure").fill("3")
        page.locator("#frameExposure").press("Tab")
        strip = page.locator("#framesStrip")
        strip.evaluate("el => { el.scrollLeft = el.scrollWidth; }")
        page.wait_for_timeout(200)
        strip.evaluate("el => { el.scrollLeft = 0; }")
        page.wait_for_timeout(400)
        before = page.evaluate("window.__ANIMEFORGE_PERF__.snapshot()")
        with page.expect_download(timeout=20000) as download:
            page.locator("#exportMenu summary").click()
            page.click("#exportSequenceBtn")
        archive_path = Path(download.value.path())
        with zipfile.ZipFile(archive_path) as archive:
            self.assertIsNone(archive.testzip(), "PNG sequence ZIP has a bad CRC or record")
            names = archive.namelist()
            frame_names = [name for name in names if name.startswith("frames/frame-") and name.endswith(".png")]
            self.assertEqual(len(frame_names), 8)
            self.assertIn("animeforge-sequence.json", names)
            manifest = json.loads(archive.read("animeforge-sequence.json"))
            self.assertEqual(manifest["format"], "animeforge-png-sequence")
            self.assertEqual(manifest["fps"], 12)
            self.assertEqual([frame["duration"] for frame in manifest["frames"]], [1, 1, 3, 1, 1, 1, 1, 1])
            png = archive.read("frames/frame-0001.png")
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", png[16:24]), (960, 540))
        image = page.evaluate(
            """async encoded => {
              const img = new Image(); img.src = 'data:image/png;base64,' + encoded;
              await img.decode();
              const canvas = document.createElement('canvas');
              canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
              const ctx = canvas.getContext('2d'); ctx.drawImage(img, 0, 0);
              return {width: img.naturalWidth, height: img.naturalHeight, pixel: [...ctx.getImageData(300, 400, 1, 1).data]};
            }""",
            base64.b64encode(png).decode("ascii"),
        )
        self.assertEqual((image["width"], image["height"]), (960, 540))
        self.assertTrue(all(abs(actual - expected) <= 4 for actual, expected in zip(image["pixel"][:3], (87, 211, 180))), image)
        after = page.evaluate("window.__ANIMEFORGE_PERF__.snapshot()")
        for metric in ("cacheEntries", "cacheBytes", "cacheMisses", "cacheEvictions", "cacheInvalidations"):
            self.assertEqual(after[metric], before[metric], "PNG export changed the live layer cache: " + metric)
        page.close()

    def test_png_export_failure_restores_button_and_releases_canvases(self):
        page = self._open_sample()
        page.evaluate(
            """() => {
              window.__animeForgeTemporaryCanvases = [];
              const createElement = Document.prototype.createElement;
              Document.prototype.createElement = function(tag, ...args) {
                const element = createElement.call(this, tag, ...args);
                if (String(tag).toLowerCase() === 'canvas') window.__animeForgeTemporaryCanvases.push(element);
                return element;
              };
              HTMLCanvasElement.prototype.toBlob = function(callback) { callback(null); };
            }"""
        )
        page.locator("#exportMenu summary").click()
        page.click("#exportSequenceBtn")
        page.wait_for_function(
            "!document.querySelector('#exportSequenceBtn').disabled && document.querySelector('#exportSequenceBtn').textContent === 'PNG sequence'",
            timeout=5000,
        )
        self.assertIn("PNG sequence export stopped", page.locator("#toast").inner_text())
        dimensions = page.evaluate("window.__animeForgeTemporaryCanvases.map(canvas => [canvas.width, canvas.height])")
        self.assertEqual(len(dimensions), 2)
        self.assertEqual(dimensions, [[0, 0], [0, 0]])
        page.close()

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
        page.locator("#exportMenu summary").click()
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
        page.locator("#exportMenu summary").click()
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

    def test_inspector_resizes_by_pointer_and_keyboard_and_remembers_width(self):
        page = self._open()
        try:
            handle = page.locator("#inspectorResizeHandle")
            self.assertTrue(handle.is_visible())
            start = int(handle.get_attribute("aria-valuenow"))
            frame_label = page.locator("#currentFrameLabel").inner_text()
            bounds = handle.bounding_box()
            center_x = bounds["x"] + bounds["width"] / 2
            center_y = bounds["y"] + bounds["height"] / 2
            page.mouse.move(center_x, center_y)
            page.mouse.down()
            page.mouse.move(center_x - 48, center_y, steps=4)
            page.mouse.up()

            resized = int(handle.get_attribute("aria-valuenow"))
            self.assertEqual(resized, start + 48)
            self.assertAlmostEqual(page.locator("#inspector").bounding_box()["width"], resized, delta=1)
            self.assertEqual(
                page.evaluate("localStorage.getItem('animeforge.studio.inspector-width.v1')"),
                str(resized),
            )

            page.reload()
            page.wait_for_selector("#inspectorResizeHandle")
            handle = page.locator("#inspectorResizeHandle")
            self.assertEqual(int(handle.get_attribute("aria-valuenow")), resized)
            handle.focus()
            page.keyboard.press("ArrowLeft")
            self.assertEqual(int(handle.get_attribute("aria-valuenow")), resized + 12)
            page.keyboard.press("ArrowRight")
            self.assertEqual(int(handle.get_attribute("aria-valuenow")), resized)
            self.assertEqual(page.locator("#currentFrameLabel").inner_text(), frame_label)
            page.keyboard.press("End")
            self.assertEqual(handle.get_attribute("aria-valuenow"), handle.get_attribute("aria-valuemax"))
            page.keyboard.press("Home")
            self.assertEqual(handle.get_attribute("aria-valuenow"), handle.get_attribute("aria-valuemin"))
            self.assertEqual(handle.get_attribute("aria-valuetext"), "220 pixels")
        finally:
            page.close()

    def test_mobile_inspector_keeps_drawer_and_hides_desktop_resize_handle(self):
        page = self._open(width=600, height=800)
        try:
            self.assertFalse(page.locator("#inspectorResizeHandle").is_visible())
            self.assertTrue(page.locator("#toggleInspectorBtn").is_visible())
            page.click("#toggleInspectorBtn")
            self.assertTrue(page.locator("#inspector").is_visible())
            self.assertTrue(page.locator("#inspector").evaluate("el => el.classList.contains('mobile-open')"))
            self.assertFalse(page.locator("#inspectorResizeHandle").is_visible())
        finally:
            page.close()


    def test_inspector_tabs_support_arrow_home_end_keyboard_navigation(self):
        page = self._open()
        try:
            draw = page.locator("#inspectorTabDraw")
            layers = page.locator("#inspectorTabLayers")
            scene = page.locator("#inspectorTabScene")

            page.locator("#nextFrameBtn").click()
            frame_before_tabs = page.locator("#currentFrameLabel").inner_text()

            draw.focus()
            page.keyboard.press("ArrowRight")
            self.assertEqual(page.locator("#currentFrameLabel").inner_text(), frame_before_tabs)
            self.assertEqual(layers.get_attribute("aria-selected"), "true")
            self.assertEqual(layers.evaluate("(el) => el.tabIndex"), 0)
            self.assertTrue(page.locator("#tabLayers").evaluate("(el) => el.classList.contains('active')"))
            self.assertEqual(page.evaluate("document.activeElement.id"), "inspectorTabLayers")

            page.keyboard.press("End")
            self.assertEqual(scene.get_attribute("aria-selected"), "true")
            self.assertEqual(page.evaluate("document.activeElement.id"), "inspectorTabScene")

            page.keyboard.press("Home")
            self.assertEqual(draw.get_attribute("aria-selected"), "true")
            self.assertEqual(page.evaluate("document.activeElement.id"), "inspectorTabDraw")

            page.keyboard.press("ArrowLeft")
            self.assertEqual(scene.get_attribute("aria-selected"), "true")
            self.assertEqual(page.evaluate("document.activeElement.id"), "inspectorTabScene")
            self.assertEqual(
                page.locator("#currentFrameLabel").inner_text(),
                frame_before_tabs,
                "Inspector tab navigation must not trigger global timeline frame shortcuts",
            )
        finally:
            page.close()

    def test_toolbar_tools_have_keyboard_focus_help_and_expose_active_state(self):
        page = self._open()
        try:
            pencil = page.locator('.tool[data-tool="pencil"]')
            eraser = page.locator('.tool[data-tool="eraser"]')
            eraser.click()
            self.assertEqual(eraser.get_attribute("aria-pressed"), "true")
            self.assertEqual(pencil.get_attribute("aria-pressed"), "false")

            page.locator("#projectName").focus()
            for _ in range(6):
                page.keyboard.press("Tab")
            self.assertEqual(
                page.evaluate("document.activeElement.dataset.tool"),
                "pencil",
                "keyboard tab order should reach the first drawing tool after the project actions",
            )
            self.assertTrue(pencil.evaluate("(el) => el.matches(':focus-visible')"))
            self.assertEqual(
                pencil.locator(".tip").evaluate("(el) => getComputedStyle(el).display"),
                "block",
                "tool shortcut help should appear when the tool receives keyboard focus",
            )
            self.assertEqual(
                pencil.evaluate("(el) => getComputedStyle(el).outlineStyle"),
                "solid",
                "keyboard focus should have a visible outline",
            )
        finally:
            page.close()

if __name__ == "__main__":
    unittest.main()
