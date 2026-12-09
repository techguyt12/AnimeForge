# Drawing Studio project format — version 1

The editor saves an editable JSON project using this envelope:

```json
{
  "schema": "animeforge.drawing-project",
  "schema_version": 1,
  "name": "Untitled animation",
  "canvas": { "width": 960, "height": 540, "background": "#ffffff" },
  "fps": 12,
  "groups": [
    { "id": "group-character", "name": "Character", "visible": true, "collapsed": false }
  ],
  "frames": [
    {
      "duration": 2,
      "layers": [
        {
          "id": "layer-1", "name": "Ink", "visible": true, "locked": false,
          "opacity": 1, "blendMode": "source-over", "groupId": "group-character",
          "strokes": [
            { "tool": "pencil", "color": "#202832", "size": 5,
              "points": [{ "x": 100, "y": 100, "pressure": 0.5 }] }
          ]
        }
      ]
    }
  ]
}
```

`tool` is one of `pencil`, `eraser`, `line`, `rectangle` or `ellipse`. New optional stroke fields are `brushStyle` (`pencil`, `ink`, `marker`), `stabilizer` (0 to 0.8), `fillType` (`solid`, `gradient`), `fillEndColor` and `gradientDirection` (`horizontal`, `vertical`, `diagonal`). Rectangle and ellipse strokes may include `filled: true`, `fillColor` and gradient fields. Point coordinates are canvas pixels; optional `pressure` is a number from 0 to 1. `frame.duration` is an exposure count from 1 to 48. The canvas background is stored as a six-digit hex colour in `canvas.background`.

Optional layer fields introduced in v0.5.0 are `locked`, `blendMode` and `groupId`. Supported blend modes are Canvas compositing values `source-over`, `multiply`, `screen`, `overlay`, `darken` and `lighten`. The optional top-level `groups` array contains logical groups with `id`, `name`, `visible` and `collapsed`. Groups are currently flat (not nested).

Older v0.3 and v0.4 projects remain valid. Missing fields are defaulted during import. All frames must retain the same layer identifiers in the same order. Layer merging is deliberately restricted to normal, full-opacity layers with no eraser strokes so the merge does not silently alter compositing.

The current format is vector-stroke based. Raster cels, masks, clipping, audio, rig tracks, camera tracks and AI operation history are not yet represented.


## Still-image references (optional in v0.9.0)

The optional top-level `references` array contains reference images for the editing canvas. Each entry has `id`, `name`, `dataUrl`, `x`, `y`, `width`, `height`, `opacity`, `visible`, `locked` and `flipX`. `dataUrl` is a base64 data URL with PNG, JPEG or WebP input normalised to JPEG on import. References are stored within the project so the file remains portable. The editor currently limits a project to 8 references, 1.25 million encoded data-URL characters in aggregate, and 8 million decoded source pixels (about 32 MiB of RGBA pixel storage).

Reference images draw behind animation artwork in the editing canvas. They are not part of frame thumbnails and are not included in PNG frame or WebM exports. They are visual tracing guides only; there is no rotoscoping, video-reference or audio support yet.


## Project identity and browser recovery (v0.9.1)

`project_id` is an optional stable string identifier. New documents receive one automatically; older project files without it are assigned one when imported. It does not change the v1 schema number and is used to distinguish a retained browser backup from a different project.

Browser recovery is stored as a small versioned envelope containing the project and its save time. Older raw-project recovery entries remain readable. If the latest draft exceeds the 1.5 MiB browser-recovery limit, AnimeForge retains the last valid recovery entry and stores a small failure marker. The next recovery prompt identifies whether the retained backup belongs to the same project or a different, older project. This mechanism does not replace downloading `.animeforge.json` backups.


## Import and complexity guardrails (v0.9.2)

The editor checks a project file's byte size before reading it. The current provisional limits are:

- 32 MiB maximum project file size
- 2,000 frames
- 200 layers per frame and 40,000 frame-layer entries across the project
- 25,000 strokes and 400,000 points across the project
- 200,000 points in any individual stroke

These limits are defensive engineering guardrails, not measured performance promises. They must be reviewed against representative drawing projects and repeatable 4 GB, 8 GB and 16 GB device tests. A project that exceeds a limit is rejected before it replaces the currently open project. The same project validation runs before download so AnimeForge does not knowingly save a document that its own importer rejects.
