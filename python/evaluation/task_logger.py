"""
task_logger.py — 사용자 평가 '목표 포즈 따라가기' 과제 로거 (Unity 무관)
=========================================================================
졸업논문 사용자 평가(§3): 참가자가 세 제어 방식(Direct/Keyframe/Blend)으로
화면의 목표 아바타 포즈를 손으로 재현한다. 본 모듈은 main.py 런타임 루프가 매 프레임
내보내는 아바타 관절 출력(smoothed_joints)을 받아, 목표 포즈와의 오차·완료시간을
자동 측정·기록한다. 측정은 전적으로 Python 관절 출력 기준이라 Unity 수정이 필요 없다.

과제 모델
--------
- 목표 포즈 집합: 해당 동물의 대표 포즈(animal_poses.json)에서 N개 선택.
- 한 trial = 목표 1개. 참가자가 손으로 아바타를 목표에 맞춰 hold_frames 동안
  오차 임계 이내로 유지하면 '완료'. timeout_s 초과 시 '미완료(timeout)'.
- 방식 1개 블록 = 목표 N개 trial. 참가자당 3블록(방식) × N trial.

지표 (trial별)
-------------
- completion_time : 완료까지 걸린 시간(초). timeout이면 NaN.
- min_err / final_err : 정규화 평균 관절 오차(ROM 폭 대비, 0=완벽).
- reached : 완료 여부(bool).
- path_ratio : 오차 경로 효율 = net_reduction / total_path (1에 가까울수록 곧장 접근).
- n_frames : trial 프레임 수.

세션 CSV: 졸업논문/study/{participant}__{method}.csv (trial 요약)
세부 궤적: 졸업논문/study/raw/{participant}__{method}__t{idx}.csv (옵션)
"""

from __future__ import annotations

import csv
import json
import os
import time
from pathlib import Path
from typing import Optional

import numpy as np

_THIS = Path(__file__).resolve()
PY_ROOT = _THIS.parent.parent                       # python/
REPO_ROOT = PY_ROOT.parent
POSES_DIR = PY_ROOT / "data" / "animal_skeletons"
STUDY_DIR = REPO_ROOT / "졸업논문" / "study"


# ──────────────────────────────────────────────────────────────
# 타겟/스켈레톤 로드
# ──────────────────────────────────────────────────────────────

def load_skeleton_jmap(animal: str) -> dict:
    """{joint_id: joint_def} (axis/min_angle/max_angle 포함)."""
    path = POSES_DIR / f"{animal}.json"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        skel = json.load(f)
    return {j["id"]: j for j in skel.get("joints", [])}


def joint_scalar(jid: str, val, jmap: dict) -> float:
    """엔진 출력(float 또는 {x,y,z})을 그 관절의 지배 축 스칼라로."""
    axis = jmap.get(jid, {}).get("axis", "Y").lower()
    if isinstance(val, dict):
        return float(val.get(axis, val.get("y", 0.0)))
    return float(val)


# 연속 제어로 재현 불가한 트리거 애니(이름에 포함되면 타겟에서 제외)
_TRIGGER_ANIM_KEYS = ("death", "attack", "atack", "hit", "die", "damage", "takedamage")


def load_targets(animal: str, n: int = 6,
                 exclude_triggers: bool = True) -> list[tuple[str, dict]]:
    """animal_poses.json 에서 서로 다른 대표 포즈 n개 선택.

    목표 포즈는 연속 제어(Direct/Keyframe/Blend)로 재현 가능한 범위여야 하므로
    Death/Attack 같은 트리거 애니 포즈는 제외하고, rest(≈0) 포즈도 뺀 뒤
    남은 포즈를 궤적상 고르게(프레임 분산) n개 샘플한다."""
    path = POSES_DIR / f"{animal}_poses.json"
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        poses = json.load(f)

    def magnitude(pose: dict) -> float:
        tot = 0.0
        for jid, v in pose.items():
            if jid.startswith("_"):
                continue
            tot += sum(abs(x) for x in v.values()) if isinstance(v, dict) else abs(float(v))
        return tot

    def is_trigger(pose: dict) -> bool:
        anim = str(pose.get("_anim", "")).lower()
        return any(k in anim for k in _TRIGGER_ANIM_KEYS)

    cand = [(i, p) for i, p in enumerate(poses)
            if magnitude(p) > 5.0 and not (exclude_triggers and is_trigger(p))]
    if not cand:   # 전부 걸러지면 트리거 제외만 완화
        cand = [(i, p) for i, p in enumerate(poses) if magnitude(p) > 5.0]
    if not cand:
        cand = list(enumerate(poses))

    # 후보를 (anim, frame) 순서로 정렬 후 균등 샘플 → 다양한 자세 확보
    cand.sort(key=lambda ip: (str(ip[1].get("_anim", "")), ip[1].get("_frame", ip[0])))
    idxs = np.linspace(0, len(cand) - 1, min(n, len(cand))).round().astype(int)
    seen, out = set(), []
    for k in idxs:
        i, p = cand[int(k)]
        if i in seen:
            continue
        seen.add(i)
        out.append((f"{p.get('_anim','pose')}#{p.get('_frame', i)}", p))
    return out


# ──────────────────────────────────────────────────────────────
# 과제 세션
# ──────────────────────────────────────────────────────────────

class TargetPoseTask:
    def __init__(
        self,
        animal: str,
        jmap: dict,
        targets: list[tuple[str, dict]],
        mapped_joints: Optional[list[str]] = None,
        hold_frames: int = 12,
        err_threshold: float = 0.12,
        timeout_s: float = 25.0,
        save_raw: bool = True,
    ):
        self.animal = animal
        self.jmap = jmap
        self.targets = targets
        # 비교 대상 관절: 지정 없으면 타겟 포즈에 등장하는 비-'_' 관절 ∩ 스켈레톤
        if mapped_joints is None:
            js: set[str] = set()
            for _, pose in targets:
                js.update(k for k in pose if not k.startswith("_"))
            mapped_joints = sorted(js & set(jmap.keys())) or sorted(js)
        self.mapped_joints = mapped_joints
        self.hold_frames = hold_frames
        self.err_threshold = err_threshold
        self.timeout_s = timeout_s
        self.save_raw = save_raw

        self.participant = ""
        self.method = ""
        self._rows: list[dict] = []
        self._csv_path: Optional[Path] = None

        # trial 상태
        self._active = False
        self._idx = -1
        self._target_scalar: dict[str, float] = {}
        self._t0 = 0.0
        self._hold = 0
        self._min_err = float("inf")
        self._last_err = float("nan")
        self._traj: list[tuple[float, float]] = []
        self._reached = False
        self._completion_time = float("nan")

    # ── 세션 ──────────────────────────────────────────────
    def start_session(self, participant: str, method: str):
        self.participant = participant
        self.method = method
        self._rows = []
        STUDY_DIR.mkdir(parents=True, exist_ok=True)
        self._csv_path = STUDY_DIR / f"{participant}__{method}.csv"
        print(f"[STUDY] 세션 시작: 참가자={participant} 방식={method} "
              f"타겟 {len(self.targets)}개 → {self._csv_path}")

    def n_targets(self) -> int:
        return len(self.targets)

    def target_pose_joints(self, index: int) -> dict:
        """index 목표 포즈를 send_frame 형식({jid:{x,y,z}})으로 반환 — 미리보기용.
        float 로 저장된 관절은 지배축에 올려 xyz dict 로 변환."""
        if not (0 <= index < len(self.targets)):
            return {}
        _, pose = self.targets[index]
        out: dict[str, dict] = {}
        for jid, v in pose.items():
            if jid.startswith("_"):
                continue
            if isinstance(v, dict):
                out[jid] = {"x": float(v.get("x", 0.0)),
                            "y": float(v.get("y", 0.0)),
                            "z": float(v.get("z", 0.0))}
            else:
                axis = self.jmap.get(jid, {}).get("axis", "Y").lower()
                xyz = {"x": 0.0, "y": 0.0, "z": 0.0}
                xyz[axis if axis in xyz else "y"] = float(v)
                out[jid] = xyz
        return out

    def target_label(self, index: int) -> str:
        return self.targets[index][0] if 0 <= index < len(self.targets) else ""

    # ── trial ─────────────────────────────────────────────
    def start_trial(self, index: int) -> str:
        if not (0 <= index < len(self.targets)):
            raise IndexError(index)
        self._idx = index
        label, pose = self.targets[index]
        self._target_scalar = {
            jid: joint_scalar(jid, pose[jid], self.jmap)
            for jid in self.mapped_joints if jid in pose
        }
        self._t0 = time.time()
        self._hold = 0
        self._min_err = float("inf")
        self._last_err = float("nan")
        self._traj = []
        self._reached = False
        self._completion_time = float("nan")
        self._active = True
        print(f"[STUDY] trial {index+1}/{len(self.targets)} 시작 — 목표: {label}")
        return label

    def _error(self, live: dict) -> float:
        errs = []
        for jid, tv in self._target_scalar.items():
            if jid not in live:
                continue
            j = self.jmap.get(jid, {})
            span = (j.get("max_angle", 90.0) - j.get("min_angle", -90.0)) or 1.0
            lv = joint_scalar(jid, live[jid], self.jmap)
            errs.append(abs(lv - tv) / abs(span))
        return float(np.mean(errs)) if errs else float("nan")

    def update(self, live_joints: dict) -> dict:
        """매 프레임 호출. 반환: {active, err, elapsed, reached, done}."""
        if not self._active:
            return {"active": False}
        t_rel = time.time() - self._t0
        err = self._error(live_joints)
        if not np.isnan(err):
            self._last_err = err
            self._min_err = min(self._min_err, err)
            self._traj.append((round(t_rel, 3), round(err, 4)))
            if err <= self.err_threshold:
                self._hold += 1
            else:
                self._hold = 0
            if self._hold >= self.hold_frames and not self._reached:
                self._reached = True
                self._completion_time = t_rel
        done = self._reached or (t_rel >= self.timeout_s)
        return {"active": True, "err": err, "elapsed": t_rel,
                "reached": self._reached, "done": done}

    def end_trial(self):
        """현재 trial 종료 → 요약 행 기록."""
        if self._idx < 0:
            return
        label = self.targets[self._idx][0]
        # 경로 효율: net 오차 감소 / 전체 오차 경로 길이
        if len(self._traj) >= 2:
            errs = np.array([e for _, e in self._traj])
            path = float(np.sum(np.abs(np.diff(errs)))) + 1e-9
            net = float(errs[0] - errs.min())
            path_ratio = max(0.0, min(1.0, net / path))
            init_err = float(errs[0])
        else:
            path_ratio = float("nan")
            init_err = float("nan")
        row = {
            "participant": self.participant,
            "method": self.method,
            "animal": self.animal,
            "trial": self._idx + 1,
            "target": label,
            "reached": int(self._reached),
            "completion_time": (round(self._completion_time, 3)
                                if self._reached else ""),
            "min_err": round(self._min_err, 4) if self._min_err < float("inf") else "",
            "final_err": round(self._last_err, 4) if not np.isnan(self._last_err) else "",
            "init_err": round(init_err, 4) if not np.isnan(init_err) else "",
            "path_ratio": round(path_ratio, 4) if not np.isnan(path_ratio) else "",
            "n_frames": len(self._traj),
            "timed_out": int(not self._reached),
        }
        self._rows.append(row)
        self._write_summary()
        if self.save_raw:
            self._write_raw()
        status = "완료" if self._reached else "timeout"
        ct = f"{self._completion_time:.2f}s" if self._reached else "-"
        print(f"[STUDY] trial {self._idx+1} {status}  time={ct}  "
              f"min_err={row['min_err']}  path_ratio={row['path_ratio']}")
        self._active = False

    def _write_summary(self):
        if self._csv_path is None:
            return
        cols = ["participant", "method", "animal", "trial", "target", "reached",
                "completion_time", "min_err", "final_err", "init_err",
                "path_ratio", "n_frames", "timed_out"]
        with open(self._csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(self._rows)

    def _write_raw(self):
        raw_dir = STUDY_DIR / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        p = raw_dir / f"{self.participant}__{self.method}__t{self._idx+1}.csv"
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["t_rel", "err"])
            w.writerows(self._traj)

    def end_session(self) -> dict:
        if not self._rows:
            return {}
        reached = [r for r in self._rows if r["reached"] == 1]
        times = [float(r["completion_time"]) for r in reached if r["completion_time"] != ""]
        summary = {
            "participant": self.participant,
            "method": self.method,
            "n_trials": len(self._rows),
            "reached": len(reached),
            "reach_rate": round(len(reached) / len(self._rows), 3),
            "mean_time": round(float(np.mean(times)), 3) if times else float("nan"),
            "mean_min_err": round(float(np.mean(
                [float(r["min_err"]) for r in self._rows if r["min_err"] != ""])), 4),
        }
        print(f"[STUDY] 세션 종료: {summary}")
        return summary


# ──────────────────────────────────────────────────────────────
# 자체 테스트 (Unity·카메라 없이 합성 입력)
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--animal", default="spider")
    ap.add_argument("--n", type=int, default=4)
    args = ap.parse_args()

    jmap = load_skeleton_jmap(args.animal)
    targets = load_targets(args.animal, args.n)
    print(f"타겟 {len(targets)}개: {[t[0] for t in targets]}")
    task = TargetPoseTask(args.animal, jmap, targets, timeout_s=3.0,
                          hold_frames=3, save_raw=False)
    task.start_session("selftest", "direct")

    for i in range(len(targets)):
        label, pose = targets[i]
        task.start_trial(i)
        # 합성: 처음엔 0(rest)에서 시작해 목표로 수렴하는 손 입력을 흉내
        for step in range(40):
            alpha = min(1.0, step / 20.0)          # 0→1 수렴
            live = {}
            for jid in task.mapped_joints:
                if jid in pose:
                    tv = joint_scalar(jid, pose[jid], jmap)
                    live[jid] = alpha * tv          # rest(0)에서 목표로
            st = task.update(live)
            if st.get("done"):
                break
            time.sleep(0.01)
        task.end_trial()
    task.end_session()
    print("자체 테스트 완료.")
