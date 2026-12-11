"""
analyze_study.py — 사용자 평가 결과 집계·통계·그림 (P4 분석)
=============================================================
졸업논문/study/{participant}__{method}.csv (과제 trial 요약, task_logger 산출) 와
졸업논문/study/questionnaire.csv (SUS·NASA-TLX 점수) 를 읽어
세 제어 방식(direct/keyframe/blend)을 비교한다.

과제 지표(trial→참가자→방식 평균): reach_rate, completion_time, min_err, path_ratio.
설문: SUS(0~100, 높을수록 좋음), NASA-TLX(0~100, 낮을수록 부하 적음).

참가자 5~6명 소표본이므로 기술통계(평균±표준편차)를 기본으로,
scipy 가 있으면 Friedman 검정(세 방식 반복측정)으로 방식 간 차이 유의성을 보조 제시한다.

questionnaire.csv 형식(권장):
    participant,method,sus,tlx
    P1,direct,62.5,55
    P1,keyframe,70.0,48
    ...

실행:
    conda run -n capstone_env --no-capture-output python evaluation/analyze_study.py
"""

from __future__ import annotations

import csv
import glob
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

# Windows 콘솔(cp949)에서 한글·기호(—, ±, ↑) 출력 시 UnicodeEncodeError 방지.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

_THIS = Path(__file__).resolve()
REPO_ROOT = _THIS.parent.parent.parent
# 경로는 환경변수로 재지정 가능(테스트·대체 데이터셋용). 기본은 졸업논문/study·figs.
STUDY_DIR = Path(os.environ.get("STUDY_DIR", REPO_ROOT / "졸업논문" / "study"))
FIGS_DIR = Path(os.environ.get("FIGS_DIR", REPO_ROOT / "졸업논문" / "figs"))

METHODS = ["direct", "keyframe", "blend"]
METHOD_LABEL = {"direct": "Direct", "keyframe": "Keyframe", "blend": "Blend"}


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return np.nan


# ──────────────────────────────────────────────────────────────
# 1. 과제 CSV 로드 → 참가자×방식 평균
# ──────────────────────────────────────────────────────────────

def load_task_data() -> dict:
    """반환: {(participant, method): {reach_rate, completion_time, min_err, path_ratio}}"""
    out: dict = {}
    files = sorted(glob.glob(str(STUDY_DIR / "*__*.csv")))
    files = [f for f in files if Path(f).name != "questionnaire.csv"]
    for path in files:
        rows = []
        with open(path, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                rows.append(r)
        if not rows:
            continue
        participant = rows[0].get("participant", Path(path).stem.split("__")[0])
        method = rows[0].get("method", Path(path).stem.split("__")[-1])
        reached = [r for r in rows if str(r.get("reached")) == "1"]
        times = [_f(r["completion_time"]) for r in reached if r.get("completion_time")]
        errs = [_f(r["min_err"]) for r in rows if r.get("min_err")]
        prs = [_f(r["path_ratio"]) for r in rows if r.get("path_ratio")]
        out[(participant, method)] = {
            "reach_rate": len(reached) / len(rows),
            "completion_time": float(np.nanmean(times)) if times else np.nan,
            "min_err": float(np.nanmean(errs)) if errs else np.nan,
            "path_ratio": float(np.nanmean(prs)) if prs else np.nan,
        }
    return out


def load_questionnaire() -> dict:
    """반환: {(participant, method): {sus, tlx, embodiment}}
    embodiment = 임베디먼트/주체감 (Gonzalez-Franco & Peck 2018 Agency 문항 각색, 1~7↑)."""
    path = STUDY_DIR / "questionnaire.csv"
    out: dict = {}
    if not path.exists():
        return out
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            out[(r["participant"], r["method"])] = {
                "sus": _f(r.get("sus")),
                "tlx": _f(r.get("tlx")),
                "embodiment": _f(r.get("embodiment")),
            }
    return out


# ──────────────────────────────────────────────────────────────
# 2. 방식별 집계 + 통계
# ──────────────────────────────────────────────────────────────

def aggregate(task: dict, quest: dict) -> dict:
    per_method = {m: defaultdict(list) for m in METHODS}
    participants = sorted({p for (p, _m) in task} | {p for (p, _m) in quest})
    for m in METHODS:
        for p in participants:
            t = task.get((p, m), {})
            q = quest.get((p, m), {})
            for k in ("reach_rate", "completion_time", "min_err", "path_ratio"):
                if k in t and not np.isnan(t[k]):
                    per_method[m][k].append(t[k])
            for k in ("sus", "tlx", "embodiment"):
                if k in q and not np.isnan(q[k]):
                    per_method[m][k].append(q[k])
    agg = {}
    for m in METHODS:
        agg[m] = {k: (float(np.mean(v)), float(np.std(v)), len(v))
                  for k, v in per_method[m].items() if v}
    return agg, participants


def significance_tests(task: dict, quest: dict, participants: list) -> dict:
    """지표별 반복측정 유의성 검정.
    데이터가 있는 방식이 3개면 Friedman, 2개(예: 과제 지표의 Direct vs Keyframe)면
    Wilcoxon 부호순위 검정을 쓴다. 쌍(pair)이 모두 갖춰진 참가자만 사용.
    """
    try:
        from scipy.stats import friedmanchisquare, wilcoxon
    except Exception:
        return {}
    res = {}
    sources = {"reach_rate": task, "completion_time": task, "min_err": task,
               "path_ratio": task, "sus": quest, "tlx": quest,
               "embodiment": quest}
    for key, src in sources.items():
        # 이 지표에 데이터가 있는 방식만
        methods_here = [m for m in METHODS
                        if any(not np.isnan(src.get((p, m), {}).get(key, np.nan))
                               for p in participants)]
        if len(methods_here) < 2:
            continue
        # 해당 방식 전부에 값이 있는 참가자만(쌍 완전)
        cols = {m: [] for m in methods_here}
        for p in participants:
            vals = [src.get((p, m), {}).get(key, np.nan) for m in methods_here]
            if any(np.isnan(v) for v in vals):
                continue
            for m, v in zip(methods_here, vals):
                cols[m].append(v)
        n = len(cols[methods_here[0]])
        if n < 3:
            continue
        try:
            if len(methods_here) >= 3:
                k = len(methods_here)
                stat, pval = friedmanchisquare(*[cols[m] for m in methods_here])
                test = "Friedman"
                # 효과크기: Kendall's W = chi2 / (N·(k−1))  (0~1, 일치도)
                eff = float(stat) / (n * (k - 1)) if n * (k - 1) > 0 else float("nan")
                eff_label = "KendallW"
            else:
                a, b = cols[methods_here[0]], cols[methods_here[1]]
                if all(x == y for x, y in zip(a, b)):   # 차이가 전부 0이면 검정 불가
                    continue
                stat, pval = wilcoxon(a, b)   # p 는 exact(기본) — 소표본(n≈6)에 더 정확
                try:   # z 는 정규근사에서만 따로 얻어 효과크기 r 계산에 사용
                    z = float(getattr(wilcoxon(a, b, method="approx"), "zstatistic", np.nan))
                except TypeError:   # 구버전 scipy: method 인자 없음
                    z = np.nan
                stat, pval = float(stat), float(pval)
                test = "Wilcoxon"
                # 효과크기: r = |z| / sqrt(N)  (N=쌍 수; Rosenthal/Field 관례, 0.1/0.3/0.5=소/중/대)
                eff = abs(z) / np.sqrt(n) if np.isfinite(z) else float("nan")
                eff_label = "r"
            res[key] = {"stat": float(stat), "p": float(pval), "n": n,
                        "test": test, "methods": list(methods_here),
                        "eff": float(eff), "eff_label": eff_label}
        except Exception:
            pass
    return res


# ──────────────────────────────────────────────────────────────
# 3. 출력 + 그림
# ──────────────────────────────────────────────────────────────

LABEL = {"reach_rate": "목표 달성률", "completion_time": "완료 시간(s)↓",
         "min_err": "최소 오차↓", "path_ratio": "경로 효율↑",
         "sus": "SUS↑", "tlx": "NASA-TLX↓", "embodiment": "임베디먼트/주체감↑"}


def print_summary(agg, fried):
    print(f"\n{'#'*66}\n  사용자 평가 요약 (방식별 평균±SD, n=참가자수)\n{'#'*66}")
    keys = ["reach_rate", "completion_time", "min_err", "path_ratio",
            "sus", "tlx", "embodiment"]
    hdr = f"  {'지표':<16}" + "".join(f"{METHOD_LABEL[m]:>16}" for m in METHODS)
    print(hdr + "\n  " + "-" * (len(hdr) - 2))
    for k in keys:
        cells = []
        for m in METHODS:
            if k in agg[m]:
                mu, sd, n = agg[m][k]
                cells.append(f"{mu:.2f}±{sd:.2f}(n{n})")
            else:
                cells.append("-")
        print(f"  {LABEL.get(k,k):<16}" + "".join(f"{c:>16}" for c in cells))
    if fried:
        print("\n  유의성 검정(반복측정; 3방식=Friedman, 2방식=Wilcoxon) + 효과크기:")
        for k, r in fried.items():
            sig = "유의(p<.05)" if r["p"] < 0.05 else "비유의"
            stat_lbl = "chi2" if r.get("test") == "Friedman" else "W"
            mlabel = "/".join(METHOD_LABEL.get(m, m) for m in r.get("methods", METHODS))
            eff = r.get("eff", float("nan"))
            eff_str = (f" {r.get('eff_label','eff')}={eff:.2f}"
                       if eff == eff else "")   # nan 이면 생략
            print(f"    {LABEL.get(k,k):<16} [{r.get('test','?')}: {mlabel}] "
                  f"{stat_lbl}={r['stat']:.2f} p={r['p']:.3f}{eff_str} (n={r['n']}) → {sig}")
        print("    (효과크기: Wilcoxon r 0.1/0.3/0.5=소/중/대, Kendall W 0~1=방식 간 일치도)")
    print()


def plot(agg):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.font_manager as _fm
    except Exception as e:
        print(f"[경고] matplotlib 없음 — 그림 생략: {e}")
        return
    for _kf in ("Malgun Gothic", "AppleGothic", "NanumGothic"):
        try:
            _fm.findfont(_kf, fallback_to_default=False)
            plt.rcParams["font.family"] = _kf
            break
        except Exception:
            continue
    plt.rcParams.update({"font.size": 10, "axes.unicode_minus": False})

    panels = ["completion_time", "min_err", "path_ratio", "sus", "tlx", "embodiment"]
    panels = [k for k in panels if any(k in agg[m] for m in METHODS)]
    if not panels:
        print("[분석] 그릴 데이터 없음 — 과제/설문 CSV를 먼저 수집하세요.")
        return
    colors = {"direct": "#2f80ed", "keyframe": "#27ae60", "blend": "#8e44ad"}
    fig, axes = plt.subplots(1, len(panels), figsize=(3.0 * len(panels), 3.8), dpi=120)
    if len(panels) == 1:
        axes = [axes]
    for ax, k in zip(axes, panels):
        mus = [agg[m].get(k, (np.nan,))[0] for m in METHODS]
        sds = [agg[m].get(k, (0, 0))[1] if k in agg[m] else 0 for m in METHODS]
        ax.bar([METHOD_LABEL[m] for m in METHODS], mus,
               yerr=sds, capsize=4, color=[colors[m] for m in METHODS], width=0.6)
        ax.set_title(LABEL.get(k, k), fontsize=10)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.margins(y=0.2)
    fig.suptitle("사용자 평가: 세 제어 방식 비교 (평균±SD)", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    FIGS_DIR.mkdir(parents=True, exist_ok=True)
    out = FIGS_DIR / "study_results.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"[저장] {out}")


def write_summary_csv(agg, fried):
    """논문 §5.4 표에 바로 붙일 요약 CSV 저장.
    열: 지표, {방식}_mean/_sd, 검정, 통계량, p, 효과크기, n."""
    keys = ["reach_rate", "completion_time", "min_err", "path_ratio", "sus", "tlx", "embodiment"]
    out = STUDY_DIR / "analysis_summary.csv"
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        header = ["metric", "label"]
        for m in METHODS:
            header += [f"{m}_mean", f"{m}_sd", f"{m}_n"]
        header += ["test", "methods", "statistic", "p", "effect", "effect_type", "sig"]
        w.writerow(header)
        for k in keys:
            if not any(k in agg[m] for m in METHODS):
                continue
            row = [k, LABEL.get(k, k)]
            for m in METHODS:
                if k in agg[m]:
                    mu, sd, n = agg[m][k]
                    row += [round(mu, 3), round(sd, 3), n]
                else:
                    row += ["", "", ""]
            r = fried.get(k)
            if r:
                row += [r.get("test", ""), "/".join(r.get("methods", [])),
                        round(r["stat"], 3), round(r["p"], 4),
                        (round(r["eff"], 3) if r.get("eff") == r.get("eff") else ""),
                        r.get("eff_label", ""),
                        "yes" if r["p"] < 0.05 else "no"]
            else:
                row += ["", "", "", "", "", "", ""]
            w.writerow(row)
    print(f"[저장] {out}  (논문 표용 요약)")


def main():
    task = load_task_data()
    quest = load_questionnaire()
    if not task and not quest:
        print(f"[분석] {STUDY_DIR} 에 데이터 없음. 실험 후 다시 실행하세요.")
        print("  과제 CSV: main.py --study 로 생성, 설문 CSV: questionnaire.csv 수기 입력.")
        return
    print(f"[분석] 과제 세션 {len(task)}개, 설문 {len(quest)}개 로드")
    agg, participants = aggregate(task, quest)
    fried = significance_tests(task, quest, participants)
    print_summary(agg, fried)
    write_summary_csv(agg, fried)
    plot(agg)


if __name__ == "__main__":
    main()
