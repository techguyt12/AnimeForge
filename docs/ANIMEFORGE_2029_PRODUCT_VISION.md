# AnimeForge 2029 — Product Vision and UX Blueprint

> **Status:** Future product concept, not an implementation specification or a claim about current functionality.
>
> **Horizon:** Three-year direction (2029).
>
> **Product principle:** A powerful 2D animation studio that keeps the animator in control. Drawing, timing and review come first; AI is an optional assistant, not the product's centre of gravity.

## 1. Product promise

AnimeForge should let a creator move from an idea to an editable 2D animation without needing to juggle several unrelated applications for drawing, frame timing, dialogue, sound effects, music, reference material and learning.

The target experience is:
- **Start simply:** open a blank canvas or a small guided starter project.
- **Make art quickly:** draw, select, transform, organize layers and compare frames.
- **Control time:** work with exposures, multiple visual tracks and a clear playhead.
- **Finish the scene:** place dialogue, sound effects and music on the same timeline.
- **Get help in context:** open a dedicated, searchable Help Center workspace.
- **Use AI deliberately:** request a storyboard, timing suggestion or editable drawing pass, inspect the proposed changes, and accept or discard them.
- **Trust the result:** project recovery, portable assets, predictable playback and export are first-class features.

This is a desktop-first product direction. The design should remain adaptable to smaller screens, but a phone-sized screen should not dictate the main desktop workspace.

## 2. What exists today versus the future direction

The current repository is an alpha Studio with a browser-based drawing workspace, vector strokes, layers, frame cards, onion skin, playback, local draft recovery, project import/export, WebM export and PNG-sequence export. It has Draw, Layers and Scene Inspector tabs. The current architecture documentation explicitly describes independent multi-layer tracks, audio, rigging and the AI Director as future work.

The 2029 concept therefore introduces future capabilities; it does not imply they already work:
- Full multi-layer exposure timeline.
- Integrated multi-track audio and audio-aware export.
- Storyboard workspace and shot planning.
- Searchable offline Help Center workspace.
- AI Director with reviewable, reversible document operations.
- Optional character rigging and reusable motion, only after the core timeline is dependable.
- Modular project and media packaging.

Keep existing project files importable. Do not break the current v1 drawing-project format to make a visual mockup look complete.

## 3. Workspace map

Keep a stable top-level workspace switcher. Do not create a different hidden navigation system for every feature.

### Studio — the default workspace

**Top bar**
- Project name, local save/recovery status, Undo, Redo.
- Workspace navigation: Studio, Storyboard, Audio and Guide.
- A prominent Export action with a clear format menu.
- A small AI Director entry point, not an always-open prompt box.
- Save state must say whether content is saved locally, exported or backed up; never imply cloud sync unless it exists and is enabled.

**Left tool rail**
- Brush, eraser, selection, lasso, shapes, fill, eyedropper, pan and reference.
- Visible labels on hover/focus, stable keyboard shortcuts and customisable shortcuts later.
- Keep destructive actions (delete/clear) away from frequent drawing tools.
- Tooltips teach the action and shortcut without requiring the user to memorise them.

**Centre stage**
- The canvas is the visual priority and should receive most of the useful workspace area.
- Checkerboard transparency, safe-frame guides, grid, zoom and fit controls.
- Onion-skin previous/next frames use distinct but restrained tints.
- Show a clear current-frame indicator and canvas dimensions.
- The canvas must never overlap the timeline or cover critical controls when the window is resized.

**Right Inspector**
- Context-sensitive Draw, Layers and Scene sections.
- Draw controls show only the settings relevant to the selected tool.
- Layer controls expose visibility, lock, opacity, grouping and blend mode without hiding the active layer.
- Scene controls expose canvas size, frame rate, frame exposure and project settings.
- The Inspector remains collapsible and its width is resizable.

**Bottom timeline**
- A full, vertically resizable multi-track timeline.
- Fixed track headers and time ruler while the content area scrolls.
- Visual tracks show exposure blocks/cels and key timing.
- Track groups can collapse: Background, Character, Effects, Audio.
- Playhead, current frame and active cel always agree.
- Selection and edit operations have clear scope: active frame, selected frames, selected track or selected audio clip.
- The timeline must support keyboard navigation as well as mouse, touch and stylus.

### Storyboard workspace

A shot-card view for planning before detailed animation:
- Cards have shot number, description, reference image, rough duration and status.
- Cards can be reordered without changing the actual frame timing until the user applies the change.
- A shot links to its scene/timeline range.
- The storyboard can show a rough thumbnail or animatic preview.
- Keep script notes and production notes visible without turning the editor into a project-management dashboard.

### Audio workspace

A focused workspace for organising dialogue, sound effects and music across a scene:
- Track list with clear categories and per-track mute, solo, volume and lock.
- Clip list with source name, duration, sample rate and missing-media status.
- Preview and level meters.
- A simple mixer view for users who need it; advanced controls stay tucked away.
- The Studio timeline remains the source of truth for where audio is placed.

### Guide workspace

The user selected a **separate workspace**, not a side panel, for the future Help Center.

It should contain:
- Search across the whole guide.
- Getting Started, Drawing, Layers, Animation, Audio, Export, Shortcuts and Troubleshooting.
- Short numbered instructions with annotated screenshots or short clips.
- Links from relevant controls (for example, Audio track → “How to trim and sync audio”).
- Offline content shipped with the app.
- A visible label when an article describes a planned feature rather than a current feature.
- Search results that open the exact relevant instructions, not a generic tutorial.

### AI Director review panel

AI is reached when the creator asks for help, not as an intrusive default workspace.

A request returns a reviewable proposal:
1. State the planned changes in plain language.
2. Show before/after thumbnails or a selected-region preview.
3. List each proposed document operation.
4. Allow the user to select which operations to apply.
5. Apply accepted changes as editable, named layers or timeline operations.
6. Keep the entire accepted change undoable.
7. Provide Discard and Undo with equal clarity.

AI must not silently replace the only copy of the user's artwork, change project timing in the background, or export a flattened video when the user expects an editable project.

## 4. Audio design — a core workflow, not an attachment

Audio must live directly in the animation timeline. A creator should not need to leave the animation workspace to see where a spoken word, sound effect or music cue starts.

### Default track arrangement

A sensible default stack is:
1. Background / environment artwork.
2. Character sketch.
3. Character ink.
4. Character colour and shadows.
5. Effects / foreground.
6. Dialogue / voice.
7. Sound effects.
8. Music.

These are starter categories, not mandatory fixed tracks. Users can rename, add, reorder, group, hide and lock tracks.

### Audio clip presentation

Each clip should show:
- Waveform and clip name.
- Start/end handles and trim markers.
- Current position and duration.
- Track assignment.
- Mute, solo and lock.
- Volume and optional fades.
- A visible sync/offset state.
- A warning if its media is missing or unsupported.

Colour helps distinguish dialogue, effects and music, but colour is never the only signal: use labels, icons and track types as well.

### Audio import flow

When the creator selects **Add Audio**:
1. Choose an audio file or drop it on a track.
2. Choose Dialogue, Sound Effect, Music or a custom track.
3. Choose placement: at the playhead or at the start of the scene.
4. Choose whether to copy the file into the project package or keep a linked source.
5. Show a waveform and a clear success/error message.
6. The imported clip appears on the selected track at the chosen time.

No silent failure. Explain unsupported formats, missing permissions, oversized files and failed decoding with a useful next action.

### Audio clip properties

Clicking a clip opens a focused properties panel:
- Clip name and source.
- Start, end, offset and duration.
- Volume, mute and solo.
- Fade-in and fade-out.
- Trim and split.
- Sync lock to frame/time position.
- Replace source and reveal missing-media location.

Do not show every advanced audio control at once. The default panel should expose the controls used most often; advanced controls can expand on demand.

### Playback and sync contract

The audio clock should be the master clock when audio is playing. Animation frames are displayed against the audio presentation timestamp; do not drive long audio playback by accumulating JavaScript timer delays. When no audio is active, animation playback uses its own monotonic clock.

Use a single, explicit timeline timebase:
- Keep timestamps at high precision.
- Map frames to time using the project frame rate.
- Do not repeatedly round sample counts per frame and accumulate drift.
- Resample imported media to a known mix rate when required by the audio engine.
- Scrubbing, paused stepping, real-time playback and export must agree on the same frame/time mapping.

At 48 kHz, the frame boundaries line up with whole sample counts for common rates:
- 24 fps: 2,000 samples per frame.
- 30 fps: 1,600 samples per frame.
- 60 fps: 800 samples per frame.

At 44.1 kHz and 24 fps, a frame is 1,837.5 samples. This is why the implementation must use timestamps or a rational timebase, not repeatedly round each frame to an integer sample count.

### Audio reliability acceptance targets

These are proposed engineering targets, not measured performance claims:
- Preview/export audio start and clip timing agree within 20 ms in a controlled 10-minute sync test.
- No cumulative sync drift across a long scene.
- Scrubbing does not permanently cut or restart the audio engine.
- Muted tracks are absent from the final mix.
- Solo behaves consistently during preview and export.
- Failed export restores the UI state and does not leave a partial file presented as successful.
- Tests cover 12, 24, 30 and 60 fps, 44.1/48 kHz sources, clip offsets, trims, fades, missing files and multiple simultaneous tracks.

## 5. Interaction design and human factors

### First impression

In the first 10–20 seconds, a new user should be able to answer:
- Where do I draw?
- How do I see the animation?
- Where are the frames?
- How do I save?
- Where do I get help?

Use one obvious **New Animation** route, plus a small set of starter choices: Blank Canvas, First Animation and Audio-led Scene. Avoid a long mandatory onboarding wizard.

### Recognition over recall

Keep tool names discoverable, show keyboard shortcuts in tooltips and make current settings visible. Contextual guidance is more useful than asking a beginner to remember a long tutorial. This follows the recognition-over-recall principle described by Nielsen Norman Group. See [Recognition and Recall in UI](https://www.nngroup.com/articles/recognition-and-recall/).

### Progressive disclosure

Show frequent controls first and advanced controls only when useful:
- Brush size and colour first; dynamics and pressure curves in advanced settings.
- Basic audio volume and trim first; fades and sync offset in clip properties.
- Common AI actions first; provider configuration in a dedicated settings area.
- Simple timeline track groups first; detailed track controls on selection.

Do not make every feature visible simultaneously. A powerful interface is not the same as a crowded interface.

### Error prevention and recovery

- Keep Undo visible and make it cover the whole document operation history.
- Confirm destructive project-wide actions.
- Keep Delete distinct from Remove Track and Clear Cels.
- Make the current target obvious before batch operations.
- Use autosave/recovery status that tells the truth.
- Warn before replacing or relinking media.
- Offer a preview before irreversible export or flattening.
- Never let an AI proposal apply without user approval.

### Accessibility

Design to WCAG 2.2 AA as a baseline:
- Keyboard operation for all essential actions.
- Visible focus that is not obscured by panels.
- Semantic labels and sensible screen-reader order.
- Controls meet WCAG target-size minimums; prefer 40–44 CSS px for frequent pointer controls where space permits.
- Do not rely on colour alone.
- Respect reduced-motion settings.
- Keep contrast and text size comfortable at common desktop scaling.

Reference: [W3C WCAG 2.2](https://www.w3.org/TR/WCAG22/).

## 6. Likely complaints — and how the design should prevent them

| Likely complaint | Root cause | Design or engineering response |
|---|---|---|
| “There are too many buttons; I don't know where to start.” | Too much simultaneous choice. | Beginner-friendly defaults, contextual panels, progressive disclosure and searchable Help. |
| “I can't find the audio controls.” | Audio hidden in a separate dialog or workspace. | Audio tracks appear in the main timeline; detailed properties open only when a clip is selected. |
| “My audio goes out of sync.” | Timer-driven playback, inconsistent timebases or resampling. | Audio-master clock, timestamp-based frame mapping, drift tests and shared preview/export timing. |
| “My project opens without its sounds.” | Audio stored only at an external path. | Portable project package, asset manifest, checksums and a relink/missing-media recovery dialog. |
| “The app becomes slow on a big project.” | Unbounded decoded media, caches or rendering every frame ahead. | Bounded caches, chunked audio, proxy previews, lazy thumbnails and sequential export. |
| “The AI changed something I didn't ask for.” | Opaque or automatic mutations. | Explicit operation list, per-change selection, separate layers, undo and discard. |
| “The exported video looks or sounds different from the preview.” | Separate preview and export code paths. | Shared timing/render contracts and end-to-end export regression tests. |
| “I cannot tell which frame or track I am editing.” | Ambiguous selection state. | Persistent playhead, track highlight, active cel outline and explicit batch-edit scope. |
| “I cannot work comfortably with a keyboard or stylus.” | Pointer-first controls and small targets. | Keyboard access, pressure testing on real devices, visible focus and larger frequent controls. |

These are foreseeable failure modes, not a claim that every user will make these complaints. Community reports around animation tools do highlight audio scrubbing, waveform visibility, playback sync and missing/fragile audio workflows. Examples: [Krita waveform discussion](https://www.reddit.com/r/krita/comments/1r8bj2w/generated_waveform_for_animation_timeline/), [Krita audio timeline plugin feedback](https://www.reddit.com/r/krita/comments/1uocr5s/plugin_audio_timeline/), and [FlipaClip audio scrubbing report](https://www.reddit.com/r/FlipaClip/comments/1x81vol/having_an_issue_with_audio/).

## 7. Technical budget and capacity calculations

The interface design must not imply unlimited memory. Animation media can grow quickly.

### Video and canvas memory

A single uncompressed RGBA canvas requires width × height × 4 bytes:
- 960 × 540 = 2,073,600 bytes, about 1.98 MiB.
- 1920 × 1080 = 8,294,400 bytes, about 7.91 MiB.
- 3840 × 2160 = 33,177,600 bytes, about 31.64 MiB.

That is for one surface only. Multiple layers, onion-skin surfaces, thumbnails, undo state and export buffers add to it. Do not hold every rendered frame of a long animation in memory.

At 24 fps, a 10-minute animation contains 14,400 frames. Keeping one 1080p RGBA image per frame would consume about 111 GiB before any other application memory. Export must therefore render and encode/write frames incrementally, releasing temporary surfaces as it progresses.

### Audio memory

Uncompressed 48 kHz stereo float32 audio requires:
48,000 samples/sec × 2 channels × 4 bytes = 384,000 bytes/sec.

A 10-minute track would be about 219.7 MiB decoded. Eight such tracks would be about 1.72 GiB if all were fully decoded and retained. This is not acceptable for a 4 GB target.

Proposed response:
- Chunked decode/playback rather than full-file decode into retained memory.
- A bounded short rolling playback buffer.
- Multi-resolution waveform peak data, not a second full copy of audio.
- Release inactive audio buffers and temporary export surfaces.
- Allow proxy/preview quality controls to be changed without changing final export quality.

A five-second 48 kHz stereo float32 playback chunk is about 1.83 MiB. Eight active chunks are about 14.6 MiB, before overhead. This is a far more manageable starting point, but actual buffer sizes and codec paths must be benchmarked.

### Hardware profiles

**4 GB RAM profile — conservative**
- Default preview at a reduced resolution where necessary.
- Bounded layer and thumbnail caches.
- Chunked audio.
- Lazy waveform/thumbnail generation.
- One export frame rendered at a time.
- Warn before loading unusually large projects.
- No requirement to run local AI inference on this profile.

**8 GB RAM profile — balanced**
- Larger previews and caches when measured safe.
- More simultaneous visible tracks and reference assets.
- Local AI remains optional and depends on model size/GPU/VRAM.

**16 GB RAM profile — expanded**
- Higher-resolution previews, larger caches and more complex scenes where benchmarking supports them.
- Local AI models may be available as a separate optional subsystem, subject to GPU VRAM and model constraints.

These are target profiles only. Minimum hardware requirements must not be published until measured on real devices and representative projects.

## 8. Project format, media and architecture

### Portable project package

A future package should contain:
- A versioned project manifest.
- Drawing/document data.
- Audio and image assets.
- Asset checksums and original source names.
- Frame rate, canvas settings and colour metadata.
- Optional thumbnails/proxy data that can be regenerated.
- Migration metadata.

The package should support both **copy assets into project** and **link external assets**. Linked assets must be visibly marked and checked when opening. If something is missing, stop and provide a relink flow; never silently discard it.

Do not base long-form audio storage on huge base64 data URLs inside the existing JSON document. Use a package/asset layer with bounded memory and explicit asset ownership.

### Architecture direction

Keep the document model independent from the UI. Introduce the future capabilities as bounded modules rather than replacing the existing app wholesale:
- Document model and versioned migrations.
- Drawing/rendering.
- Timeline and exposure operations.
- Audio import, waveform, playback and mix.
- Export/encoding.
- Storyboard.
- AI operation adapter.
- Help content/search.

Workers may handle waveform generation, thumbnails and suitable rendering tasks. Avoid blocking the pointer/drawing loop with AI or long audio operations.

Keep runtime dependencies deliberate. Do not add a large framework or multiple services simply to make the interface more fashionable.

### Privacy and AI provider safety

- No telemetry or cloud upload by default.
- Local inference is optional.
- Remote provider use must be clearly identified before sending user content.
- API keys belong in an operating-system credential store or user-controlled secret manager, not in project files, logs or export metadata.
- AI edits must be attributable, previewable and undoable.
- A creator can use the full manual drawing/timeline workflow without configuring AI.

## 9. Implementation sequence

The picture is the destination; it is not a reason to implement everything in one release.

### Milestone A — Studio usability foundation
- Improve panel proportions and resize behavior.
- Improve discoverability of drawing tools and shortcuts.
- Clarify active frame, active layer and selected-frame scope.
- Keep accessibility and responsive-layout regression tests.

### Milestone B — Timeline architecture
- Introduce real track rows and cels.
- Define track/clip selection and edit scope.
- Support track grouping, scrolling and reordering.
- Keep the existing project format compatible while designing migration.

### Milestone C — Audio foundation
- Import and package/link media.
- Show waveforms and editable clips on the timeline.
- Add trim, split, offset, volume, mute and solo.
- Build the shared preview/export audio clock and test sync before adding advanced audio effects.

### Milestone D — Guide workspace
- Implement the offline searchable Guide workspace selected by the user.
- Write documentation from features that actually exist.
- Connect contextual help links to the controls they explain.

### Milestone E — Storyboard and production workflow
- Shot cards, timing, reference assets and links into timeline ranges.
- Animatic preview before advanced production features.

### Milestone F — AI Director
- Prompt-to-plan, storyboard proposals and editable operation previews.
- Per-operation acceptance, undo and provider/privacy settings.

### Milestone G — Advanced animation and polish
- Rigging, reusable motion, advanced compositing and specialised export only after real usage justifies the complexity.

Each milestone should ship behind regression tests and a reviewable pull request. Never merge an entire future concept in one giant change.

## 10. Definition of success

AnimeForge succeeds when a new animator can understand the first action, an experienced animator can work without fighting the interface, audio remains in sync, projects reopen with their assets intact, and AI saves time without removing creative control.

Measure the product using real tasks, not feature count:
- Time to create a first frame.
- Time to find and change a tool setting.
- Time to add and align a dialogue cue.
- Number of errors when switching frames/tracks.
- Audio drift and dropped-frame measurements over long playback.
- Export correctness and project reopen reliability.
- Peak memory, input latency and recovery success on 4/8/16 GB test machines.
- Task completion and confusion reports from beginners and experienced users.

The visual concept is a north star. It must be revised when user tests, performance measurements or technical constraints show a better answer.
