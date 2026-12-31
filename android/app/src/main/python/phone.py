"""CardDocket on a phone: the same app as on a computer, served to one window of this app only."""
import os, secrets, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui")
KEY = secrets.token_urlsafe(32)   # new on every start. Other apps on the phone can reach the port, but they do not have this


def serve(data=None):
    import server
    srv = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    app = server.App(data, srv.server_port, UI, KEY)
    srv.RequestHandlerClass = server.handler(app)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return app, f"http://127.0.0.1:{srv.server_port}/"


def start(folder):
    """folder: private to this app. Everything that is saved goes there."""
    os.umask(0o077)
    os.environ["CARDDOCKET_DATA"] = folder
    app, url = serve()
    threading.Thread(target=app.keep_syncing, daemon=True).start()
    return url


def demo():
    return serve(tempfile.mkdtemp(prefix="carddocket-demo-"))[1]
