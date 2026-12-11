// study_logic.js — study.html 의 순수(DOM 비의존) 로직. 단일 진실 원천.
// study.html 과 tests/study_logic_test.mjs 가 동일 코드를 사용한다.
import { clip, HD } from "./engine.js";

const round2 = v => Math.round(v * 100) / 100;

// ── 목표 포즈 선정 (도달 가능 보장 재설계) ───────────────────────────────
// 기존 방식(애니메이션의 "가장 극단적인 프레임"을 목표로)은 사람 손으로 재현 불가능한
// 아바타 포즈를 요구했다. 대신 "실제 손이 만들 수 있는 손 포즈"를 먼저 만들고, 그것을
// 순방향 매핑(transformDirect)해 아바타 목표를 얻는다. → 모든 목표가 설계상 재현 가능.
const FINGERS = ["index", "middle", "ring", "pinky"];

// 사람 손으로 가능한 자연 제스처 프로파일 (손가락 flex 세기 0~1).
// 단계별 난이도: 집중할 손가락 수를 늘려가며, 8다리 동시 정밀 제어 부담을 낮춘다.
// (사용성 테스트에서 '4손가락×양손 동시 재현'이 너무 어려워 일치도 상한이 생김 → 손가락 집중형으로 재설계)
// 이름은 참가자에게 보이는 '손 동작' 기준(동물 무관).
export const TARGET_PROFILES = [
  { name: "검지만 굽히기",     flex: { index: .75, middle: .15, ring: .10, pinky: .10 }, thumb: .30 },
  { name: "검지·중지 굽히기",  flex: { index: .65, middle: .65, ring: .20, pinky: .15 }, thumb: .35 },
  { name: "네 손가락 가볍게",  flex: { index: .45, middle: .45, ring: .45, pinky: .45 }, thumb: .40 },
  { name: "강하게 웅크림",     flex: { index: .80, middle: .80, ring: .75, pinky: .70 }, thumb: .55 },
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

export function pickTargets(E, nTrials = 3) {
  const out = [];
  for (const prof of TARGET_PROFILES.slice(0, nTrials)) {
    const h = handFromFlex(coupleFlex(prof.flex), prof.thumb);
    const pose = E.transformDirect({ left: h, right: h }, E.refA);  // 순방향 매핑 = 도달 가능
    const t = {};
    for (const j of E.MAPPED) t[j] = round2(+(pose[j] ?? 0));
    out.push({ name: prof.name, pose: t });
  }
  return out;
}

// ROM 정규화 RMS 오차 (0=완전 일치).
export function poseError(E, cur, tgt) {
  let s = 0, n = 0;
  for (const j of E.MAPPED) {
    const rm = E.ROM[j];
    const span = rm ? (rm[1] - rm[0]) : 180;
    const d = ((cur[j] ?? 0) - (tgt[j] ?? 0)) / (span + 1e-8);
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
