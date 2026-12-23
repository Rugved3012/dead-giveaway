"""Connects the game window to the AI. Runs only on this computer: python -m giveaway.server, then open http://127.0.0.1:8811"""
import argparse, json, mimetypes, socket, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .game import Game, WrongMoment
from .people import PEOPLE

WEB = Path(__file__).parent.parent / "web" / "dist"


class Table:
    """Holds the one match that is being played. The AI does one thing at a time."""

    def __init__(self, load):
        self.lock, self.game, self.ready, self.problem, self.mind, self.detector = threading.Lock(), None, False, None, None, None
        threading.Thread(target=self._wake, args=(load,), daemon=True).start()

    def _wake(self, load):
        try:
            self.mind, self.detector = load()
            self.ready = True
        except Exception as e:
            self.problem = f"{type(e).__name__}: {e}"

    def _mark(self, game):
        """Reads the AI's mind while the player is still listening to the sentence."""
        with self.lock:
            try:
                game.mark()
            except Exception as e:
                print(f"marking failed: {type(e).__name__}: {e}", flush=True)

    def do(self, what, ask):
        if what == "status":
            return dict(ready=self.ready, problem=self.problem, people=list(PEOPLE), playing=self.game is not None)
        if not self.ready:
            raise WrongMoment(self.problem or "the AI is still waking up")
        with self.lock:
            if what == "new":
                self.game = Game(self.mind, self.detector, ask.get("opponent", "Vera"), bool(ask.get("machine", True)))
                return self.game.view()
            if self.game is None:
                raise WrongMoment("no match has been started")
            g, paper = self.game, None
            if what == "act":
                g.act(str(ask["move"]), int(ask.get("to", 0)))
            elif what == "turn":
                asked = ask.get("asked")
                g.ai_turn(str(asked)[:120] if asked else None)
                threading.Thread(target=self._mark, args=(g,), daemon=True).start()
            elif what == "guess":
                paper = g.guess(bool(ask["bluffing"]))
            elif what == "deal":
                g.deal()
            elif what != "view":
                raise KeyError(what)
            return g.view() | ({"paper": paper} if paper else {})


def handler(table, port):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _local(self):
            # Other websites must not be able to reach the game through the browser.
            return self.headers.get("Host", "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")

        def _send(self, code, body, kind="application/json"):
            body = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            for k, v in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff")):
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if not self._local() or self.headers.get("Content-Type") != "application/json" or size > 4096:
                self.close_connection = True
                return self._send(403, {"error": "only the game window may ask this"})
            try:
                ask = json.loads(self.rfile.read(size) or b"{}")
                if not self.path.startswith("/api/"):
                    raise KeyError(self.path)
                self._send(200, table.do(self.path[5:], ask))
            except WrongMoment as e:
                self._send(409, {"error": str(e)})
            except (ValueError, KeyError, TypeError) as e:
                self._send(400, {"error": str(e)})
            except Exception as e:
                self.log_error("%s: %s", type(e).__name__, e)
                self._send(500, {"error": f"{type(e).__name__}: {e}"})

        def do_GET(self):
            name = self.path.split("?")[0].lstrip("/") or "index.html"
            file = (WEB / name).resolve()
            if not self._local() or not file.is_relative_to(WEB.resolve()) or not file.is_file():
                return self._send(404, b"not here", "text/plain")
            self._send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")

        do_HEAD = do_GET

        def log_message(self, form, *a):
            if "200" not in a:
                super().log_message(form, *a)

    return Handler


def real():
    from .detector import Detector
    from .mind import Mind
    return Mind(), Detector()


def serve(load, port):
    server = ThreadingHTTPServer(("127.0.0.1", port), None)
    server.RequestHandlerClass = handler(Table(load), port)
    return server


if __name__ == "__main__":
    mimetypes.add_type("text/javascript", ".js")
    a = argparse.ArgumentParser()
    a.add_argument("--port", type=int, default=8811)
    a.add_argument("--stand-in", action="store_true", help="play against a scripted stand-in, to work on the window without the AI")
    a.add_argument("--open", action="store_true", help="open the game in the browser")
    a = a.parse_args()
    if a.stand_in:
        from .standin import load
    url = f"http://127.0.0.1:{a.port}"
    with socket.socket() as s:
        running = s.connect_ex(("127.0.0.1", a.port)) == 0
    if not running:
        server = serve(load if a.stand_in else real, a.port)
    print(f"Dead Giveaway is already running at {url}" if running else f"Dead Giveaway is on {url}", flush=True)
    if a.open:
        webbrowser.open(url)
    if not running:
        server.serve_forever()
