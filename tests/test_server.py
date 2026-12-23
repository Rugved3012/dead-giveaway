import http.client, json, threading, time
import pytest
from giveaway.server import serve
from giveaway.standin import StandInDetector, StandInMind

@pytest.fixture(scope="module")
def ask():
    s = serve(lambda: (StandInMind(1), StandInDetector()), 0); port = s.server_address[1]; threading.Thread(target=s.serve_forever, daemon=True).start()
    def go(path, body=None, method="POST", **headers):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=20); c.request(method, path, json.dumps(body or {}), {"Content-Type": "application/json", **headers}); r = c.getresponse(); return r.status, r.read()
    while not json.loads(go("/api/status")[1])["ready"]: time.sleep(.01)
    yield go; s.shutdown()

def test_plays_hands_over_the_wire(ask):
    code, v = ask("/api/new", {"opponent": "Mina"}); v = json.loads(v); papers = 0; assert code == 200 and v["name"] == "Mina"
    for _ in range(300):
        step = {"over": ("deal", {}), "ai": ("turn", {}), "read": ("guess", {"bluffing": True}), "end": ("new", {})}.get(v["phase"]) or ("act", {"move": "check" if v["may"]["check"] else "call"})
        code, v = ask("/api/" + step[0], step[1]); assert code == 200, v; v = json.loads(v); papers += "paper" in v
    assert papers > 20

def test_says_no_to_wrong_things(ask):
    ask("/api/new", {}); assert ask("/api/new", {"opponent": "Zed"})[0] == 400; assert ask("/api/deal")[0] == 409; assert ask("/api/nothing")[0] == 400
    assert ask("/api/status", Host="evil.example")[0] == 403; assert ask("/api/status", **{"Content-Type": "text/plain"})[0] == 403
    assert ask("/../giveaway/server.py", method="GET")[0] == 404; assert ask("/..%5cgiveaway/server.py", method="GET")[0] == 404
