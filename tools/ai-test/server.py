#!/usr/bin/env python3
"""내 컴퓨터 전용 AI 추천 테스트 서버 (localhost 에서만 열린다).

- 앱 파일(index.html, oreums.json, prompts/ ...)을 http://localhost:8765/ 로 보여 준다.
- 화면이 보내는 POST /ai 요청을 queue/req-<번호>.json 으로 저장하고,
  하위 에이전트(AI 역할)가 queue/res-<번호>.json 에 답을 쓰면 그 답을 화면에 돌려준다.
- 진짜 AI 서비스나 API 키는 쓰지 않는다.

실행:  python3 tools/ai-test/server.py
"""
import json, os, sys, time, uuid
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QUEUE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "queue")
PORT = int(os.environ.get("PORT", "8765"))
WAIT_SEC = 170          # 하위 에이전트의 답을 기다리는 최대 시간
os.makedirs(QUEUE, exist_ok=True)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p.startswith("/.git") or "/queue" in p or p.endswith(".py"):
            return self._json(404, {"error": "not_found"})
        if p == "/health":
            return self._json(200, {"ok": True})
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/ai":
            return self._json(404, {"error": "not_found"})
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return self._json(400, {"error": "bad_json"})
        rid = uuid.uuid4().hex[:8]
        req_path = os.path.join(QUEUE, "req-%s.json" % rid)
        res_path = os.path.join(QUEUE, "res-%s.json" % rid)
        tmp = req_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False)
        os.replace(tmp, req_path)           # 다 쓴 뒤에 나타나도록
        print("요청 %s 받음 (%s) — 하위 에이전트의 답을 기다리는 중" % (rid, "도우미 질문" if body.get("task") == "chat" else "후보 %d곳" % len(body.get("candidates", []))), flush=True)
        t0 = time.time()
        while time.time() - t0 < WAIT_SEC:
            if os.path.exists(res_path):
                time.sleep(0.1)
                try:
                    with open(res_path, encoding="utf-8") as f:
                        data = f.read()
                    json.loads(data)
                except Exception:
                    time.sleep(0.5); continue
                for p in (req_path, res_path):
                    try: os.remove(p)
                    except OSError: pass
                print("요청 %s 답 전달 (%.0f초)" % (rid, time.time() - t0), flush=True)
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(data.encode("utf-8"))))
                self.end_headers()
                self.wfile.write(data.encode("utf-8"))
                return
            time.sleep(0.5)
        try: os.remove(req_path)
        except OSError: pass
        print("요청 %s 시간 초과" % rid, flush=True)
        return self._json(504, {"error": "agent_timeout"})

    def log_message(self, fmt, *args):
        if "/ai" in (args[0] if args else ""):
            return
        sys.stderr.write("  " + fmt % args + "\n")


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)   # 내 컴퓨터에서만 접속 가능
    print("AI 테스트 서버: http://localhost:%d/  (멈추려면 Ctrl+C)" % PORT, flush=True)
    srv.serve_forever()
