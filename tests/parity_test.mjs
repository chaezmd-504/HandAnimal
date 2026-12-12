// parity_test.mjs — JS 포팅(engine.js)이 파이썬 원본 엔진과 동일 출력을 내는지 검증.
// 실행 순서:  python gen_reference.py   →   node parity_test.mjs
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.resolve(HERE, "..");
const { createEngine, computeDOF, DOF_NAMES } = await import(pathToFileURL(path.join(WEB, "engine.js")).href);
const rd = p => JSON.parse(fs.readFileSync(p, "utf-8"));

const data = {
  mapping: rd(path.join(WEB, "data/spider_mapping.json")),
  skeleton: rd(path.join(WEB, "data/spider.json")),
  poses: rd(path.join(WEB, "data/spider_poses.json")),
  bone: rd(path.join(WEB, "data/bone_map_spider.json")),
};
const eng = createEngine(data, { temperature: 8.0 });
const py = rd(path.join(HERE, "py_out.json"));

function cmp(label, jsObj, pyObj, joints) {
  let maxd = 0, worst = null, n = 0;
  for (const j of joints) {
    if (!(j in pyObj)) continue;
    const a = +(jsObj[j] ?? 0), b = +(pyObj[j] ?? 0); const d = Math.abs(a - b);
    if (d > maxd) { maxd = d; worst = { j, a, b }; } n++;
  }
  const ok = maxd <= 0.02;
  console.log(`${ok ? "PASS" : "FAIL"}  ${label}  (joints=${n}, maxDiff=${maxd.toFixed(3)}${worst ? `, worst ${worst.j}: js=${worst.a} py=${worst.b}` : ""})`);
  return ok;
}

let all = true;

// computeDOF (손 랜드마크 → 20-DOF) : hand_tracker.compute_dof_angles 와 동일?
if (py.dof && py.dof_inputs) {
  const toXYZ = a => a.map(p => ({ x: p[0], y: p[1], z: p[2] ?? 0 }));
  py.dof_inputs.forEach((inp, i) => {
    const js = computeDOF(toXYZ(inp.world), toXYZ(inp.img));
    all &= cmp(`computeDOF[set${i}]`, js, py.dof[i], DOF_NAMES);
  });
}

all &= cmp("recenter refA", eng.refA, py.recenter, eng.MAPPED);
py.inputs.forEach((inp, i) => { all &= cmp(`direct[${inp.name}]`, eng.transformDirect({ left: inp.left, right: inp.right }, eng.refA0), py.direct[i], eng.MAPPED); });
py.inputs.forEach((inp, i) => { all &= cmp(`keyframe[${inp.name}]`, eng.transformKeyframe({ left: inp.left, right: inp.right }), py.keyframe[i], eng.MAPPED); });

// Blend (transform_sequential) — 상태 초기화 후 동일 시퀀스를 스텝별 비교
if (py.blend && py.blend_inputs) {
  eng.resetBlend();
  py.blend_inputs.forEach((step, i) => {
    // spike:Infinity → 동작 트리거 끔(웹 전용 확장). parity는 Python과 공유하는 Walk-커서 수학만 검증.
    const js = eng.transformBlend({ left: step.left, right: step.right }, { gain: 0.02, speedEma: 0.25, spike: Infinity });
    all &= cmp(`blend[step${i}]`, js, py.blend[i], eng.MAPPED);
  });
}

console.log("\n" + (all ? "✅ ALL PARITY CHECKS PASS" : "❌ SOME CHECKS FAILED"));
process.exit(all ? 0 : 1);
