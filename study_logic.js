// study_logic.js — study.html 의 순수(DOM 비의존) 로직. 단일 진실 원천.
// study.html 과 tests/study_logic_test.mjs 가 동일 코드를 사용한다.
import { clip, HD } from "./engine.js";

const round2 = v => Math.round(v * 100) / 100;

// ── 목표 포즈 선정 (도달 가능 보장 재설계) ───────────────────────────────
// 기존 방식(애니메이션의 "가장 극단적인 프레임"을 목표로)은 사람 손으로 재현 불가능한
// 아바타 포즈를 요구했다. 대신 "실제 손이 만들 수 있는 손 포즈"를 먼저 만들고, 그것을
// 순방향 매핑(transformDirect)해 아바타 목표를 얻는다. → 모든 목표가 설계상 재현 가능.
const FINGERS = ["index", "middle", "ring", "pinky"];

// 사람 손으로 가능한 자연 제스처 프로파일 (손가락 flex 세기 0~1; 0=쫙 폄, 1=꽉 굽힘).
// 서로 뚜렷이 다른 포즈(펴기/앞굽힘/뒤굽힘/전체굽힘)로 변화를 주되, 손가락 간 커플링으로 재현 가능 범위 유지.
// 이름은 참가자에게 보이는 '손 동작' 기준(동물 무관).
// 서로 '확연히 다른 다리 패턴'이 나오도록 극단 대비로 설계(측정상 frac RMS 거리 0.30~0.43,
// 완료 임계값 0.16의 2배 이상 → 눈으로 명확히 구별). 앞 3개가 스터디 목표(N_TRIALS=3).
// 수행이 쉬운 동작만 사용(한손 전부 or 한 손가락만) — 여러 손가락을 따로 움직이는 혼란 제거.
// 측정 구분도 0.37~0.51(완료 임계 0.16의 2배+). 앞 3개가 스터디 목표(N_TRIALS=3).
// 손가락이 카메라에 '보이는' 동작만(주먹=가려짐 제외). 수행 쉽고 추적 안정. 앞 3개가 스터디 목표.
export const TARGET_PROFILES = [
  { name: "손 쫙 펴기",        flex: { index: .05, middle: .05, ring: .05, pinky: .05 }, thumb: .15 },
  { name: "손가락 반만 굽히기", flex: { index: .50, middle: .50, ring: .50, pinky: .50 }, thumb: .40 },
  { name: "검지만 굽히기",     flex: { index: .92, middle: .05, ring: .05, pinky: .05 }, thumb: .40 },
  { name: "새끼만 굽히기",     flex: { index: .05, middle: .05, ring: .05, pinky: .92 }, thumb: .40 },
];

// 손가락 간 커플링(enslaving): 한 손가락만 독립으로 극단까지 가지 못하고 이웃이 함께 움직인다.
// 각 손가락을 이웃 평균 쪽으로 0.4 만큼 끌어당겨, 사람이 실제로 못 만드는 조합을 배제한다.
export function coupleFlex(flex) {
  const out = {};
  for (let i = 0; i < FINGERS.length; i++) {
    const f = FINGERS[i];
    const neigh = [flex[FINGERS[i - 1]], flex[FINGERS[i + 1]]].filter(v => v != null);
    const nm = neigh.length ? neigh.reduce((a, b) => a + b, 0) / neigh.length : flex[f];
    out[f] = 0.6 * flex[f] + 0.4 * nm;
  }
  return out;
}

// flex 세기 → 20-DOF 손 포즈. 손가락 내부는 computeDOF 의 커플링(mcp:pip:dip ≈ f:1.5f:0.8f)과
// 똑같이 만들어, 생성된 목표가 "실제 손 추적이 낼 수 있는" 포즈 공간 안에 있음을 보장한다.
export function handFromFlex(flex, thumb = 0.4) {
  const h = {};
  for (const d of ["wrist_flex", "wrist_dev", "wrist_rot"]) h[d] = HD[d].rest;
  for (const d of ["thumb_cmc", "thumb_abd", "thumb_mcp", "thumb_ip"])
    h[d] = HD[d].min + thumb * (HD[d].max - HD[d].min);
  if (HD.pinky_cmc) h.pinky_cmc = HD.pinky_cmc.rest;
  for (const f of FINGERS) {
    const base = flex[f] * 90;                               // computeDOF 출력(f∈0~90)과 동일 스케일
    h[f + "_mcp"] = clip(base, 0, HD[f + "_mcp"].max);
    h[f + "_pip"] = clip(base * 1.5, 0, HD[f + "_pip"].max);
    h[f + "_dip"] = clip(base * 0.8, 0, HD[f + "_dip"].max);
  }
  return h;
}

// method 별로 '그 방식의' 순방향 매핑으로 목표를 만든다 → 해당 방식에서 반드시 도달 가능.
// (Direct 목표는 Keyframe으로 못 가고 그 반대도 마찬가지 — 같은 손 제스처라도 방식마다 아바타 포즈가 다르므로
//  방식별 목표를 쓴다. 손 제스처(프로파일)는 동일해 과제 난이도는 방식 간 동일.)
export function pickTargets(E, nTrials = 3, method = "direct") {
  const fwd = method === "keyframe"
    ? (h) => E.transformKeyframe({ left: h, right: h })
    : (h) => E.transformDirect({ left: h, right: h }, E.refA);
  const out = [];
  for (const prof of TARGET_PROFILES.slice(0, nTrials)) {
    const h = handFromFlex(coupleFlex(prof.flex), prof.thumb);
    const pose = fwd(h);
    const t = {};
    for (const j of E.MAPPED) t[j] = round2(+(pose[j] ?? 0));
    const entry = { name: prof.name, pose: t, hand: h };   // hand: 이 목표를 만든 "정답 손"(=auto 테스트용)
    // Keyframe 목표는 실제 애니 프레임을 고르므로, 그 클립 위상도 기록 → 아바타를 FBX 클립으로 렌더(변형 0)
    if (method === "keyframe" && E.keyframeState) { const ks = E.keyframeState(); entry.clip = { anim: ks.anim, frac: ks.frac }; }
    out.push(entry);
  }
  return out;
}

// ROM 정규화 RMS 오차 (0=완전 일치).
// aim=true(거미): 아바타가 실제로 보여주는 값(|각도|/60, 0~1 clip — avatar3d aim 렌더와 동일)으로 비교해
// '보이는 대로 채점'한다. 부호·60°초과는 렌더에 반영되지 않으므로 각도 공간에서 재면 "비슷하게 생겼는데
// 일치도 낮음"이 생긴다. 말(axis)은 부호·크기를 그대로 렌더하므로 ROM 정규화 각도 오차를 쓴다.
const AIM_CAP = 40;   // avatar3d.js aim 모드의 frac = |angle|/AIM_CAP 과 반드시 일치
export function poseError(E, cur, tgt, aim = false) {
  let s = 0, n = 0;
  for (const j of E.MAPPED) {
    let d;
    if (aim) {
      const pc = clip(Math.abs(cur[j] ?? 0) / AIM_CAP, 0, 1);
      const pt = clip(Math.abs(tgt[j] ?? 0) / AIM_CAP, 0, 1);
      d = pc - pt;
    } else {
      const rm = E.ROM[j];
      const span = rm ? (rm[1] - rm[0]) : 180;
      d = ((cur[j] ?? 0) - (tgt[j] ?? 0)) / (span + 1e-8);
    }
    s += d * d; n++;
  }
  return Math.sqrt(s / n);
}

// 설문 채점. SUS(0~100↑), NASA-TLX(0~100↓), 임베디먼트(1~7↑).
// s: 10문항(1~5), t: 6문항(0~20), e: 4문항(1~7, 4번은 역채점).
export function scoreSurvey(s, t, e) {
  let sus = 0;
  for (let i = 0; i < 10; i++) sus += (i % 2 === 0) ? (s[i] - 1) : (5 - s[i]);
  sus *= 2.5;
  const tlx = t.reduce((a, b) => a + b, 0) / t.length * 5;
  const emb = (e[0] + e[1] + e[2] + (8 - e[3])) / 4;
  return { sus: round2(sus), tlx: round2(tlx), embodiment: round2(emb) };
}

// 경로 효율(path_ratio): 순 오차 감소 / 오차 변화 누적 ∈ [0,1]. 1=곧장 접근, 0=헤맴.
// (task_logger.py·analyze_study 의 "경로 효율↑" 정의와 일치 — 높을수록 좋음.)
export function pathRatio(errStart, errMin, pathAccum) {
  if (!(pathAccum > 0)) return 1;                         // 움직임 없음 = 헤맴 없음
  const net = Math.max((errStart ?? 0) - (isFinite(errMin) ? errMin : 0), 0);
  return round2(clip(net / pathAccum, 0, 1));
}
