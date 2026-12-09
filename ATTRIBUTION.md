# Third-party references and attribution status

No third-party source code, binary assets, fonts, audio, characters or model weights are included in v0.9.1. Existing milestone code is AnimeForge-authored; the entries below are research references only unless a future changelog explicitly records a reuse.

Projects reviewed for ideas and compatibility:

- StykAnimate-App — https://github.com/filippocalippo/StykAnimate-App
- Randabones — https://github.com/kyradais/randabones (repository states MIT)
- Ankhimate — https://github.com/Ankhimate/editor (repository states MIT OR Apache-2.0)
- animeStudio — https://github.com/denerFernandes/animeStudio (repository states MIT)

This file is not a substitute for inspecting a project's exact licence and notices before future code reuse. For every borrowed code or asset, add its source URL, commit/version, copyright notice and exact licence text/notice as required.


## Rendering-library evaluation for v0.7–v0.8 (no code copied)

These projects were inspected as possible future engine components. No third-party source code or binary from these projects is included in v0.9.1. Re-check the exact version's licence before adding any dependency or copying code.

- `linebender/tiny-skia` — https://github.com/linebender/tiny-skia — BSD-3-Clause. A compact CPU-only Rust 2D renderer with paths, strokes, gradients and blending. Upstream describes it as a small subset, not a Skia replacement; it has no GPU renderer or text rendering. The upstream README includes benchmark caveats, including slower results than Skia on x86 and ARM. Consider only for a small CPU/offline export backend, not as an assumed universal speed upgrade.
- `linebender/vello` — https://github.com/linebender/vello — Apache-2.0 OR MIT. Contains CPU, GPU and compute renderer variants. The upstream README describes Vello CPU as the more mature choice for predictable CPU rendering; GPU implementations are still evolving. Candidate for a native Rust rendering prototype after performance requirements are defined.
- `nical/lyon` — https://github.com/nical/lyon — repository offers MIT, Apache-2.0 and MPL-2.0 licensing options. It is a path tessellation toolkit, not a complete renderer or editor. Candidate only if AnimeForge develops its own GPU vector pipeline.
- `linebender/kurbo` — https://github.com/linebender/kurbo — Apache-2.0 OR MIT. Curve and geometry algorithms for Rust; candidate for future geometry operations, not a raster renderer.
- MDN OffscreenCanvas — https://developer.mozilla.org/en-US/docs/Web/API/OffscreenCanvas — browser platform API rather than vendored source. It can move canvas work into workers, but v0.7 only uses OffscreenCanvas as a bitmap surface; worker rendering is not implemented yet.

The selected v0.7 optimisation is an in-app bounded layer cache because it addresses repeated vector replay with low integration risk and preserves the existing schema. More complex native renderers will be adopted only after same-workload benchmarks on the target hardware show a measurable benefit.


## v0.8 implementation note

The v0.8 timeline thumbnail cache and frame-reordering logic are AnimeForge-authored. No third-party library or source code was copied into this milestone; it uses standard browser APIs (`IntersectionObserver`, Canvas 2D and optional `OffscreenCanvas`).
