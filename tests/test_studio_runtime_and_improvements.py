"""Runtime JS verification and improvement regression tests for AnimeForge Studio."""

from __future__ import annotations

from io import BytesIO
import re
import shutil
import subprocess
import unittest

from stickmotion.studio import _StudioHTTPHandler, _StudioHTTPServer, studio_directory


def _extract_studio_script() -> str:
    html = (studio_directory() / "index.html").read_text(encoding="utf-8")
    match = re.search(r"<script>([\s\S]*?)</script>", html)
    if not match:
        raise AssertionError("Could not locate <script> tag in studio_ui/index.html")
    return match.group(1)


class StudioServerTests(unittest.TestCase):
    def test_studio_server_disables_caching_and_reuses_address(self):
        self.assertTrue(_StudioHTTPServer.allow_reuse_address)

        class _FakeSocket:
            def __init__(self, raw_request: bytes):
                self._in = BytesIO(raw_request)
                self.out = BytesIO()

            def makefile(self, mode: str, *args, **kwargs):
                return self._in if "r" in mode else self.out

            def sendall(self, data: bytes) -> None:
                self.out.write(data)

        sock = _FakeSocket(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        _StudioHTTPHandler(sock, ("127.0.0.1", 50000), None, directory=str(studio_directory()))
        raw_response = sock.out.getvalue().decode("utf-8", errors="replace")
        headers_part, _, body_part = raw_response.partition("\r\n\r\n")
        self.assertIn("200 OK", headers_part)
        self.assertIn("Cache-Control: no-store", headers_part)
        self.assertIn("AnimeForge Studio", body_part)


@unittest.skipUnless(shutil.which("node"), "Node.js is required for JS syntax and runtime tests")
class StudioJavaScriptRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = _extract_studio_script()

    def test_studio_script_has_valid_javascript_syntax(self):
        probe = "const vm=require('vm');let s='';process.stdin.on('data',d=>s+=d);process.stdin.on('end',()=>{new vm.Script(s);});"
        result = subprocess.run(
            ["node", "-e", probe],
            input=self.script,
            text=True,
            capture_output=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)

    def test_studio_runtime_behaviors_with_node_harness(self):
        harness = r"""
const fs = require("fs");
const vm = require("vm");
const assert = require("assert");

const html = fs.readFileSync(process.argv[1], "utf8");
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function makeClassList(el) {
  const set = new Set();
  return {
    add: (...names) => names.forEach(n => set.add(n)),
    remove: (...names) => names.forEach(n => set.delete(n)),
    toggle: (name, force) => {
      if (force === undefined) {
        if (set.has(name)) { set.delete(name); return false; }
        set.add(name); return true;
      }
      if (force) { set.add(name); return true; }
      set.delete(name); return false;
    },
    contains: (name) => set.has(name),
  };
}

function makeCtx(canvas) {
  const strokeCalls = [];
  const fillRectCalls = [];
  const drawImageCalls = [];
  const globalCompositeOps = [];
  let currentComposite = "source-over";
  return {
    _strokeCalls: strokeCalls,
    _fillRectCalls: fillRectCalls,
    _drawImageCalls: drawImageCalls,
    _globalCompositeOps: globalCompositeOps,
    save() {},
    restore() {},
    clearRect() {},
    fillRect(x, y, w, h) { fillRectCalls.push({ x, y, w, h, op: currentComposite, fillStyle: this.fillStyle }); },
    strokeRect() {},
    beginPath() {},
    moveTo() {},
    lineTo() {},
    quadraticCurveTo() {},
    arc() {},
    rect() {},
    ellipse() {},
    fill() {},
    stroke() { strokeCalls.push({ lineWidth: this.lineWidth, alpha: this.globalAlpha, op: currentComposite }); },
    translate() {},
    scale() {},
    setLineDash() {},
    createLinearGradient() { return { addColorStop() {} }; },
    drawImage(img) { drawImageCalls.push({ img, op: currentComposite, alpha: this.globalAlpha }); },
    getImageData() { return { data: new Uint8ClampedArray([99, 215, 189, 255]) }; },
    set globalCompositeOperation(v) { currentComposite = v; globalCompositeOps.push(v); },
    get globalCompositeOperation() { return currentComposite; },
    globalAlpha: 1,
    lineWidth: 1,
    lineCap: "round",
    lineJoin: "round",
    strokeStyle: "#000000",
    fillStyle: "#ffffff",
  };
}

function makeEl(tag, id) {
  const listeners = new Map();
  const children = [];
  let htmlVal = "";
  let textVal = "";
  const el = {
    tagName: (tag || "DIV").toUpperCase(),
    id: id || "",
    value: "",
    get textContent() { return textVal; },
    set textContent(v) { textVal = String(v); },
    get innerHTML() { return htmlVal; },
    set innerHTML(v) { htmlVal = String(v); textVal = htmlVal.replace(/<[^>]*>/g, ""); },
    checked: false,
    disabled: false,
    dataset: {},
    style: {
      setProperty(name, value) { this[name] = String(value); },
      getPropertyValue(name) { return this[name] || ""; },
    },
    width: 960,
    height: 540,
    clientWidth: id === "studioWorkspace" ? 1280 : 900,
    clientHeight: 500,
    scrollLeft: 0,
    scrollTop: 0,
    children,
    classList: makeClassList(),
    setAttribute() {},
    getAttribute() { return null; },
    append(...items) { children.push(...items); },
    scrollIntoView() {},
    setPointerCapture() {},
    getBoundingClientRect() {
      const widths = { studioWorkspace: 1280, drawingToolbar: 54, inspectorResizeHandle: 18 };
      return { left: 0, top: 0, width: widths[id] || 960, height: 540 };
    },
    querySelectorAll() { return []; },
    addEventListener(type, fn) {
      if (!listeners.has(type)) listeners.set(type, []);
      listeners.get(type).push(fn);
    },
    dispatchEvent(type, ev = {}) {
      const event = { target: el, preventDefault() {}, stopPropagation() {}, button: 0, clientX: 0, clientY: 0, pointerId: 1, ...ev };
      for (const fn of listeners.get(type) || []) fn(event);
      if (typeof el["on" + type] === "function") el["on" + type](event);
    },
    click() { if (typeof el.onclick === "function") el.onclick({ preventDefault() {}, stopPropagation() {} }); },
    getContext() {
      if (!el._ctx) el._ctx = makeCtx(el);
      return el._ctx;
    },
  };
  return el;
}

const elements = new Map();
const defaults = {
  projectName: { value: "Untitled animation" },
  colorInput: { value: "#202832" },
  brushPreset: { value: "pencil" },
  sizeInput: { value: "5" },
  stabilizerInput: { value: "20" },
  pressureToggle: { checked: true },
  shapeFill: { checked: false },
  shapeFillColor: { value: "#63d7bd" },
  fillStyle: { value: "solid" },
  fillEndColor: { value: "#245b9b" },
  gradientDirection: { value: "diagonal" },
  canvasBackground: { value: "#ffffff" },
  fpsSelect: { value: "12" },
  layerOpacity: { value: "100" },
  frameExposure: { value: "1" },
  zoomSlider: { value: "100" },
};

function getEl(id) {
  if (!elements.has(id)) {
    const el = makeEl(id === "stageCanvas" ? "canvas" : "div", id);
    if (defaults[id]) Object.assign(el, defaults[id]);
    elements.set(id, el);
  }
  return elements.get(id);
}

const docListeners = new Map();
const storage = new Map();
const context = {
  console,
  Math,
  Number,
  String,
  Boolean,
  Array,
  Object,
  Set,
  Map,
  WeakMap,
  JSON,
  Date,
  Promise,
  Error,
  Uint8ClampedArray,
  performance: { now: () => 100 },
  getComputedStyle: (el) => ({
    paddingLeft: el.style.paddingLeft || "0px",
    paddingRight: el.style.paddingRight || "0px",
    paddingTop: el.style.paddingTop || "0px",
    paddingBottom: el.style.paddingBottom || "0px",
  }),
  setTimeout: () => 1,
  clearTimeout() {},
  requestAnimationFrame: () => 1,
  cancelAnimationFrame() {},
  localStorage: {
    getItem: (k) => storage.has(k) ? storage.get(k) : null,
    setItem: (k, v) => storage.set(k, String(v)),
    removeItem: (k) => storage.delete(k),
  },
  document: {
    activeElement: null,
    documentElement: { dataset: {} },
    getElementById: getEl,
    createElement: (tag) => makeEl(tag),
    querySelectorAll: () => [],
    addEventListener: (type, fn) => {
      if (!docListeners.has(type)) docListeners.set(type, []);
      docListeners.get(type).push(fn);
    },
  },
  window: { innerWidth: 1280, addEventListener() {} },
  Image: function () { this.onload = null; this.onerror = null; this.complete = true; this.naturalWidth = 400; this.naturalHeight = 200; },
};
context.window.document = context.document;
context.window.localStorage = context.localStorage;

// Expose internal hooks right before the IIFE closes to verify state transitions directly.
const instrumented = script.replace(
  'document.documentElement.dataset.animeforgeReady="true";',
  'document.documentElement.dataset.animeforgeReady="true";window.__TEST__={get project(){return project;},set project(v){project=v;},get currentFrame(){return currentFrame;},get activeTool(){return activeTool;},get gridMode(){return gridMode;},get symmetryMode(){return symmetryMode;},get loopPlayback(){return loopPlayback;},get activeInspectorTab(){return activeInspectorTab;},get onion(){return onion;},get zoom(){return zoom;},get recentSwatches(){return recentSwatches;},get selectedStrokeIndices(){return selectedStrokeIndices;},drawStroke,setTool,setInspectorTab,updateZoom,fitStageZoom,setSelection,flipSelectedStrokes,recolorSelectedStrokes,resizeSelectedStrokesToBrush,clearActiveLayer,addFrame,undo,redo,stabilizePoints,normalizeProject,validateProject,rgbToHex,sampleColorAt,mirrorStroke,constrainShapePoint,renderBrushPreview};'
);

vm.runInNewContext(instrumented, context);
const T = context.window.__TEST__;

assert.strictEqual(context.document.documentElement.dataset.animeforgeReady, "true");

// 1. Marker brush renders a multi-point stroke in a single continuous stroke() call (no bead artifacts).
const markerCanvas = makeEl("canvas");
const markerCtx = markerCanvas.getContext("2d");
T.drawStroke(markerCtx, {
  tool: "pencil",
  brushStyle: "marker",
  color: "#e05a6d",
  size: 10,
  points: [{ x: 10, y: 10 }, { x: 40, y: 20 }, { x: 80, y: 30 }, { x: 120, y: 25 }],
});
assert.strictEqual(markerCtx._strokeCalls.length, 1, "Marker stroke should issue one continuous stroke()");

// 2. Zoom expands to 25-400% without min(..., 100%) clamp, and Fit computes viewport-appropriate zoom.
T.updateZoom(300);
assert.strictEqual(T.zoom, 300);
assert.strictEqual(getEl("canvasWrap").style.width, "2880px");
T.updateZoom(10);
assert.strictEqual(T.zoom, 25);
T.fitStageZoom();
assert.ok(T.zoom >= 25 && T.zoom <= 400);

// 3. Grid cycles 0 -> 1 -> 2 -> 0.
assert.strictEqual(T.gridMode, 0);
getEl("gridBtn").click();
assert.strictEqual(T.gridMode, 1);
assert.ok(getEl("gridBtn").textContent.includes("thirds"));
getEl("gridBtn").click();
assert.strictEqual(T.gridMode, 2);
assert.ok(getEl("gridBtn").textContent.includes("48px"));
getEl("gridBtn").click();
assert.strictEqual(T.gridMode, 0);

// 4. Layer opacity syncs across all frames and supports undo.
T.addFrame(false);
assert.strictEqual(T.project.frames.length, 2);
getEl("layerOpacity").dispatchEvent("pointerdown");
getEl("layerOpacity").value = "40";
getEl("layerOpacity").dispatchEvent("input");
getEl("layerOpacity").dispatchEvent("change");
assert.strictEqual(T.project.frames[0].layers[0].opacity, 0.4);
assert.strictEqual(T.project.frames[1].layers[0].opacity, 0.4);
T.undo();
assert.strictEqual(T.project.frames[0].layers[0].opacity, 1);
assert.strictEqual(T.project.frames[1].layers[0].opacity, 1);

// 5. Selection Flip H/V, recolor, resize, and clearActiveLayer work and preserve v1 validity.
const activeLayer = T.project.frames[T.currentFrame].layers[0];
activeLayer.strokes.push({
  tool: "pencil",
  color: "#202832",
  size: 5,
  brushStyle: "pencil",
  points: [{ x: 100, y: 100 }, { x: 200, y: 140 }],
});
T.setSelection([0]);
assert.strictEqual(getEl("selectionInfo").textContent, "1 stroke selected");
T.flipSelectedStrokes("h");
const flippedPts = activeLayer.strokes[0].points;
assert.strictEqual(Math.round(flippedPts[0].x), 200);
assert.strictEqual(Math.round(flippedPts[1].x), 100);
getEl("colorInput").value = "#e05a6d";
T.recolorSelectedStrokes();
assert.strictEqual(activeLayer.strokes[0].color, "#e05a6d");
getEl("sizeInput").value = "14";
T.resizeSelectedStrokesToBrush();
assert.strictEqual(activeLayer.strokes[0].size, 14);
assert.strictEqual(T.validateProject(T.normalizeProject(T.project)), true);

// 6. Eyedropper samples rendered pixel color and updates active colour + swatches.
const sampled = T.sampleColorAt({ x: 50, y: 50 }, false);
assert.strictEqual(sampled, "#63d7bd");
assert.strictEqual(getEl("colorInput").value, "#63d7bd");
assert.strictEqual(T.recentSwatches[0], "#63d7bd");

// 7. Real-time eraser preview composites in drawFrameInto without mutating cached layer strokes, and clearActiveLayer clears unlocked layer.
const stage = getEl("stageCanvas");
T.setTool("eraser");
stage.dispatchEvent("pointerdown", { clientX: 120, clientY: 120 });
stage.dispatchEvent("pointermove", { clientX: 150, clientY: 120 });
assert.strictEqual(activeLayer.strokes.length, 1);
stage.dispatchEvent("pointerup", { clientX: 150, clientY: 120 });
assert.strictEqual(activeLayer.strokes.length, 2);
T.clearActiveLayer();
assert.strictEqual(T.project.frames[T.currentFrame].layers[0].strokes.length, 0);
T.undo();
assert.strictEqual(T.project.frames[T.currentFrame].layers[0].strokes.length, 2);

// 8. Reference image bottom-right corner handle resizes proportionally by default.
T.project.references.push({
  id: "ref-1", name: "guide", dataUrl: "data:image/jpeg;base64,AAAA",
  assetWidth: 400, assetHeight: 200, x: 100, y: 100, width: 200, height: 100,
  opacity: 0.35, visible: true, locked: false, flipX: false,
});
T.setTool("reference");
assert.strictEqual(T.activeInspectorTab, "scene");
stage.dispatchEvent("pointerdown", { clientX: 300, clientY: 200 });
stage.dispatchEvent("pointermove", { clientX: 400, clientY: 280 });
stage.dispatchEvent("pointerup", { clientX: 400, clientY: 280 });
assert.strictEqual(T.project.references[0].width, 300);
assert.strictEqual(T.project.references[0].height, 150);

// 9. Symmetry mirror mode creates a mirrored v1 stroke on finish, and Shift constrains shapes.
T.setInspectorTab("layers");
assert.strictEqual(T.activeInspectorTab, "layers");
T.setTool("pencil");
assert.strictEqual(T.activeInspectorTab, "draw");
assert.strictEqual(T.symmetryMode, 0);
getEl("symmetryBtn").click();
assert.strictEqual(T.symmetryMode, 1);
const symLayer = T.project.frames[T.currentFrame].layers[0];
const beforeCount = symLayer.strokes.length;
stage.dispatchEvent("pointerdown", { clientX: 200, clientY: 150 });
stage.dispatchEvent("pointermove", { clientX: 240, clientY: 190 });
stage.dispatchEvent("pointerup", { clientX: 240, clientY: 190 });
assert.strictEqual(symLayer.strokes.length, beforeCount + 2);
assert.strictEqual(Math.round(symLayer.strokes[beforeCount + 1].points[0].x), 960 - 200);
assert.strictEqual(T.validateProject(T.normalizeProject(T.project)), true);

// 10. Shift shape constraint snaps rectangle to square & brush preview renders.
const sq = T.constrainShapePoint("rectangle", { x: 100, y: 100 }, { x: 180, y: 130 }, true);
assert.strictEqual(sq.x - 100, sq.y - 100);
T.renderBrushPreview();
assert.ok(getEl("brushPreviewCanvas").getContext("2d")._strokeCalls.length >= 1);

// 11. Loop toggle and timeline scrubber update state.
assert.strictEqual(T.loopPlayback, true);
getEl("loopBtn").click();
assert.strictEqual(T.loopPlayback, false);
getEl("frameScrubber").value = "0";
getEl("frameScrubber").dispatchEvent("input");
assert.strictEqual(T.currentFrame, 0);

console.log("ALL_JS_RUNTIME_CHECKS_PASSED");
"""
        index_path = str(studio_directory() / "index.html")
        result = subprocess.run(
            ["node", "-e", harness, index_path],
            text=True,
            capture_output=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, msg=f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}")
        self.assertIn("ALL_JS_RUNTIME_CHECKS_PASSED", result.stdout)


if __name__ == "__main__":
    unittest.main()
