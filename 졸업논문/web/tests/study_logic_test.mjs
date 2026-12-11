// study_logic_test.mjs — study.html 의 순수 로직(study_logic.js) 검증. 카메라 불필요.
// 실행:  node study_logic_test.mjs
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.resolve(HERE, "..");
const { createEngine } = await import(pathToFileURL(path.join(WEB, "engine.js")).href);
const { pickTargets, poseError, scoreSurvey, pathRatio, coupleFlex, handFromFlex, TARGET_PROFILES } =
  await import(pathToFileURL(path.join(WEB, "study_logic.js")).href);
const rd = p => JSON.parse(fs.readFileSync(p, "utf-8"));

const data = {
  mapping: rd(path.join(WEB, "data/spider_mapping.json")),
  skeleton: rd(path.join(WEB, "data/spider.json")),
  poses: rd(path.join(WEB, "data/spider_poses.json")),
  bone: rd(path.join(WEB, "data/bone_map_spider.json")),
};
const E = createEngine(data, { temperature: 8.0 });

let pass = 0, fail = 0;
const ok = (cond, msg) => { if (cond) { pass++; console.log("PASS  " + msg); } else { fail++; console.log("FAIL  " + msg); } };
const approx = (a, b, t = 1e-9) => Math.abs(a - b) <= t;
const round2 = v => Math.round(v * 100) / 100;

// 1) pickTargets: 3개, 각 포즈가 MAPPED 전 관절 보유
const tg = pickTargets(E, 3);
ok(tg.length === 3, `pickTargets → 3개 목표 (got ${tg.length})`);
ok(tg.every(t => E.MAPPED.every(j => j in t.pose)), "각 목표 포즈가 MAPPED 전 관절 포함");
ok(tg.every(t => typeof t.name === "string" && t.name.length), "각 목표에 이름");

// 1b) 도달 가능성(핵심): 모든 목표 관절이 ROM 안 + 목표를 만든 손을 다시 매핑하면 동일(재현 가능)
ok(tg.every(t => E.MAPPED.every(j => { const rm = E.ROM[j]; return !rm || (t.pose[j] >= rm[0] - 1e-6 && t.pose[j] <= rm[1] + 1e-6); })),
   "모든 목표 관절이 ROM 범위 안 (도달 가능)");
{
  // 커플링 적용 손 → 순방향 매핑 결과가 목표와 일치해야 함(= 실제 손으로 재현 가능 증명)
  // 실제 TARGET_PROFILES[2]를 참조(하드코딩 금지 — 프로파일 변경 시 드리프트 방지)
  const p2 = TARGET_PROFILES[2];
  const h = handFromFlex(coupleFlex(p2.flex), p2.thumb);
  const reproduced = E.transformDirect({ left: h, right: h }, E.refA);
  ok(E.MAPPED.every(j => approx(round2(reproduced[j] ?? 0), tg[2].pose[j], 1e-6)),
     "목표를 만든 손 포즈를 다시 매핑하면 목표와 일치 (round-trip)");
}
// 1c) 손가락 간 커플링: 이웃 간 세기 차이가 입력보다 줄어든다(독립 극단 억제)
{
  const c = coupleFlex({ index: 1, middle: 0, ring: 0, pinky: 0 });
  ok(c.index < 1 && c.middle > 0, "coupleFlex: 한 손가락만 극단 입력해도 이웃이 함께 움직임");
}

// 2) poseError: 자기 자신 = 0, 다른 포즈 > 0, 대칭성
const A = tg[0].pose, B = tg[1].pose;
ok(approx(poseError(E, A, A), 0), "poseError(A,A)=0");
ok(poseError(E, A, B) > 0, "poseError(A,B)>0 (서로 다른 목표)");
ok(approx(poseError(E, A, B), poseError(E, B, A), 1e-9), "poseError 대칭");

// 3) poseError 단조성: 목표에서 조금 벗어나면 더 많이 벗어난 것보다 오차 작다
const nearMiss = {}, farMiss = {};
for (const j of E.MAPPED) { const rm = E.ROM[j], span = rm ? rm[1] - rm[0] : 180;
  nearMiss[j] = (A[j] ?? 0) + span * 0.05; farMiss[j] = (A[j] ?? 0) + span * 0.40; }
ok(poseError(E, nearMiss, A) < poseError(E, farMiss, A), "가까운 miss < 먼 miss (단조성)");

// 4) scoreSurvey: 경계값
//  전부 최악: SUS 홀수문항=1, 짝수문항=5 → 기여 0 → SUS=0
const worst = scoreSurvey([1,5,1,5,1,5,1,5,1,5], [20,20,20,20,20,20], [1,1,1,7]);
ok(approx(worst.sus, 0), `SUS 최악=0 (got ${worst.sus})`);
ok(approx(worst.tlx, 100), `TLX 최악(전부 20)=100 (got ${worst.tlx})`);
ok(approx(worst.embodiment, 1), `임베디먼트 최악=1 (got ${worst.embodiment})`);
//  전부 최상
const best = scoreSurvey([5,1,5,1,5,1,5,1,5,1], [0,0,0,0,0,0], [7,7,7,1]);
ok(approx(best.sus, 100), `SUS 최상=100 (got ${best.sus})`);
ok(approx(best.tlx, 0), `TLX 최상=0 (got ${best.tlx})`);
ok(approx(best.embodiment, 7), `임베디먼트 최상=7 (got ${best.embodiment})`);
//  중간
const mid = scoreSurvey([3,3,3,3,3,3,3,3,3,3], [10,10,10,10,10,10], [4,4,4,4]);
ok(approx(mid.sus, 50), `SUS 중간=50 (got ${mid.sus})`);
ok(approx(mid.tlx, 50), `TLX 중간=50 (got ${mid.tlx})`);
ok(approx(mid.embodiment, 4), `임베디먼트 중간=4 (got ${mid.embodiment})`);

// 5) pathRatio ∈ [0,1], 높을수록 좋음 (task_logger/analyze_study "경로 효율↑" 일치)
ok(pathRatio(0.5, 0.0, 0.5) === 1, "pathRatio 곧장 접근(net==path)=1");
ok(pathRatio(0.5, 0.0, 1.5) === round2(0.5/1.5), `pathRatio 3배 헤맴=${round2(0.5/1.5)} (<1) (got ${pathRatio(0.5,0.0,1.5)})`);
ok(pathRatio(0.5, 0.5, 0) === 1, "pathRatio 움직임 없음=1(기본)");
ok(pathRatio(0.5, 0.5, 1.0) === 0, "pathRatio 개선 없이 헤맴=0 (최악)");

// 6) 전체 '세션' 시뮬: rest 손 → Direct 출력이 refA 근처(델타0), 목표와의 오차 유한
const rest = Object.fromEntries((await import(pathToFileURL(path.join(WEB,"engine.js")).href)).DOF_NAMES.map(n=>[n,0]));
const dirOut = E.transformDirect({ left: rest, right: rest }, E.refA);
ok(E.MAPPED.every(j => Number.isFinite(dirOut[j])), "Direct(rest) 전 관절 유한값");
ok(Number.isFinite(poseError(E, dirOut, tg[0].pose)), "Direct(rest) vs 목표 오차 유한");

console.log(`\n${fail === 0 ? "✅ STUDY LOGIC OK" : "❌ FAILED"}  (pass=${pass}, fail=${fail})`);
process.exit(fail === 0 ? 0 : 1);
