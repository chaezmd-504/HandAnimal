"""parity 기준 생성 — 파이썬 원본 엔진(mapping_engine/keyframe_engine)의 출력을 py_out.json 으로.
실행: python gen_reference.py   (numpy 필요)
그 뒤 parity_test.mjs 가 engine.js(JS 포팅) 출력과 비교한다."""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# repo/졸업논문/web/tests -> repo/python
PY = HERE.parents[2] / "python"
sys.path.insert(0, str(PY))
os.chdir(str(PY))

import numpy as np
from mapping.mapping_engine import MappingEngine, _HAND_DOF_NAMES
from mapping.keyframe_engine import KeyframeMappingEngine

MAPPINGS = "data/mappings"
POSES = "data/animal_skeletons"
SKEL = json.load(open("data/animal_skeletons/spider.json", encoding="utf-8"))

def mk(ov):
    d = {n: 0.0 for n in _HAND_DOF_NAMES}; d.update(ov); return d

inputs = [
    {"name": "rest", "left": mk({}), "right": mk({})},
    {"name": "index_mid_bent",
     "left": mk({"index_mcp": 70, "index_pip": 100, "index_dip": 56, "middle_mcp": 60, "middle_pip": 90}),
     "right": mk({"index_mcp": 70, "index_pip": 100, "index_dip": 56})},
    {"name": "wrist_mixed",
     "left": mk({"wrist_flex": 40, "wrist_dev": -12, "ring_mcp": 50}),
     "right": mk({"wrist_flex": -30, "pinky_mcp": 60, "thumb_abd": 40})},
]
out = {"inputs": inputs, "direct": [], "keyframe": [], "recenter": None,
       "blend_inputs": [], "blend": [], "dof_inputs": [], "dof": []}

# ── computeDOF parity: hand_tracker.compute_dof_angles 를 cv2/mediapipe 없이 로드 ──
# (해당 함수들은 numpy 만 사용. 모듈 상단의 cv2/mp import·mp.tasks 접근을 피하려고
#  소스에서 순수 함수 구간만 추출해 exec 한다.)
import re as _re
_ht_src = (PY / "tracking" / "hand_tracker.py").read_text(encoding="utf-8")
_m = _re.search(r"(def calculate_bend_angle.*?)\n\ndef draw_landmarks", _ht_src, _re.S)
_ns = {"np": np}
exec(_m.group(1), _ns)
compute_dof_angles = _ns["compute_dof_angles"]

# 결정론적 합성 랜드마크 21개 (world 3D + img 2D). 해부학적 타당성 불필요 —
# 두 구현에 동일 입력을 주어 기하 계산이 bit-exact 인지만 본다.
_rng = np.random.default_rng(7)
def _mk_landmarks(spread=1.0):
    w = (_rng.standard_normal((21, 3)) * spread).round(4)
    w[0] = [0, 0, 0]                       # wrist 원점
    img = (_rng.standard_normal((21, 2)) * spread).round(4)
    return w, img
for _i in range(4):
    w, img = _mk_landmarks(1.0 if _i < 3 else 0.3)
    dof = compute_dof_angles([tuple(p) for p in w], [tuple(p) for p in img])
    out["dof_inputs"].append({"world": w.tolist(), "img": img.tolist()})
    out["dof"].append({k: round(float(v), 4) for k, v in dof.items()})

eng = MappingEngine(MAPPINGS); eng.set_animal("spider")
for inp in inputs:
    r = eng.transform_clamped({"left": inp["left"], "right": inp["right"]}, SKEL)
    out["direct"].append({k: round(float(v), 2) for k, v in r.items()})

eng2 = MappingEngine(MAPPINGS); eng2.set_animal("spider"); eng2.recenter_references(SKEL)
out["recenter"] = {k: round(float(v), 2) for k, v in eng2._cache["spider"]["reference_pose_A"].items()}

keng = KeyframeMappingEngine(MAPPINGS, POSES, temperature=8.0); keng.set_animal("spider")
def dom(v):
    if isinstance(v, dict):
        return max([v.get("x", 0.0), v.get("y", 0.0), v.get("z", 0.0)], key=abs)
    return float(v)
for inp in inputs:
    r = keng.transform_bilateral({"left": inp["left"], "right": inp["right"]})
    out["keyframe"].append({k: round(float(dom(v)), 2) for k, v in r.items()})

# ── Blend (transform_sequential — Walk cursor) : 결정론적 시퀀스 ──
# 상태 초기화 후 고정 손동작 시퀀스를 한 프레임씩 흘려보내며 매 스텝 포즈 기록.
keng._seq_prev_vec = None
keng._seq_speed_ema = 0.0
keng._seq_cursor = 0.0
blend_seq = [
    {"left": mk({}), "right": mk({})},
    {"left": mk({"index_mcp": 30, "middle_mcp": 20}),
     "right": mk({"index_mcp": 25})},
    {"left": mk({"index_mcp": 60, "middle_mcp": 55, "ring_mcp": 20}),
     "right": mk({"index_mcp": 50, "pinky_mcp": 30})},
    {"left": mk({"wrist_flex": 40, "index_mcp": 20}),
     "right": mk({"wrist_flex": -20, "middle_mcp": 40})},
    {"left": mk({"index_mcp": 10}), "right": mk({"index_mcp": 10})},
    {"left": mk({"ring_mcp": 70, "pinky_mcp": 60}),
     "right": mk({"ring_mcp": 65, "pinky_mcp": 55})},
]
out["blend_inputs"] = blend_seq
for step in blend_seq:
    r = keng.transform_sequential(
        {"left": step["left"], "right": step["right"]}, "Walk", SKEL,
        gain=0.02, dt=1.0, speed_ema=0.25)
    out["blend"].append({k: round(float(dom(v)), 2) for k, v in r.items()})

json.dump(out, open(HERE / "py_out.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("wrote", HERE / "py_out.json")
