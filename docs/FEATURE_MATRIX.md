# AnimeForge feature matrix

This file distinguishes features that are implemented in the current source from future plans. A feature is not considered implemented merely because it appears in a roadmap, concept image, or product description.

## Implemented in v0.9.1

- Browser-based local drawing studio with a 960 × 540 canvas.
- Responsive Studio header with the packaged AnimeForge mark and wordmark, grouped project actions, prominent Save and a compact PNG / PNG-sequence / WebM export menu.
- Built-in eight-frame bouncing-ball starter project with separate ground and character layers.
- Vector Pencil, Ink Pen and Marker presets.
- Optional pressure sampling from supported stylus input.
- Freehand path stabilisation from 0–80%, applied when a stroke is completed.
- Eraser, line, rectangle and ellipse tools.
- Solid and linear-gradient shape fills.
- Editable canvas background colour.
- Stroke selection, lasso, move, resize, copy, paste, duplicate and delete.
- Layers with visibility, lock, opacity, blend modes and flat logical groups.
- Resizable desktop Inspector with a keyboard-accessible separator, saved width preference and retained mobile drawer behavior.
- Multi-layer timeline with one row per drawing layer, shared frame ruler, populated/empty cel indicators, exposure-width columns, synchronized playhead/selection, keyboard frame/track navigation, visibility/lock/reorder controls and a scrollable, resizable track area. Rows are derived from the existing shared layer IDs and frame holds; no project-format change is required.
- Add, duplicate, reorder, delete and safe merge-down layers. Layer IDs/order remain consistent across frames.
- Frame timeline, frame exposure, onion skin, playback, undo/redo and frame reorder by desktop drag-and-drop, keyboard shortcuts or Earlier/Later controls. Shift-click selects a range and Ctrl/⌘-click toggles frames from the ruler or any cel row. The playhead and frame selection stay synchronized across all layer rows; playback keeps only its current frame selected. Hold changes apply to the active frame or all selected frames. Duplicate, group-reorder, delete, clear the active layer and multi-frame hold changes are undoable batch edits.
- Browser-local draft recovery with a versioned recovery envelope, project identity, saved-time display and explicit warnings when an older backup is retained; project JSON import/export, current-frame PNG export, PNG-sequence ZIP export with timing manifest, and WebM export.
- Still-image reference import (PNG/JPEG/WebP), compressed to bounded JPEG data in the project, with move, fit, position/size, opacity, horizontal flip, lock, visibility and remove controls. Reference images remain non-exporting guides behind artwork.
- Undo/redo history stores reference metadata separately from shared image assets to avoid duplicating encoded image data in every history snapshot.
- StickMotion procedural animation engine and command-line tools.
- Bounded per-layer raster cache (24 MiB) and frame-thumbnail cache (4 MiB), with LRU eviction, targeted invalidation and lazy near-viewport thumbnail rendering.
- PNG-sequence export renders cloned project snapshots without accessing the live layer bitmap cache; temporary export canvases are cleared and released on both success and failure.
- Live render-time indicator and developer diagnostics for layer and thumbnail caches.

## Not yet implemented

- Independent per-layer exposure durations; raster brush engine, pressure tilt/azimuth response, texture brushes, smudge, blur and flood fill.
- Clipping masks, alpha lock, nested layer groups and full raster cel workflow.
- Video references, rotoscoping and animated reference sequences. Still-image tracing references are implemented.
- Audio tracks, waveform tools, voice recording, sound mixing and lip-sync.
- Character rigging, bone constraints, inverse kinematics and motion paths inside the drawing studio.
- Prompt-based AI Director, model management, local image generation, external AI provider configuration and cloud rendering.
- Public REST API, SDKs, MCP server and plugin marketplace.
- Native Android and desktop packages.

## Verification notes

The Playwright browser suite exercises frame range/toggle selection, navigation and holds, batch edits with single-step undo/redo, multi-layer cel-track states, computed layer-control and responsive header/timeline styles at 1920, 1366 and 900 pixels, PNG download/menu behavior, PNG-sequence ZIP/manifest/image content, cache isolation and failed-export cleanup. The full Python suite validates project structures and deterministic engine behaviour. The editor JavaScript is also checked with Node's syntax checker. Real stylus behaviour, memory use and rendering performance still require testing on physical devices. The 4 GB minimum and 16 GB enhanced tier are targets, not certified requirements.
