"""results_server.py — 정적 파일 서빙 + 결과 수집(선택).

표준 라이브러리만 사용. 실험을 '같은 네트워크/본인 PC'에서 돌릴 때 쓰면
study.html 의 '서버로 전송' 버튼이 결과를 results/ 에 저장한다.
원격(친구들 링크)만 필요하면 이 서버 없이 GitHub Pages/Netlify 정적 배포 +
'CSV 내려받기'로 충분하다 (README 참고).

실행:  python results_server.py 8000
그 뒤 브라우저에서  http://localhost:8000/study.html
"""
import json, sys, csv, io
from datetime import datetime
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
COMBINED = OUT / "all_results.csv"
FIELDS = ["participant", "animal", "method", "sus", "tlx", "embodiment", "target", "time_s",
          "matched", "reached", "min_err", "path_ratio", "ts"]


def append_rows(pid, results, animal="spider"):
    ts = datetime.now().isoformat(timespec="seconds")
    new = not COMBINED.exists()
    with open(COMBINED, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for r in results:
            base = {"participant": pid, "animal": animal, "method": r.get("method"),
                    "sus": r.get("sus"), "tlx": r.get("tlx"),
                    "embodiment": r.get("embodiment"), "ts": ts}
            trials = r.get("trials") or [{}]
            for tr in trials:
                w.writerow({**base, "target": tr.get("target", "-"),
                            "time_s": tr.get("time_s", "-"), "matched": tr.get("matched", "-"),
                            "reached": tr.get("reached", ""), "min_err": tr.get("min_err", ""),
                            "path_ratio": tr.get("path_ratio", "")})


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def do_POST(self):
        if self.path.rstrip("/") != "/results":
            self.send_error(404); return
        try:
            n = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(n) or b"{}")
            pid = payload.get("pid", "anon")
            animal = payload.get("animal", "spider")
            results = payload.get("results", [])
            # 원본 JSON 보관
            fn = OUT / f"{pid}_{datetime.now():%Y%m%d_%H%M%S}.json"
            fn.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            append_rows(pid, results, animal)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
            print(f"[results] saved {fn.name}  ({len(results)} methods)")
        except Exception as e:
            self.send_error(500, str(e))

    def end_headers(self):
        # 로컬 실험 편의를 위한 CORS (정적 자원)
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"serving {ROOT}  →  http://localhost:{port}/study.html")
    print(f"results → {OUT}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
