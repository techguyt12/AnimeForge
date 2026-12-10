# AnimeForge rendering performance notes

## Why v0.7 adds a layer bitmap cache

The editable project remains vector-based: each layer stores strokes and points. Before v0.7, each canvas refresh replayed all strokes for every visible layer into one scratch bitmap, even when the layer had not changed. Pointer movement, frame changes, onion-skin refreshes and thumbnail creation could therefore replay the same vector paths many times.

v0.7 keeps the vector data as the source of truth and rasterises a clean layer into a transparent bitmap on first use. Subsequent draws reuse that bitmap. A pixel edit invalidates only the affected layer; layer opacity, visibility, group and blend settings are applied at composition time and do not require rerasterising the pixels.

## v0.8 timeline thumbnail reuse

v0.7's `thumbForFrame` path still redrew every stroke on a scratch surface whenever the timeline was rebuilt. v0.8 instead composes the already cached layer bitmaps into a 184 × 104 thumbnail. A frame thumbnail is retained in a separate 4 MiB LRU cache. When a frame changes, its thumbnail entry is invalidated; operations that affect every frame invalidate the whole thumbnail cache.

`IntersectionObserver` renders thumbnails only as their cards approach the visible horizontal strip (with a 240 px horizontal prefetch margin). Browsers without `IntersectionObserver` use the synchronous fallback. The timeline still creates one lightweight card per frame, up to the existing 2,000-frame project limit; thumbnail drawing, not the card DOM itself, is lazy.

Reordering preserves the frame objects and therefore preserves their cached thumbnails. Deleted frame thumbnail entries are removed.

The timeline supports moving a multi-selection as a block. The operation retains frame objects and their cached thumbnails; deleting a selection explicitly invalidates each removed frame thumbnail and layer bitmap. Batch edits still pass through one project snapshot, so a multi-frame operation is a single undo step.

## Memory policy

- Maximum layer-cache budget: 24 MiB, estimated as width × height × 4 bytes per cached full-size layer.
- Maximum frame-thumbnail-cache budget: 4 MiB, estimated as 184 × 104 × 4 bytes per cached thumbnail.
- Eviction policy: least recently used.
- Cache memory is temporary. Evicting a layer never removes or changes project data.
- The budget is a conservative estimate, not an exact reading of browser/GPU allocations.
- `OffscreenCanvas` is used as the cached surface when available; regular HTML canvas is the fallback.
- The two cache limits are separate; their combined configured bitmap budget is 28 MiB, excluding browser/GPU overhead and the live stage/scratch canvases.

## Local diagnostics

The canvas toolbar displays the latest stage render time. For detailed counters, open browser developer tools and run:

```js
window.__ANIMEFORGE_PERF__.snapshot()
```

The result includes render count, last/average/maximum render time, layer cache hits/misses/evictions/invalidations and estimated bytes, plus thumbnail cache hits/misses/evictions/entries and estimated bytes.

To reset only the counters (not the project or cache):

```js
window.__ANIMEFORGE_PERF__.reset()
```

## Repeatable manual benchmark

1. Open a copy of a project containing several layers and many strokes. Do not use your only copy.
2. Wait for the initial frame render; that first visit includes cache construction.
3. Switch between the same few frames twice. The second pass should show cache hits and typically lower render time.
4. Draw one stroke on one layer. The changed layer should be invalidated; unrelated clean layers should remain cache hits.
5. Undo the stroke. The document restore clears stale cache objects safely.
6. Repeat with onion skin enabled and with the project at 50%, 100% and 150% zoom.
7. Scroll a large timeline from left to right and back. Thumbnail misses should occur as new cards approach the viewport; revisiting already-rendered frames should produce thumbnail-cache hits until LRU eviction or invalidation.
8. Record device model, OS, browser, project size, layer count, stroke count and the diagnostics snapshot.

Do not compare performance from different devices or browsers without recording them. This release has not yet been benchmarked on a physical 4 GB Android phone.

## Future renderer evaluation

The next performance step should benchmark worker-based rendering using `OffscreenCanvas`, followed by a same-workload native Rust prototype if the browser renderer remains the bottleneck. Candidate Rust libraries are documented in `ATTRIBUTION.md`. They should not be adopted based on claims or star counts alone: compare drawing quality, build size, cold/warm render time, RAM use, Android compatibility and licence obligations on our target devices.


## v0.9 still-image references

Reference images are not copied into the raster layer cache. They are drawn as a separate guide pass behind the drawing layers, and they are intentionally omitted from frame thumbnails and exported PNG/WebM frames. Imported assets are downscaled to a 1600-pixel maximum edge, JPEG-compressed and limited to 8,000,000 aggregate source pixels (about 32 MiB when decoded as RGBA), plus 1.25 million encoded data-URL characters in the project. The browser's actual decoded-image and GPU allocations can be higher than this estimate. Undo history stores reference metadata only and uses a shared in-memory asset map so encoded image data is not retained once per history step.
