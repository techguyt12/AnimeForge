import unittest
from pathlib import Path


class DrawingStudioFeatureTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.source = (self.root / "stickmotion" / "studio_ui" / "index.html").read_text(encoding="utf-8")

    def test_v03_project_schema_is_retained(self):
        self.assertIn('SCHEMA = "animeforge.drawing-project", VERSION = 1', self.source)
        self.assertIn('data.schema_version!==VERSION', self.source)

    def test_pressure_is_optional_and_validated(self):
        self.assertIn('point.pressure!==undefined', self.source)
        self.assertIn('point.pressure>1', self.source)

    def test_frame_exposure_is_validated_and_used(self):
        self.assertIn('frame.duration<1', self.source)
        self.assertIn('frame.duration>48', self.source)
        self.assertIn('project.frames[currentFrame].duration||1', self.source)

    def test_mobile_properties_drawer_is_present(self):
        self.assertIn('inspector.mobile-open', self.source)
        self.assertIn('aria-expanded', self.source)

    def test_local_recovery_is_browser_local(self):
        self.assertIn('localStorage.setItem(RECOVERY_KEY,raw)', self.source)
        self.assertIn('localStorage.getItem(RECOVERY_KEY)', self.source)
        self.assertIn('offerLocalRecovery()', self.source)

    def test_lasso_and_multi_selection_are_available(self):
        self.assertIn('data-tool="lasso"', self.source)
        self.assertIn('function finishLasso()', self.source)
        self.assertIn('e.shiftKey', self.source)
        self.assertIn('function setSelection(indices)', self.source)

    def test_layer_groups_are_persisted_and_rendered(self):
        self.assertIn('groups:[]', self.source)
        self.assertIn('function addGroup()', self.source)
        self.assertIn('function groupForLayer(layer)', self.source)
        self.assertIn('group.collapsed', self.source)

    def test_layer_blend_modes_and_lock_are_available(self):
        self.assertIn('blendMode', self.source)
        self.assertIn('layer.locked', self.source)
        self.assertIn('"multiply"', self.source)
        self.assertIn('"screen"', self.source)

    def test_safe_merge_down_is_restricted(self):
        self.assertIn('function mergeLayerDown()', self.source)
        self.assertIn('without eraser strokes', self.source)
        self.assertIn('at.groupId===below.groupId', self.source)

    def test_filled_geometric_shapes_are_supported(self):
        self.assertIn('id="shapeFill"', self.source)
        self.assertIn('stroke.filled', self.source)
        self.assertIn('fillColor', self.source)

    def test_old_projects_are_normalized_on_import(self):
        self.assertIn('function normalizeProject(data)', self.source)
        self.assertIn('const data=normalizeProject(JSON.parse(raw))', self.source)

    def test_brush_presets_and_stabilizer_are_available(self):
        self.assertIn('id="brushPreset"', self.source)
        self.assertIn('value="ink"', self.source)
        self.assertIn('value="marker"', self.source)
        self.assertIn('id="stabilizerInput"', self.source)
        self.assertIn('function stabilizePoints(points,strength)', self.source)
        self.assertIn('activeStroke.points=stabilizePoints', self.source)

    def test_gradient_fill_and_canvas_background_are_available(self):
        self.assertIn('id="fillStyle"', self.source)
        self.assertIn('value="gradient"', self.source)
        self.assertIn('function makeShapeFill(ctx,stroke,a,b)', self.source)
        self.assertIn('createLinearGradient', self.source)
        self.assertIn('id="canvasBackground"', self.source)
        self.assertIn('project.canvas.background=$("canvasBackground").value', self.source)

    def test_duplicate_layer_preserves_order_across_all_frames(self):
        self.assertIn('id="duplicateLayerBtn"', self.source)
        self.assertIn('function duplicateLayer()', self.source)
        self.assertIn('frame.layers.splice(index+1,0,copy)', self.source)
        self.assertIn('copy.id=newId', self.source)

    def test_current_frame_png_export_is_available(self):
        self.assertIn('id="exportFrameBtn"', self.source)
        self.assertIn('canvas.toBlob(blob=>', self.source)
        self.assertIn('image/png', self.source)

    def test_optional_brush_and_gradient_fields_are_validated(self):
        self.assertIn('stroke.brushStyle!==undefined', self.source)
        self.assertIn('stroke.stabilizer!==undefined', self.source)
        self.assertIn('stroke.fillType!==undefined', self.source)
        self.assertIn('stroke.gradientDirection!==undefined', self.source)
        self.assertIn('Canvas background must be a six-digit hex colour.', self.source)

    def test_brush_and_gradient_example_contains_valid_optional_fields(self):
        import json
        example = json.loads((self.root / "examples" / "brush_and_gradient_lab.animeforge.json").read_text(encoding="utf-8"))
        self.assertEqual(example["schema_version"], 1)
        strokes = example["frames"][0]["layers"][0]["strokes"]
        self.assertEqual({"pencil", "ink", "marker"}, {stroke.get("brushStyle") for stroke in strokes if stroke["tool"] == "pencil"})
        gradient = next(stroke for stroke in strokes if stroke.get("fillType") == "gradient")
        self.assertEqual(gradient["gradientDirection"], "diagonal")
        self.assertTrue(example["canvas"]["background"].startswith("#"))

    def test_bounded_layer_raster_cache_is_present(self):
        self.assertIn('LAYER_CACHE_LIMIT_BYTES = 24 * 1024 * 1024', self.source)
        self.assertIn('function getLayerBitmap(layer)', self.source)
        self.assertIn('function invalidateLayerBitmap(layer)', self.source)
        self.assertIn('function clearLayerBitmapCache()', self.source)
        self.assertIn('perf.cacheEvictions++', self.source)
        self.assertIn('ctx.drawImage(bitmap,0,0)', self.source)
        self.assertNotIn('drawLayerToScratch(layer)', self.source)

    def test_layer_cache_is_invalidated_after_pixel_edits(self):
        self.assertIn('layer.strokes.push(activeStroke);invalidateLayerBitmap(layer)', self.source)
        self.assertIn('if(moved){invalidateLayerBitmap(layerNow())', self.source)
        self.assertIn('selectionDrag.moved=true;invalidateLayerBitmap(layer);renderStage()', self.source)
        self.assertIn('invalidateLayerBitmap(layer);setSelection([]);markDirty()', self.source)
        self.assertIn('below.strokes=below.strokes.concat(at.strokes)', self.source)
        self.assertIn('clearLayerBitmapCache();clearReferenceImageCache();project=normalizeProject(hydrateHistorySnapshot(raw))', self.source)

    def test_render_performance_diagnostics_are_available(self):
        self.assertIn('id="renderPerf"', self.source)
        self.assertIn('window.__ANIMEFORGE_PERF__', self.source)
        self.assertIn('averageRenderMs', self.source)
        self.assertIn('cacheBytes:layerCacheBytes', self.source)

    def test_timeline_thumbnails_reuse_bounded_layer_cache(self):
        self.assertIn('const FRAME_THUMB_LIMIT_BYTES = 4 * 1024 * 1024', self.source)
        self.assertIn('function getFrameThumbnail(frame)', self.source)
        self.assertIn('try{canvas=new OffscreenCanvas(FRAME_THUMB_WIDTH,FRAME_THUMB_HEIGHT)', self.source)
        self.assertIn('if(!ctx){canvas=document.createElement("canvas")', self.source)
        self.assertIn('const bitmap=getLayerBitmap(layer)', self.source)
        self.assertIn('function invalidateAllFrameThumbnails()', self.source)
        self.assertIn('thumbnailCacheBytes:frameThumbBytes', self.source)
        self.assertIn('function thumbForFrame(frameIndex,canvas)', self.source)
        thumb_fn = self.source.split('function thumbForFrame(frameIndex,canvas)', 1)[1].split('function ensureFrameThumbObserver', 1)[0]
        self.assertNotIn('drawStroke(', thumb_fn)

    def test_timeline_thumbnails_are_lazy_for_offscreen_frames(self):
        self.assertIn('new IntersectionObserver(entries=>', self.source)
        self.assertIn('root:$("framesStrip")', self.source)
        self.assertIn('rootMargin:"180px 240px"', self.source)
        self.assertIn('frameThumbObserver.observe(thumb)', self.source)
        self.assertIn('frameThumbObserver.unobserve(canvas)', self.source)

    def test_timeline_frames_can_be_reordered(self):
        self.assertIn('card.draggable=!playing', self.source)
        self.assertIn('card.addEventListener("dragstart"', self.source)
        self.assertIn('card.addEventListener("drop"', self.source)
        self.assertIn('function moveFrame(from,to)', self.source)
        self.assertIn('moveFrame(currentFrame,currentFrame-1)', self.source)
        self.assertIn('moveFrame(currentFrame,currentFrame+1)', self.source)
        self.assertIn('if(e.altKey&&e.key==="ArrowLeft")', self.source)
        self.assertIn('id="moveFrameLeftBtn"', self.source)
        self.assertIn('id="moveFrameRightBtn"', self.source)
        self.assertIn('function renderMeta(){$("moveFrameLeftBtn").disabled=currentFrame<=0', self.source)

    def test_frame_reorder_keeps_visual_thumbnail_cache(self):
        self.assertIn('markDirty(false,false);renderAll();toast(`Frame moved to position', self.source)
        self.assertIn('invalidateFrameThumbnail(removedFrame)', self.source)


    def test_project_limits_are_checked_before_import_and_before_save(self):
        for declaration in [
            "const MAX_FRAMES = 2000",
            "const MAX_PROJECT_FILE_BYTES = 32 * 1024 * 1024",
            "const MAX_LAYERS_PER_FRAME = 200",
            "const MAX_FRAME_LAYER_CELLS = 40000",
            "const MAX_TOTAL_STROKES = 25000",
            "const MAX_TOTAL_POINTS = 400000",
        ]:
            self.assertIn(declaration, self.source)

        import_handler = self.source.split('$("openProjectInput").onchange', 1)[1].split('$("newProjectBtn").onclick', 1)[0]
        self.assertIn("file.size>MAX_PROJECT_FILE_BYTES", import_handler)
        self.assertLess(import_handler.index("file.size>MAX_PROJECT_FILE_BYTES"), import_handler.index("file.text()"))
        self.assertIn("totalStrokes+=layer.strokes.length", self.source)
        self.assertIn("totalPoints+=stroke.points.length", self.source)
        self.assertIn("frameLayerCells+=frame.layers.length", self.source)

        add_frame = self.source.split("function addFrame(", 1)[1].split("function moveFrame(", 1)[0]
        self.assertIn("project.frames.length>=MAX_FRAMES", add_frame)
        save_handler = self.source.split("function saveProject()", 1)[1].split('$("projectName").oninput', 1)[0]
        self.assertIn("validateProject(project)", save_handler)

    def test_layer_creation_obeys_document_layer_budget(self):
        add_layer = self.source.split("function addLayer()", 1)[1].split("function duplicateLayer()", 1)[0]
        duplicate_layer = self.source.split("function duplicateLayer()", 1)[1].split("function", 2)[0]
        self.assertIn("MAX_LAYERS_PER_FRAME", add_layer)
        self.assertIn("MAX_FRAME_LAYER_CELLS", add_layer)
        self.assertIn("MAX_FRAME_LAYER_CELLS", duplicate_layer)


if __name__ == "__main__":
    unittest.main()
