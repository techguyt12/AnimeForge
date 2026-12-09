"""Serve the local AnimeForge Drawing Studio in a browser."""
from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
from pathlib import Path
import webbrowser


class _StudioHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "media-src 'self' blob:; "
    "connect-src 'self'; "
    "worker-src 'self' blob:; "
    "object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


class StudioRequestHandler(SimpleHTTPRequestHandler):
    """Serve Studio files with security headers and no stale-UI caching."""

    def end_headers(self) -> None:
        self.send_header("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format: str, *args: object) -> None:
        return


# Keep the previous private name as a compatibility alias.
_StudioHTTPHandler = StudioRequestHandler


def is_loopback_host(host: str) -> bool:
    """Return True only for localhost or a loopback IP address."""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def studio_directory() -> Path:
    """Return the packaged studio UI directory."""
    return Path(__file__).resolve().parent / "studio_ui"


def run_studio(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    directory = studio_directory()
    index = directory / "index.html"
    if not index.is_file():
        raise FileNotFoundError(f"Drawing Studio UI was not found: {index}")

    handler = partial(StudioRequestHandler, directory=str(directory))
    try:
        server = _StudioHTTPServer((host, port), handler)
    except OSError as exc:
        raise RuntimeError(f"Could not start AnimeForge Studio at http://{host}:{port}: {exc}") from exc

    url = f"http://{host}:{server.server_port}/"
    if not is_loopback_host(host):
        print(
            f"WARNING: {host} is reachable from other devices on your network. "
            "The studio has no login; only use this on a network you trust."
        )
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
