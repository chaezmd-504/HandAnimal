"""ingest_web_results.py 단위 테스트 — CSV·JSON 경로, blend 제외, 설문 중복제거.
실행:  python evaluation/test_ingest_web_results.py   (표준 라이브러리만)
"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
INGEST = HERE / "ingest_web_results.py"

PASS = FAIL = 0
def ok(cond, msg):
    global PASS, FAIL
    if cond: PASS += 1; print("PASS  " + msg)
    else:    FAIL += 1; print("FAIL  " + msg)


def main():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        src = td / "src"; src.mkdir()
        out = td / "out"

        # (1) 서버 JSON 포맷(P1: direct 3 trial + blend)
        payload = {"pid": "P1", "results": [
            {"method": "direct", "sus": 75, "tlx": 40, "embodiment": 5.2, "trials": [
                {"target": "Walk", "time_s": 6.1, "matched": 1, "reached": 1, "min_err": 0.08, "path_ratio": 1.4},
                {"target": "Attack1", "time_s": 7.0, "matched": 1, "reached": 1, "min_err": 0.10, "path_ratio": 1.6},
                {"target": "Idle", "time_s": 12.0, "matched": 0, "reached": 0, "min_err": 0.20, "path_ratio": 3.0},
            ]},
            {"method": "blend", "sus": 70, "tlx": 44, "embodiment": 4.9, "trials": [
                {"target": "-", "time_s": 20, "matched": 1, "reached": "", "min_err": "", "path_ratio": ""},
            ]},
        ]}
        (src / "P1_20261210_010101.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

        # (2) 내려받기 CSV 포맷(P2: keyframe 3 trial)
        head = ["participant","method","sus","tlx","embodiment","target","time_s","matched","reached","min_err","path_ratio"]
        with open(src / "result_P2.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f); w.writerow(head)
            for tgt, t, r, e, pr in [("Walk",8.0,1,0.11,1.9),("Attack1",9.5,1,0.12,2.1),("Idle",10.0,0,0.18,2.8)]:
                w.writerow(["P2","keyframe",68,46,4.7,tgt,t,r,r,e,pr])

        # 실행
        res = subprocess.run([sys.executable, str(INGEST), str(src), "--out", str(out)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok(res.returncode == 0, f"ingest 정상 종료 (rc={res.returncode})")

        # questionnaire.csv: P1/direct, P1/blend, P2/keyframe = 3행
        q = list(csv.DictReader(open(out / "questionnaire.csv", encoding="utf-8")))
        keys = {(r["participant"], r["method"]) for r in q}
        ok(len(q) == 3, f"설문 3행 (got {len(q)})")
        ok(("P1","direct") in keys and ("P1","blend") in keys and ("P2","keyframe") in keys, "설문에 direct/blend/keyframe 모두")
        qd = next(r for r in q if r["method"]=="direct")
        ok(qd["sus"]=="75" and qd["embodiment"]=="5.2", "설문 값 보존(sus/embodiment)")

        # 과제 CSV: P1__direct, P2__keyframe 존재 / P1__blend 없음(blend 제외)
        ok((out / "P1__direct.csv").exists(), "P1__direct.csv 생성")
        ok((out / "P2__keyframe.csv").exists(), "P2__keyframe.csv 생성")
        ok(not (out / "P1__blend.csv").exists(), "P1__blend.csv 미생성(blend 과제 제외)")

        # 과제 CSV 내용: 3 trial, completion_time=time_s 매핑
        t = list(csv.DictReader(open(out / "P1__direct.csv", encoding="utf-8")))
        ok(len(t) == 3, f"P1 direct trial 3행 (got {len(t)})")
        ok(t[0]["completion_time"] == "6.1" and t[0]["reached"] == "1", "time_s→completion_time·reached 매핑")
        ok(t[2]["reached"] == "0" and t[2]["min_err"] == "0.2", "미달성 trial도 지표 기록")

    # ── 시나리오 2: 같은 참가자가 JSON + all_results.csv 양쪽에(서버 수집 케이스) → 중복 집계 금지 ──
    with tempfile.TemporaryDirectory() as td2:
        td2 = Path(td2); src = td2 / "src"; src.mkdir(); out = td2 / "out"
        payload = {"pid": "P9", "results": [
            {"method": "direct", "sus": 80, "tlx": 30, "embodiment": 5.5, "trials": [
                {"target": "Walk", "time_s": 5.0, "matched": 1, "reached": 1, "min_err": 0.07, "path_ratio": 1.3},
                {"target": "Idle", "time_s": 6.0, "matched": 1, "reached": 1, "min_err": 0.09, "path_ratio": 1.5},
            ]}]}
        (src / "P9_x.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        # all_results.csv 에 동일 P9 direct 2 trial (서버가 JSON 과 함께 기록한 것)
        head = ["participant","method","sus","tlx","embodiment","target","time_s","matched","reached","min_err","path_ratio","ts"]
        with open(src / "all_results.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f); w.writerow(head)
            w.writerow(["P9","direct",80,30,5.5,"Walk",5.0,1,1,0.07,1.3,"t"])
            w.writerow(["P9","direct",80,30,5.5,"Idle",6.0,1,1,0.09,1.5,"t"])
        res = subprocess.run([sys.executable, str(INGEST), str(src), "--out", str(out)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok(res.returncode == 0, f"[중복] ingest 정상 종료 (rc={res.returncode})")
        t = list(csv.DictReader(open(out / "P9__direct.csv", encoding="utf-8")))
        ok(len(t) == 2, f"[중복] P9 direct trial 2행 (6행 아님) — 중복 집계 방지 (got {len(t)})")
        q = list(csv.DictReader(open(out / "questionnaire.csv", encoding="utf-8")))
        ok(len(q) == 1, f"[중복] 설문 1행 (got {len(q)})")

    print(f"\n{'✅ INGEST OK' if FAIL==0 else '❌ FAILED'}  (pass={PASS}, fail={FAIL})")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
