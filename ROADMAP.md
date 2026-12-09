# AnimeForge roadmap

## Product direction

A lightweight, artist-first 2D animation studio with three connected surfaces: manual Animation Studio, an optional AI Director and a developer platform. They must operate on one editable project model.

## Completed alpha milestones

- v0.1–v0.2: deterministic StickMotion model, procedural poses, JSON scenes and rendering.
- v0.3: local browser Drawing Studio with editable vector strokes, frame strip, layers and project save/export.
- v0.4: selection/move, pressure input, frame exposure and local recovery.
- v0.5: lasso/multi-selection, copy/paste, resize, filled geometric shapes, layer lock/blend modes/groups/reorder and safe merge-down.
- v0.6: Pencil/Ink/Marker presets, freehand stabilisation, gradient shape fills, editable canvas background, cross-frame layer duplication and current-frame PNG export.
- v0.7: bounded layer bitmap cache, cache invalidation, OffscreenCanvas surfaces where supported and render-time diagnostics.
- v0.8: bounded frame-thumbnail cache, reuse of cached layer rasters, lazy timeline thumbnail rendering and frame reordering by drag-and-drop/keyboard/mobile properties controls.
- v0.9: non-destructive still-image references with on-canvas movement, opacity, lock/visibility, fit/flip controls and project persistence; reference images are excluded from exports.

## Next priorities

1. Project reliability: stronger undo/redo coverage, recovery size management, schema migrations and save integrity checks.
2. Drawing tools: pressure curves, shape transform handles, flood fill, gradients for more drawing types and keyboard-configurable shortcuts.
3. Layer capabilities: alpha lock, clipping masks, nested groups and raster/vector layer separation.
4. Better timeline: exposure blocks, track labels, frame insertion/ripple editing and reference layers.
5. Video reference import, rotoscoping, audio tracks, waveform editing and export options.
6. Character rigging, IK, reusable poses and motion clips.
7. AI Director: prompt-to-storyboard, staged sketch/line/colour pipeline and edit operations on the project.
8. Secure model/provider settings, local model connectors and user-supplied APIs.
9. Public developer API, Python SDK, MCP and plugin interface.
10. Native Android and Windows shells after the shared engine and project format stabilise.

## Performance targets

4 GB / 8 GB / 16 GB are target tiers, not measured support claims. Benchmark RAM, input latency, playback and export on physical devices, processing frames incrementally and limiting cached bitmaps. v0.7 adds a 24 MiB LRU layer cache and v0.8 adds a separate 4 MiB thumbnail cache; both need measurement on actual Windows and Android devices before claiming a speedup percentage.
