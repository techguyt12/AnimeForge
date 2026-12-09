# Changelog

## Unreleased — Server hardening and CI

- Local studio server now sends a Content-Security-Policy, `X-Content-Type-Options`, `Referrer-Policy` and `Cache-Control: no-store` (so a restarted studio never serves a stale UI).
- `stickmotion studio` warns when started with a non-loopback `--host`, because the studio has no login.
- Added GitHub Actions CI (Python 3.10/3.12/3.13 tests plus a JavaScript syntax check of the studio page).
- Added server tests: headers, path-traversal rejection, loopback detection and "no external resources" guard.
- Fixed a layout bug: at common laptop sizes (e.g. 1280×720) the canvas overflowed its row and covered the timeline buttons and left toolbar. The workspace row is now constrained so the stage scrolls instead of overlapping.
- The canvas now auto-fits the window on load and when resizing (until you move the zoom control yourself).
- Added optional real-browser smoke tests (Playwright, skipped when not installed): draw, add frame, import reference, export PNG, save project, no console/CSP errors, and a canvas-never-covers-timeline check at four screen sizes. CI runs them in a separate job.
- Fixed WebM export: it could download an empty 0-byte file and still report success, could leave the button stuck on "Rendering…" after an error, and could drop the final frame. It now requests each frame explicitly, keeps the last frame long enough to record, always restores the button, and shows a clear message instead of saving an empty file. A new browser test checks the output is a real WebM file.
- Verified in headless Chromium that the security policy does not block drawing, reference import or PNG/project export. Real-device (touch/stylus) behaviour is still untested.

## 0.9.1 — Project recovery reliability

- Added a stable optional `project_id`; legacy v1 project files receive one during import without changing the project schema version.
- Wrapped browser recovery drafts in a versioned envelope with an explicit save timestamp while retaining support for older raw-project recovery entries.
- When a draft exceeds the 1.5 MiB browser-recovery limit, the previous valid backup is retained and a small status record identifies the newer project that could not be saved locally.
- Recovery prompts now show the retained project's name and save time and clearly distinguish an earlier version of the same project from a different, older project.
- Corrected the Save project status so it no longer claims a local backup was kept when browser recovery failed.
- Added regression tests for project identity, old recovery compatibility, oversized-draft warnings and recovery-status handling.
- No third-party runtime dependencies added.

## 0.9.0 — Reference image workflow

- Added import for PNG, JPEG and WebP still-image references. Large imports are downscaled to a maximum 1600-pixel edge and JPEG-compressed for a bounded project footprint.
- Added a reference list with visibility, lock, selection and removal controls.
- Added on-canvas move using the Reference tool (`R`), numeric position and size fields, opacity adjustment, horizontal flip and Fit Canvas.
- Reference images render behind artwork in the editing canvas and are intentionally excluded from frame thumbnails, PNG exports and WebM exports.
- Added optional top-level `references` to the existing v1 project format; old projects without the field still import. Projects support up to 8 references, a bounded aggregate encoded-image size and an 8-million-source-pixel decoded-memory budget (about 32 MiB of RGBA pixels).
- Undo history stores reference metadata and keeps the image bytes in a shared asset map, avoiding a full base64 copy in each undo snapshot.
- Added reference import, persistence, validation, rendering-order and history-memory regression tests.
- Fixed a duplicate project-normalizer declaration that could override the legacy-project reference defaults; added a regression test to keep the normalizer unique.
- No third-party runtime dependency added.

## 0.8.0 — Timeline rendering and frame reordering

- Added a bounded 4 MiB LRU cache for timeline frame thumbnails.
- Timeline thumbnails now reuse the existing per-layer raster cache instead of replaying every vector stroke into a separate scratch canvas.
- Added lazy thumbnail rasterisation through `IntersectionObserver`, rendering cards near the visible timeline and deferring off-screen cards. Browsers without `IntersectionObserver` retain the synchronous fallback.
- Added desktop drag-and-drop frame reordering, `Alt+Left` / `Alt+Right` shortcuts and Earlier / Later controls in Frame properties.
- Preserved frame objects and their thumbnail cache when frames are reordered; deleted-frame thumbnail entries are removed.
- Added thumbnail cache hit/miss/eviction and memory estimate counters to `window.__ANIMEFORGE_PERF__.snapshot()`.
- Kept project schema version 1; existing v0.3–v0.7 projects remain compatible.
- Added timeline cache and reorder regression tests.
- No third-party runtime dependencies added.

## 0.7.0 — Layer raster caching and render diagnostics

- Added a bounded 24 MiB least-recently-used bitmap cache for clean vector layers.
- Reuses cached layer bitmaps for stage rendering, onion-skin previews and frame thumbnails instead of replaying every vector stroke on every redraw.
- Added targeted cache invalidation after stroke creation, movement/resizing, deletion, duplication, paste and merge; project replacement and undo/redo clear stale cache objects.
- Uses `OffscreenCanvas` for cache surfaces when available, with a normal HTML canvas fallback.
- Added live render timing and cache diagnostics, including `window.__ANIMEFORGE_PERF__.snapshot()` for detailed counters.
- Kept the drawing-project schema at version 1; no project migration is required.
- Added cache regression tests and updated performance documentation.

## 0.6.0 — Brush controls and layer duplication

- Added Pencil, Ink Pen and Marker vector brush presets.
- Added optional path stabilisation for freehand pencil and eraser strokes, retaining endpoint positions and pressure values.
- Added solid and linear-gradient shape fills with horizontal, vertical and diagonal directions.
- Added editable canvas background colour, persisted in the existing project document.
- Added duplicate-layer operation across every frame, preserving layer identity/order invariants and frame-specific artwork.
- Added current-frame PNG export.
- Extended project validation for the new optional stroke properties while retaining project schema version 1.
- Updated feature documentation and regression tests.

## 0.5.0 — Drawing tools and layer organisation

- Added polygon lasso selection and Shift-click multi-selection.
- Added multi-stroke move, resize, copy, paste, duplicate and delete.
- Added filled rectangle and ellipse options.
- Added editable layer lock, blend modes, visibility and opacity.
- Added logical layer groups with visibility, collapse, rename and per-layer assignment.
- Added layer reorder and safe merge-down for compatible layers.
- Kept drawing-project schema version 1 and normalised optional v0.3/v0.4 layer properties on import.
- Expanded regression tests and updated the project guide.

## 0.4.0 — Drawing Studio workflow improvements

- Added a stroke selection/move tool for the active layer.
- Added selected-stroke duplicate and delete actions plus keyboard shortcuts.
- Added smoother freehand rendering using quadratic curve segments.
- Added optional pen-pressure width when the browser reports stylus pressure.
- Added per-frame exposure controls and made playback, timeline duration and WebM export honour exposure.
- Added debounced local browser draft recovery with a recovery prompt after reload.
- Added a responsive Properties drawer for narrow screens.
- Kept the v1 JSON project format compatible with v0.3 projects; pressure is optional and duration defaults to one frame.
- Added documentation for feature status, privacy of local recovery and the feedback loop.

## 0.3.0 — Drawing Studio alpha

- Added a browser-based local Drawing Studio launched with `stickmotion studio`.
- Added pencil, eraser, line, rectangle and ellipse drawing tools.
- Added brush colour and size settings.
- Added vector-stroke layers with visibility, opacity and rename support.
- Added frame insertion, duplication, deletion and selection.
- Added onion-skin preview, playback and keyboard frame stepping.
- Added undo/redo, versioned project JSON import/export and browser WebM export.
- Added local-only HTTP serving and packaged the UI as Python package data.

## 0.2.0 — Expressive StickMotion

- Improved walk/run cycles, jump anticipation and landing, and expressive action poses.
- Added crouch, celebrate, talk, blinking and face movement.
- Added scrub-able preview timeline and stronger scene validation.
- Kept rendering deterministic and frame-by-frame.

## 0.1.0 — Initial StickMotion prototype

- Added JSON scene model, deterministic pose evaluation and SVG rendering.
- Added basic procedural actions and a simple text-to-action director.
