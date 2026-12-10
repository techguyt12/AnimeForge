# AnimeForge architecture direction

## Product rule

Manual editing is the foundation. AI is an optional director operating on the same editable document model. An AI-generated result must not be an opaque video-only artifact when the user expects to continue editing it.

## Current v0.9 architecture

- `stickmotion/` contains the deterministic procedural animation model, limited text director and SVG renderer.
- `stickmotion/studio_ui/index.html` is the browser Drawing Studio packaged as Python package data.
- `stickmotion/studio.py` serves the UI from localhost only.
- The studio owns a versioned vector-stroke document (`animeforge.drawing-project`, version 1).
- Drawing strokes are smoothed at render time; optional point pressure is recorded for stylus input.
- Per-frame `duration` is the exposure length in frames at project FPS and is used by playback and WebM export.
- PNG-sequence export renders a stable project snapshot into a ZIP of full-size frames plus `animeforge-sequence.json`, preserving FPS and per-frame exposure metadata. A separate temporary-canvas path renders snapshot strokes without reading or evicting the live Studio layer bitmap cache; export cleanup releases canvas and blob references on failure. Reference guides remain excluded, matching other artwork exports.
- The timeline derives one track row per shared layer ID and order from the existing frame snapshots; no project-format migration is needed. Each row shows a populated or empty cel at every frame, while frame holds are represented by shared proportional column widths because exposure duration belongs to the frame. Layer selection, visibility, lock and order controls operate on the existing project layer model. Independent exposure duration per layer is not supported.
- Timeline ruler and cel cells share frame selection. Range and Ctrl/⌘ toggling work from either the ruler or any layer row; arrow keys move across frames and between tracks. The current frame is highlighted across every row during navigation and playback. The scrollable track grid can be resized vertically, with the height preference stored in browser localStorage. See the [multi-layer timeline visual draft](design/multi-layer-timeline-draft.svg).
- Frame hold edits target the active frame or explicit multi-selection. Duplicate, group-reorder, delete, clear-layer and multi-frame hold operations are recorded as one project-wide undo step.
- Selection supports lasso and multi-selection, move/resize, copy/paste and duplicate/delete on the active layer.
- Local draft recovery is stored in browser `localStorage`, with an explicit recovery prompt. It is not cloud sync and is not a durable backup.
- Project import/export is explicit. There is no cloud account, API key or AI inference in this release.
- Clean vector layers are rasterised to a bounded 24 MiB LRU cache for preview, onion skin and thumbnails; editable vector strokes remain authoritative.
- Still-image references are optional project assets rendered behind artwork in the editing stage only; exporters intentionally omit them. Compressed image data is stored once in a shared asset map for undo history so history entries contain only reference metadata.

## Procedural scene engine

- `stickmotion/model.py` validates scene structure and action parameters before evaluation; known motion values must be finite and within bounded ranges.
- Walk and run actions preserve the existing smoothstep travel curve by default and may select `linear`, `ease_in`, `ease_out` or `ease_in_out` with `params.travel_easing`.
- Walk and run actions accept `params.gait_phase` as a cycle fraction. This varies or synchronizes actor gait without changing travel distance or action duration.
- `pose_at` and `sample_action` remain deterministic and reject non-finite time or motion inputs instead of producing invalid SVG coordinates.

## Planned shared core boundaries

1. **Document model** — stable IDs for projects, scenes, layers, frames, drawings, cels, assets and audio clips.
2. **Drawing core** — vector paths and later raster/pressure-sensitive brushes.
3. **Timeline core** — frame exposure, keyframes, tracks, timing and playback.
4. **Rig/motion core** — skeletons, constraints, IK and reusable motion clips.
5. **Renderer** — deterministic render at a requested frame/time; can stream frames without keeping the full movie in memory.
6. **AI Director adapter** — translates user prompts into validated document operations. It should not mutate files directly or bypass undo/approval.
7. **Provider adapters** — common interface for local inference servers and remote APIs. Provider secrets are held in an OS credential store or user-selected secret manager, never embedded in project JSON.
8. **Developer interface** — a versioned local API first, then Python SDK and MCP tools.

## AI safety and editability requirements

- AI-generated changes are previewed as a diff/operation list before application where practical.
- Every accepted AI change is undoable.
- AI requests have explicit model/provider selection and user-visible cost/network status.
- Keys never appear in logs, exported project files, generated source files or MCP tool results.
- Local models are optional; phones may use a user-controlled computer/server for heavy inference.
- Generated assets retain source/provider/model metadata when available.

## Performance requirements

- Prefer vector and command/stroke representations while authoring.
- Rasterize only the active frame/layer or visible preview region where possible.
- Use bounded caches and frame streaming for exports.
- Benchmark memory and frame latency on physical 4 GB, 8 GB and 16 GB devices before publishing minimum specs.
- Keep AI inference outside the editor's critical drawing loop.


## v0.7 rendering cache

- The editor retains editable vector strokes as the source of truth. It does not replace the project format with raster layers.
- Each clean layer may have a cached transparent bitmap. The renderer reuses that bitmap in the main canvas, onion-skin passes and frame thumbnails.
- Cache entries use a least-recently-used policy with a fixed 24 MiB budget. Eviction changes only performance; the vector data remains authoritative.
- Pixel-affecting edits invalidate the affected layer cache. Changes to visibility, opacity, grouping or blend mode do not invalidate the layer pixels because those properties are applied during compositing.
- Undo/redo and document replacement clear the cache to avoid retaining references to stale layer objects.
- `OffscreenCanvas` is used for cache surfaces when available; HTML canvas is the compatibility fallback. Rendering is still performed on the main thread in this release. Moving work to a worker is a separate future step.
- `window.__ANIMEFORGE_PERF__.snapshot()` exposes current render time, average/max render time, cache hits/misses/evictions and memory budget use for local diagnostics.
- Playwright regression tests assert computed CSS for layer groups and rows, frame-selection/navigation behavior, batch-edit undo boundaries, PNG ZIP integrity and frame pixels, manifest timing, cache isolation and failure cleanup.
