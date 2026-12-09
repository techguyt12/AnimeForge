"""Command-line interface for StickMotion."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .director import scene_from_description
from .model import Scene
from .render import export_mp4, render_sequence


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stickmotion", description="Create simple 2D stick-figure animations.")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("describe", help="Turn a short written description into a starter scene JSON file.")
    build.add_argument("description", help="Example: 'A stick figure walks in, waves, and jumps.'")
    build.add_argument("-o", "--output", default="scene.json", help="Output scene JSON path.")
    build.add_argument("--title", default="Directed stick scene")

    render = sub.add_parser("render", help="Render a scene JSON file into SVG frames and a browser preview.")
    render.add_argument("scene", help="Path to a scene JSON file.")
    render.add_argument("-o", "--output", default="build/scene", help="Output directory.")
    render.add_argument("--mp4", help="Optional MP4 destination; requires CairoSVG and ffmpeg.")

    demo = sub.add_parser("demo", help="Generate and render the included demo scene.")
    demo.add_argument("-o", "--output", default="build/demo")

    studio = sub.add_parser("studio", help="Open the local AnimeForge Drawing Studio in your browser.")
    studio.add_argument("--host", default="127.0.0.1", help="Bind address (default: localhost only).")
    studio.add_argument("--port", type=int, default=8765, help="Local web port (default: 8765).")
    studio.add_argument("--no-browser", action="store_true", help="Start server without opening a browser.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "studio":
            from .studio import run_studio
            run_studio(host=args.host, port=args.port, open_browser=not args.no_browser)
            return 0

        if args.command == "describe":
            scene_data = scene_from_description(args.description, args.title)
            destination = Path(args.output)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(json.dumps(scene_data, indent=2), encoding="utf-8")
            print(f"Created scene instructions: {destination}")
            print(f"Recognised actions: {', '.join(a['name'] for a in scene_data['actions']['hero'])}")
            print("Note: v0.2 uses a small built-in action vocabulary, not a full language model.")
            return 0

        if args.command == "demo":
            demo_path = Path(__file__).resolve().parent.parent / "examples" / "hello_stickmotion.json"
            scene = Scene.load(demo_path)
            preview = render_sequence(scene, args.output)
            print(f"Rendered {scene.duration:.2f}s at {scene.fps} FPS.")
            print(f"Open preview: {preview.resolve()}")
            return 0

        scene = Scene.load(args.scene)
        preview = render_sequence(scene, args.output)
        print(f"Rendered {scene.duration:.2f}s at {scene.fps} FPS.")
        print(f"Open preview: {preview.resolve()}")
        if args.mp4:
            destination = export_mp4(scene, args.output, args.mp4)
            print(f"MP4 written: {destination.resolve()}")
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
