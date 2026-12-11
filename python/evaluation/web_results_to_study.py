"""web_results_to_study.py — 웹 실험(study.html) CSV → analyze_study.py 입력 변환
=====================================================================================
study.html 이 내려주는 통합 CSV(result_{pid}.csv) 또는 results_server.py 가 모은
all_results.csv 를, analyze_study.py 가 읽는 형식으로 바꿔 준다.

웹 통합 CSV 열(헤더):
    participant,animal,method,sus,tlx,embodiment,target,time_s,matched,reached,min_err,path_ratio[,ts]
  * animal 열이 없는 옛 파일도 허용(모두 "spider" 로 간주).

analyze_study.py 가 읽는 형식:
    과제:  {STUDY_DIR}/{participant}__{method}.csv
           열 participant,method,reached,completion_time,min_err,path_ratio  (time_s→completion_time)
    설문:  {STUDY_DIR}/questionnaire.csv
           열 participant,method,sus,tlx,embodiment

동물이 둘 이상이면 동물별로 하위 폴더(out/{animal}/)에 나눠 쓴다(옵션 A: 거미+말).
동물이 하나뿐이거나 --animal 로 지정하면 out/ 바로 아래에 쓴다.

실행 예:
    # 참가자별 다운로드 파일들을 한꺼번에
    python evaluation/web_results_to_study.py ../졸업논문/web/results/*.csv
    # 특정 동물만, 지정 폴더로
    python evaluation/web_results_to_study.py all_results.csv --animal spider --out ../졸업논문/study
그 뒤:
    STUDY_DIR=../졸업논문/study/spider python evaluation/analyze_study.py
    (동물이 하나였으면 STUDY_DIR 생략 가능 — 기본 study/ 에 쓰므로)
"""
from __future__ import annotations

import argparse
import csv
import glob
import sys
from collections import OrderedDict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

_THIS = Path(__file__).resolve()
REPO_ROOT = _THIS.parent.parent.parent
DEFAULT_OUT = REPO_ROOT / "졸업논문" / "study"

TASK_FIELDS = ["participant", "method", "reached", "completion_time", "min_err", "path_ratio"]
QUEST_FIELDS = ["participant", "method", "sus", "tlx", "embodiment"]


def _clean(v):
    """'-' 또는 빈칸 → '' (analyze_study 가 비어 있으면 건너뜀)."""
    if v is None:
        return ""
    v = str(v).strip()
    return "" if v in ("-", "nan", "None") else v


def read_rows(paths):
    """여러 웹 CSV를 읽어 행(dict) 리스트로. BOM·animal 누락 허용."""
    rows = []
    for p in paths:
        with open(p, encoding="utf-8-sig", newline="") as f:
            rdr = csv.DictReader(f)
            if not rdr.fieldnames or "method" not in rdr.fieldnames:
                print(f"[건너뜀] {p}: method 열이 없음 (웹 CSV 아님)")
                continue
            for r in rdr:
                r.setdefault("animal", "spider")
                if not (r.get("animal") or "").strip():
                    r["animal"] = "spider"
                rows.append(r)
    return rows


def convert(rows, out_dir: Path, animal_filter=None):
    """rows → 동물별 과제/설문 CSV. 반환: 쓴 파일 경로 리스트."""
    # 동물별로 분류
    by_animal = OrderedDict()
    for r in rows:
        a = (r.get("animal") or "spider").strip().lower()
        if animal_filter and a != animal_filter:
            continue
        by_animal.setdefault(a, []).append(r)

    if not by_animal:
        print("[변환] 해당하는 행이 없음.")
        return []

    multi = len(by_animal) > 1 and not animal_filter
    written = []
    for animal, arows in by_animal.items():
        adir = (out_dir / animal) if multi else out_dir
        adir.mkdir(parents=True, exist_ok=True)

        # 1) 과제 파일: (participant, method) 별로 묶기
        tasks = OrderedDict()   # (pid, method) -> list[trial row]
        quest = OrderedDict()   # (pid, method) -> {sus,tlx,embodiment}
        for r in arows:
            pid = _clean(r.get("participant")) or "anon"
            method = _clean(r.get("method"))
            if not method:
                continue
            key = (pid, method)
            # 설문(참가자×방식당 1회) — 처음 본 값 보존
            if key not in quest:
                quest[key] = {"sus": _clean(r.get("sus")),
                              "tlx": _clean(r.get("tlx")),
                              "embodiment": _clean(r.get("embodiment"))}
            # 과제 trial — blend 자유보행/빈행(목표 없음 → reached 비어 있음)은 과제 지표에서 제외.
            # (blend 는 설문에만 기여; reach_rate 0.00 오표기 방지)
            reached = _clean(r.get("reached"))
            if reached == "":
                continue
            tasks.setdefault(key, []).append({
                "participant": pid, "method": method,
                "reached": reached,
                "completion_time": _clean(r.get("time_s")),   # 열 이름 변환
                "min_err": _clean(r.get("min_err")),
                "path_ratio": _clean(r.get("path_ratio")),
            })

        for (pid, method), trials in tasks.items():
            if not trials:
                continue
            fp = adir / f"{pid}__{method}.csv"
            with open(fp, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=TASK_FIELDS)
                w.writeheader()
                w.writerows(trials)
            written.append(fp)

        # 2) 설문 파일
        qfp = adir / "questionnaire.csv"
        with open(qfp, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=QUEST_FIELDS)
            w.writeheader()
            for (pid, method), q in quest.items():
                w.writerow({"participant": pid, "method": method, **q})
        written.append(qfp)

        n_pid = len({pid for (pid, _m) in tasks})
        print(f"[{animal}] 참가자 {n_pid}명 · (참가자×방식) {len(tasks)}개 → {adir}")
    return written


def main():
    ap = argparse.ArgumentParser(description="웹 실험 CSV → analyze_study.py 입력 변환")
    ap.add_argument("inputs", nargs="+", help="웹 CSV 경로(와일드카드 가능): result_*.csv, all_results.csv")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help=f"출력 폴더(기본 {DEFAULT_OUT})")
    ap.add_argument("--animal", default=None, help="이 동물만 변환(spider/horse). 지정 시 out/ 바로 아래에 씀")
    args = ap.parse_args()

    # 와일드카드 확장(셸이 안 해줄 때 대비)
    paths = []
    for pat in args.inputs:
        m = glob.glob(pat)
        paths.extend(m if m else [pat])
    paths = [p for p in paths if Path(p).is_file()]
    if not paths:
        print("[오류] 입력 CSV를 찾지 못했습니다.")
        sys.exit(1)

    rows = read_rows(paths)
    if not rows:
        print("[오류] 읽을 데이터 행이 없습니다.")
        sys.exit(1)
    print(f"[읽음] 파일 {len(paths)}개 · 행 {len(rows)}개")

    af = args.animal.strip().lower() if args.animal else None
    written = convert(rows, Path(args.out), af)
    print(f"[완료] 파일 {len(written)}개 작성. 이어서 analyze_study.py 실행:")
    print("  STUDY_DIR=<위 폴더> python evaluation/analyze_study.py")


if __name__ == "__main__":
    main()
