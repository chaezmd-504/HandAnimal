"""
ingest_web_results.py — 웹 실험앱(졸업논문/web/study.html) 결과 → analyze_study.py 포맷 변환
=============================================================================
웹앱은 참가자당 단일 CSV(또는 results_server 의 all_results.csv / 원본 JSON)를 낸다:
    participant,method,sus,tlx,embodiment,target,time_s,matched,reached,min_err,path_ratio

analyze_study.py 는 두 종류 파일을 읽는다:
    졸업논문/study/{participant}__{method}.csv   (과제 trial: reached,completion_time,min_err,path_ratio)
    졸업논문/study/questionnaire.csv              (설문: participant,method,sus,tlx,embodiment)

이 스크립트가 그 변환을 수행한다. 소스는 CSV/JSON 파일 또는 디렉터리(기본: web/results/).
blend 는 목표 과제가 없으므로 과제 CSV 를 만들지 않고 설문만 기록한다.

실행:
    python evaluation/ingest_web_results.py                 # 기본 web/results/ 흡수
    python evaluation/ingest_web_results.py path/to/result_P01.csv ...
    그 뒤:  python evaluation/analyze_study.py
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

_THIS = Path(__file__).resolve()
REPO_ROOT = _THIS.parent.parent.parent
STUDY_DIR = REPO_ROOT / "졸업논문" / "study"
WEB_RESULTS = REPO_ROOT / "졸업논문" / "web" / "results"

TASK_METHODS = {"direct", "keyframe"}  # blend 는 목표 과제 없음 → 설문만


def _is_task_trial(tr: dict) -> bool:
    """reached 가 0/1 로 채워진 목표-매칭 trial 인지 (blend 는 공란)."""
    r = tr.get("reached", "")
    return str(r) in ("0", "1")


def _norm_trial(tr: dict) -> dict:
    """웹 trial dict → 과제 CSV 한 행."""
    return {
        "reached": tr.get("reached", tr.get("matched", "")),
        "completion_time": tr.get("time_s", tr.get("completion_time", "")),
        "min_err": tr.get("min_err", ""),
        "path_ratio": tr.get("path_ratio", ""),
    }


def _add_row(quest, task, participant, method, row):
    """통합 row(dict: sus/tlx/embodiment + trial 필드) 흡수."""
    if not participant or not method:
        return
    key = (str(participant), str(method))
    if row.get("sus") not in (None, "", "-"):
        quest[key] = {k: row.get(k, "") for k in ("sus", "tlx", "embodiment")}
    if str(method) in TASK_METHODS and _is_task_trial(row):
        task[key].append(_norm_trial(row))


def ingest_csv(path: Path, quest, task):
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            _add_row(quest, task, row.get("participant"), row.get("method"), row)


def ingest_json(path: Path, quest, task):
    """results_server 가 저장한 원본 payload {pid, results:[{method,sus,...,trials:[...]}]}."""
    data = json.loads(path.read_text(encoding="utf-8"))
    pid = data.get("pid", path.stem.split("_")[0])
    for res in data.get("results", []):
        method = res.get("method")
        base = {"sus": res.get("sus"), "tlx": res.get("tlx"), "embodiment": res.get("embodiment")}
        trials = res.get("trials") or [{}]
        for tr in trials:
            _add_row(quest, task, pid, method, {**base, **tr})


def gather_sources(sources: list[Path]) -> list[Path]:
    files: list[Path] = []
    for s in sources:
        if s.is_dir():
            files += sorted(s.glob("*.json"))
            files += sorted(s.glob("*.csv"))
        elif s.exists():
            files.append(s)
        else:
            print(f"[경고] 소스 없음: {s}")
    # all_results.csv 와 개별 CSV 가 겹치면 중복 → all_results.csv 우선, 개별은 제외
    names = {f.name for f in files}
    if "all_results.csv" in names:
        files = [f for f in files if f.suffix != ".csv" or f.name == "all_results.csv"]
    return files


def main():
    ap = argparse.ArgumentParser(description="웹 실험 결과 → analyze_study 포맷 변환")
    ap.add_argument("sources", nargs="*", help="CSV/JSON 파일 또는 디렉터리 (기본: web/results/)")
    ap.add_argument("--out", default=str(STUDY_DIR), help="출력 디렉터리 (기본: 졸업논문/study)")
    args = ap.parse_args()

    sources = [Path(s) for s in args.sources] or [WEB_RESULTS]
    files = gather_sources(sources)
    if not files:
        print(f"[변환] 읽을 파일 없음. 소스: {[str(s) for s in sources]}")
        print("  웹앱 'CSV 내려받기' 파일이나 results_server 의 results/ 폴더를 지정하세요.")
        return 1

    # 파일별로 파싱한 뒤 (참가자,방식) 키 단위로 병합한다. 같은 참가자가 여러 소스에
    # 나타날 때(results_server 는 참가자당 JSON + all_results.csv 를 둘 다 저장) 과제 trial 이
    # 중복 집계되지 않도록 **먼저 본 소스가 이김**(first-source-wins). 설문도 동일.
    quest: dict = {}
    task: dict = defaultdict(list)
    for f in files:
        quest_f: dict = {}
        task_f: dict = defaultdict(list)
        try:
            if f.suffix == ".json":
                ingest_json(f, quest_f, task_f)
            elif f.suffix == ".csv":
                ingest_csv(f, quest_f, task_f)
        except Exception as e:
            print(f"[경고] {f.name} 파싱 실패: {e}")
            continue
        dup = 0
        for k, v in quest_f.items():
            quest.setdefault(k, v)
        for k, v in task_f.items():
            if k in task:
                dup += 1
            else:
                task[k] = v
        if dup:
            print(f"[중복제거] {f.name}: 이미 집계된 {dup}개 (참가자,방식) 과제 건너뜀")

    if not quest and not task:
        print("[변환] 유효한 결과 행이 없음.")
        return 1

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) questionnaire.csv
    qpath = out_dir / "questionnaire.csv"
    with open(qpath, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["participant", "method", "sus", "tlx", "embodiment"])
        for (p, m) in sorted(quest):
            v = quest[(p, m)]
            w.writerow([p, m, v.get("sus", ""), v.get("tlx", ""), v.get("embodiment", "")])

    # 2) {participant}__{method}.csv (과제 trial)
    n_task = 0
    for (p, m) in sorted(task):
        trials = task[(p, m)]
        if not trials:
            continue
        tpath = out_dir / f"{p}__{m}.csv"
        with open(tpath, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["participant", "method", "reached", "completion_time", "min_err", "path_ratio"])
            for tr in trials:
                w.writerow([p, m, tr["reached"], tr["completion_time"], tr["min_err"], tr["path_ratio"]])
        n_task += 1

    participants = sorted({p for (p, _m) in quest} | {p for (p, _m) in task})
    print(f"[변환] 소스 {len(files)}개 → 참가자 {len(participants)}명")
    print(f"  questionnaire.csv: {len(quest)} (참가자×방식) 행 → {qpath}")
    print(f"  과제 CSV: {n_task}개 (direct/keyframe) → {out_dir}")
    print(f"  이제 실행:  python evaluation/analyze_study.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
