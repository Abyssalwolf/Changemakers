"""Programme Pulse, live mode: run the tool on this computer.

    python pipeline/serve.py            # then open http://127.0.0.1:8792

Serves the site and a small API. Files you put in are saved under runs/<id>/data on this
machine; the pipeline runs in the background and streams its progress to the page.
Only Gemini sees file contents (through llm.py), so use a paid / no-training plan or
remove names before running real learner records.
"""
import http.server
import json
import pathlib
import re
import secrets
import sys
import threading
import time
import traceback
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import llm  # noqa: E402
import run as pipeline  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
RUNS = ROOT / "runs"
MAX_FILE = 20 * 1024 * 1024
ALLOWED = re.compile(r"^[\w\- .()&]+\.(csv|tsv|txt|md)$", re.I)


class Run:
    def __init__(self, rid):
        self.id = rid
        self.dir = RUNS / rid
        (self.dir / "data").mkdir(parents=True, exist_ok=True)
        self.events = []
        self.cond = threading.Condition()
        self.answers = None
        self.answered = threading.Event()
        self.cancel = False
        self.state = "new"  # new, running, waiting, done, failed, cancelled

    def emit(self, ev):
        ev = {**ev, "t": round(time.time(), 2)}
        with self.cond:
            self.events.append(ev)
            self.cond.notify_all()

    def ask(self, questions):
        if not questions:
            return []
        self.state = "waiting"
        self.answered.clear()
        while not self.answered.wait(1):
            if self.cancel:
                raise pipeline.Cancelled()
        self.state = "running"
        return self.answers or []

    def go(self):
        self.state = "running"
        llm.LISTENER = self.emit
        try:
            pipeline.run_pipeline(self.dir / "data", self.dir / "out", emit=self.emit, ask=self.ask,
                                  cancelled=lambda: self.cancel, write_site=False)
            self.state = "done"
            self.emit({"type": "done", "review": self.id})
        except pipeline.Cancelled:
            self.state = "cancelled"
            self.emit({"type": "cancelled"})
        except Exception as e:
            traceback.print_exc()
            self.state = "failed"
            self.emit({"type": "error", "message": str(e)[:400]})
        finally:
            llm.LISTENER = None


RUNS_BY_ID = {}
LOCK = threading.Lock()


def reviews():
    out = []
    bundled = ROOT / "out" / "results.json"
    candidates = [("recorded", bundled)] + [(p.name, p / "out" / "results.json") for p in sorted(RUNS.glob("*"))]
    for rid, path in candidates:
        if path.exists():
            try:
                d = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            out.append({"id": rid, "generated": d.get("generated"), "period": d.get("programme", {}).get("period"),
                        "discuss": sum(c.get("section") in ("changed", "look") for c in d.get("cards", [])),
                        "watch": sum(c.get("section") == "cant_tell" for c in d.get("cards", [])),
                        "numbers": d.get("numbers")})
    return sorted(out, key=lambda r: r["generated"] or "", reverse=True)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(SITE), **kw)

    def log_message(self, fmt, *args):
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write("  " + fmt % args + "\n")

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_FILE:
            raise ValueError("File too large (limit 20 MB).")
        return self.rfile.read(n)

    def _run(self, rid):
        r = RUNS_BY_ID.get(rid)
        if not r:
            self._json({"error": "No such run."}, 404)
        return r

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/status":
            return self._json({"live": True, "busy": any(r.state in ("running", "waiting") for r in RUNS_BY_ID.values())})
        if path == "/api/reviews":
            return self._json(reviews())
        m = re.fullmatch(r"/api/reviews/([\w-]+)", path)
        if m:
            rid = m.group(1)
            p = ROOT / "out" / "results.json" if rid == "recorded" else RUNS / rid / "out" / "results.json"
            if not p.exists():
                return self._json({"error": "No such review."}, 404)
            return self._json(json.loads(p.read_text(encoding="utf-8")))
        m = re.fullmatch(r"/api/runs/([\w-]+)/events", path)
        if m:
            r = self._run(m.group(1))
            if not r:
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            i = 0
            try:
                while True:
                    with r.cond:
                        if i >= len(r.events):
                            r.cond.wait(15)
                        batch = r.events[i:]
                    if not batch:
                        self.wfile.write(b": keep-alive\n\n")
                    for ev in batch:
                        self.wfile.write(f"data: {json.dumps(ev, ensure_ascii=False, default=str)}\n\n".encode("utf-8"))
                        i += 1
                    self.wfile.flush()
                    if r.state in ("done", "failed", "cancelled") and i >= len(r.events):
                        return
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                return
        return super().do_GET()

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        try:
            if path == "/api/runs":
                with LOCK:
                    if any(r.state in ("running", "waiting") for r in RUNS_BY_ID.values()):
                        return self._json({"error": "A review is already running. Wait for it, or cancel it."}, 409)
                    rid = time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2)
                    RUNS_BY_ID[rid] = Run(rid)
                return self._json({"id": rid})
            m = re.fullmatch(r"/api/runs/([\w-]+)/files", path)
            if m:
                r = self._run(m.group(1))
                if not r:
                    return
                name = pathlib.Path(urllib.parse.unquote(self.headers.get("X-File-Name", ""))).name
                if not ALLOWED.match(name):
                    return self._json({"error": f"“{name}” isn’t a CSV, TSV, TXT or MD file."}, 400)
                (r.dir / "data" / name).write_bytes(self._body())
                return self._json({"ok": True, "file": name})
            m = re.fullmatch(r"/api/runs/([\w-]+)/start", path)
            if m:
                r = self._run(m.group(1))
                if not r:
                    return
                if not any((r.dir / "data").iterdir()):
                    return self._json({"error": "No files yet."}, 400)
                if r.state == "new":
                    threading.Thread(target=r.go, daemon=True).start()
                return self._json({"ok": True})
            m = re.fullmatch(r"/api/runs/([\w-]+)/answers", path)
            if m:
                r = self._run(m.group(1))
                if not r:
                    return
                r.answers = json.loads(self._body() or b"[]")
                r.answered.set()
                r.emit({"type": "answered", "answers": r.answers})
                return self._json({"ok": True})
            m = re.fullmatch(r"/api/runs/([\w-]+)/cancel", path)
            if m:
                r = self._run(m.group(1))
                if not r:
                    return
                r.cancel = True
                return self._json({"ok": True})
            return self._json({"error": "Not found."}, 404)
        except ValueError as e:
            return self._json({"error": str(e)}, 413)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8792
    RUNS.mkdir(exist_ok=True)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Programme Pulse is running on this computer: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
