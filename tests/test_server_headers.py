import threading
import unittest
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer

from stickmotion.studio import StudioRequestHandler, is_loopback_host, studio_directory


class StudioServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = partial(StudioRequestHandler, directory=str(studio_directory()))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_index_has_security_headers(self):
        with urllib.request.urlopen(self.base + "/") as response:
            self.assertEqual(response.status, 200)
            csp = response.headers["Content-Security-Policy"]
            self.assertIn("default-src 'self'", csp)
            self.assertIn("object-src 'none'", csp)
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_files_outside_ui_directory_are_not_served(self):
        for path in ("/../pyproject.toml", "/..%2f..%2fpyproject.toml"):
            try:
                response = urllib.request.urlopen(self.base + path)
            except urllib.error.HTTPError as exc:
                with exc:
                    self.assertEqual(exc.code, 404)
            else:
                response.close()
                self.fail(f"Unexpectedly served a private path: {path}")

    def test_loopback_detection(self):
        for host in ("127.0.0.1", "localhost", "::1"):
            self.assertTrue(is_loopback_host(host), host)
        for host in ("0.0.0.0", "192.168.1.20", "example.com"):
            self.assertFalse(is_loopback_host(host), host)

    def test_ui_has_no_external_resources(self):
        source = (studio_directory() / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("http://", source)
        self.assertNotIn("https://", source)


if __name__ == "__main__":
    unittest.main()
