import re
import unittest
from pathlib import Path


class ReferenceImageTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.source = (root / "stickmotion" / "studio_ui" / "index.html").read_text(encoding="utf-8")

    def test_project_schema_adds_optional_reference_collection(self):
        self.assertIn('references:[]', self.source)
        self.assertIn('if(!Array.isArray(data.references))data.references=[]', self.source)
        self.assertIn('function normalizeProject(data)', self.source)

    def test_project_normalizer_is_unique_and_keeps_legacy_projects_compatible(self):
        # Two function declarations with the same name silently override one another in JavaScript.
        # Keep the only normalizer as the one which supplies the optional references collection.
        self.assertEqual(self.source.count("function normalizeProject(data)"), 1)
        normalizer = self.source.split("function normalizeProject(data)", 1)[1].split("function registerReferenceAssets", 1)[0]
        self.assertIn("if(!Array.isArray(data.references))data.references=[]", normalizer)
        self.assertIn("if(!Array.isArray(data.groups))data.groups=[]", normalizer)

    def test_reference_import_is_available_for_common_image_formats(self):
        self.assertIn('id="importReferenceBtn"', self.source)
        self.assertIn('accept="image/png,image/jpeg,image/webp"', self.source)
        self.assertIn('function importReferenceFile(file)', self.source)
        self.assertIn('Maximum of 8 reference images', self.source)

    def test_reference_images_are_stored_with_project_and_size_limited(self):
        self.assertIn('referenceAssetStore.set(ref.id,dataUrl)', self.source)
        self.assertIn('Reference images exceed the project storage limit.', self.source)
        self.assertIn('ref.dataUrl.length>900000', self.source)
        self.assertIn('total>1250000', self.source)
        self.assertIn('decodedPixels>8000000', self.source)
        self.assertIn('referencePixels>8000000', self.source)
        self.assertIn('referenceIds.has(ref.id)', self.source)

    def test_reference_images_render_behind_artwork(self):
        render_stage = self.source.split('function renderStage()', 1)[1].split('function thumbForFrame', 1)[0]
        self.assertLess(render_stage.index('drawReferenceImages(stageCtx)'), render_stage.index('drawFrameInto(stageCtx,currentFrame,1,false)'))
        draw_frame = self.source.split('function drawFrameInto(ctx,index,alpha=1,includeBackground=true)', 1)[1].split('function strokeBounds', 1)[0]
        self.assertNotIn('drawReferenceImages', draw_frame)

    def test_reference_images_are_excluded_from_frame_exports(self):
        self.assertIn('drawFrameInto(ctx,currentFrame,1,true)', self.source)
        self.assertIn('drawFrameInto(ctx,i,1,true)', self.source)
        self.assertIn('Reference images are deliberately not part of drawFrameInto', self.source)

    def test_reference_images_can_be_moved_locked_hidden_and_flipped(self):
        self.assertIn('data-tool="reference"', self.source)
        self.assertIn('if(activeTool==="reference")', self.source)
        self.assertIn('function hitReference(point)', self.source)
        self.assertIn('ref.locked', self.source)
        self.assertIn('id="referenceFlipX"', self.source)
        self.assertIn('function fitReference(ref)', self.source)
        self.assertIn('if(!ref.visible)referenceImageCache.delete(ref.id)', self.source)

    def test_reference_image_undo_does_not_duplicate_encoded_assets(self):
        self.assertIn('function historySnapshot()', self.source)
        self.assertIn('delete metadata.dataUrl', self.source)
        self.assertIn('function hydrateHistorySnapshot(raw)', self.source)
        self.assertIn('function pruneReferenceAssetStore()', self.source)
        self.assertIn('undoStack.push(historySnapshot())', self.source)

    def test_reference_cache_is_rebuilt_when_project_changes(self):
        self.assertIn('function clearReferenceImageCache()', self.source)
        self.assertIn('function registerReferenceAssets(data)', self.source)
        self.assertIn('referenceAssetStore.clear();registerReferenceAssets(data)', self.source)


if __name__ == "__main__":
    unittest.main()
