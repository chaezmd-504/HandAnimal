// run_all.mjs — 웹앱 검증 일괄 실행: 기준 재생성 → parity(엔진) → study_logic.
// 실행:  node run_all.mjs       (python + node 필요)
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const PY = process.env.PYTHON || "python";

function step(name, cmd, args) {
  console.log(`\n── ${name} ──`);
  const r = spawnSync(cmd, args, { cwd: HERE, stdio: "inherit", encoding: "utf-8" });
  return r.status === 0;
}

const results = [];
results.push(["기준 생성 (gen_reference.py)", step("기준 생성", PY, ["gen_reference.py"])]);
results.push(["엔진 parity (Direct/Keyframe/Blend/recenter)", step("parity", "node", ["parity_test.mjs"])]);
results.push(["스터디 로직 (study_logic.js)", step("study_logic", "node", ["study_logic_test.mjs"])]);

console.log("\n══ 요약 ══");
let allOk = true;
for (const [name, ok] of results) { console.log(`${ok ? "✅" : "❌"}  ${name}`); allOk &&= ok; }
console.log(allOk ? "\n✅ 전체 통과" : "\n❌ 일부 실패");
process.exit(allOk ? 0 : 1);
