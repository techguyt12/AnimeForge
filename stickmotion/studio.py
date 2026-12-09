"""Serve the local AnimeForge Drawing Studio in a browser."""
from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser


def studio_directory() -> Path:
    """Return the packaged studio UI directory."""
    return Path(__file__).resolve().parent / "studio_ui"


def run_studio(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    directory = studio_directory()
    index = directory / "index.html"
    if not index.is_file():
        raise FileNotFoundError(f"Drawing Studio UI was not found: {index}")

    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
    try:
        server = ThreadingHTTPServer((host, port), handler)
    except OSError as exc:
        raise RuntimeError(f"Could not start AnimeForge Studio at http://{host}:{port}: {exc}") from exc

    url = f"http://{host}:{server.server_port}/"
    print("AnimeForge Drawing Studio (alpha)")
    print(f"Local address: {url}")
    print("This editor stores drawings in your browser until you download a project file.")
    print("Press Ctrl+C here to stop the local server.")
    if open_browser:
        webbrowser.open_new_tab(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping AnimeForge Studio...")
    finally:
        server.server_close()
