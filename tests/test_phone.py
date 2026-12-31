"""The Android app: the same server, but only for a window that has the key."""
import http.client, json, os, re, sys, tempfile, threading, unittest
os.environ.setdefault("CARDDOCKET_DATA", tempfile.mkdtemp())
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "carddocket"))
from http.server import ThreadingHTTPServer
import server

UI = os.path.join(ROOT, "android/app/src/main/python/ui")
if not os.path.isdir(UI):   # inside the Android app itself
    UI = os.path.join(os.path.dirname(os.path.abspath(server.__file__)), "ui")


class Phone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.app = server.App(cls.folder.name, 0, UI, "made-up-key")
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), server.handler(cls.app))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def ask(self, path, cookie="key=made-up-key", method="GET", body=None, **more):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=10)
        c.request(method, path, body, dict({"Cookie": cookie} if cookie else {}, **more))
        r = c.getresponse()
        return r.status, r.read(), r.headers

    def test_nothing_without_the_key(self):
        for path in "/", "/api/state", "/api/activity", "/anek-latin.woff2":
            for cookie in None, "", "key=", "key=wrong", "other=made-up-key", "key=made-up-key-and-more":
                self.assertEqual(self.ask(path, cookie)[0], 403, (path, cookie))
        self.assertEqual(self.ask("/api/cards/1/pay", None, "POST", "{}", **{"X-CardDocket": "1"})[0], 403)

    def test_with_the_key(self):
        code, page, head = self.ask("/")
        self.assertEqual((code, head["Content-Type"]), (200, "text/html; charset=utf-8"))
        self.assertTrue(json.loads(self.ask("/api/state", "a=b; key=made-up-key")[1])["cards"])
        for font in re.findall(rb"url\((/[^)]+)\)", page):
            self.assertEqual(self.ask(font.decode())[0], 200, font)
        self.assertEqual(self.ask("/api/sync", method="POST", body="{}")[0], 403)   # still needs its header

    def test_other_names_for_this_phone_are_refused(self):
        self.assertEqual(self.ask("/", Host="evil.example")[0], 421)
        self.assertEqual(self.ask("/oauth?state=x", None, Host="evil.example")[0], 421)

    def test_google_can_bring_the_sign_in_back(self):
        code, text, _ = self.ask("/oauth?state=wrong&code=x", None)
        self.assertEqual(code, 200)
        self.assertNotIn(b"signed in", text)   # not one we started

    def test_a_computer_needs_no_key(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), server.handler(server.App(tempfile.mkdtemp())))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
        c.request("GET", "/api/state")
        self.assertEqual(c.getresponse().status, 200)
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    unittest.main()
