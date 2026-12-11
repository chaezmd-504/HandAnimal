// avatar3d.js — 재사용 3D 아바타 렌더러 (model_test.html에서 검증된 로직)
// 거미: "다리 숙이기(aim)" / 말: "진짜축(Walk)". 관절 dict(jointId→각도)만 넣으면 포즈 적용.
import * as THREE from "three";
import { FBXLoader } from "three/addons/loaders/FBXLoader.js";

const norm = s => (s || "").toLowerCase().replace(/[^a-z0-9]/g, "");
const AX = { X: new THREE.Vector3(1,0,0), Y: new THREE.Vector3(0,1,0), Z: new THREE.Vector3(0,0,1) };

export const ANIMAL_CFG = {
  spider: { model:"models/spider.fbx", bone:"data/bone_map_spider.json", walk:/walk/i,            mode:"aim"  },
  horse:  { model:"models/horse.fbx",  bone:"data/bone_map_horse.json",  walk:/walk|run|gallop/i, mode:"axis" },
};

// canvas 하나에 아바타 하나. opts.tint(색), opts.ghost(반투명 목표)
export async function createAvatar3D(canvas, animal, opts = {}) {
  const cfg = ANIMAL_CFG[animal];
  if (!cfg) throw new Error("unknown animal " + animal);
  const tint  = opts.tint ?? 0x5fd38a;
  const ghost = !!opts.ghost;

  const cw = canvas.width, ch = canvas.height;   // 논리 CSS 크기 (버퍼 변경 전에 읽기)
  const renderer = new THREE.WebGLRenderer({ canvas, antialias:true, alpha:true });
  renderer.setPixelRatio(devicePixelRatio);
  renderer.setSize(cw, ch, true);                // updateStyle=true → CSS도 cw×ch로 고정
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(45, cw / ch, 0.1, 100000);
  scene.add(new THREE.AmbientLight(0xffffff, 0.9));
  const dl = new THREE.DirectionalLight(0xffffff, 0.9); dl.position.set(1, 2, 1); scene.add(dl);

  const bone = await fetch(cfg.bone).then(r => r.json());
  const jointMap = {};
  for (const [jid, info] of Object.entries(bone.joint_map || {}))
    jointMap[jid] = { axis:(info.axis||"X").toUpperCase(), boneName:(info.unity_path||"").split("/").pop() };

  const bones = {}, bonesNorm = {};
  let trueAxis = {}, legAim = {};
  const bodyCenter = new THREE.Vector3();
  const mode = cfg.mode;

  const obj = await new Promise((res, rej) => new FBXLoader().load(cfg.model, res, undefined, rej));
  scene.add(obj);
  const box = new THREE.Box3().setFromObject(obj);
  const size = box.getSize(new THREE.Vector3()), ctr = box.getCenter(new THREE.Vector3());
  bodyCenter.copy(ctr);
  const maxd = Math.max(size.x, size.y, size.z) || 1;
  camera.position.set(ctr.x + maxd*1.2, ctr.y + maxd*0.6, ctr.z + maxd*1.6);
  camera.lookAt(ctr);

  obj.traverse(o => {
    if (o.isMesh) o.material = new THREE.MeshStandardMaterial({
      color: tint, transparent: ghost, opacity: ghost ? 0.4 : 1.0, roughness: 0.85, metalness: 0.0,
      depthWrite: !ghost,
    });
    if (o.isBone || o.type === "Bone") {
      const rec = { bone:o, rest:o.quaternion.clone() };
      bones[o.name] = rec; bonesNorm[norm(o.name)] = rec;
    }
  });

  const clips = obj.animations || [];
  const walk = clips.find(c => cfg.walk.test(c.name)) || clips.find(c => /attack|run|idle/i.test(c.name)) || clips[0];
  if (walk) trueAxis = extractAxes(walk);
  orientAxesTuck();
  buildLegAim();

  // blend 모드용: 모든 FBX 클립을 일시정지로 올려두고, 한 번에 하나만 활성화해 위상 제어
  let mixer = null; const actions = {}; let activeAnim = null;
  if (clips.length) {
    mixer = new THREE.AnimationMixer(obj);
    for (const c of clips) {
      const a = mixer.clipAction(c); a.play(); a.paused = true; a.enabled = false; a.setEffectiveWeight(0);
      actions[norm(c.name)] = { action: a, dur: c.duration || 1 };
    }
  }
  function keyFor(animName) {
    const t = norm(animName), ks = Object.keys(actions);
    return ks.find(k => k === t) || ks.find(k => k.endsWith(t)) || ks.find(k => k.includes(t)) || null;
  }

  (function tick(){ renderer.render(scene, camera); requestAnimationFrame(tick); })();

  function setJoints(joints) {
    joints = joints || {};
    if (mode === "aim") {
      const IDENT = new THREE.Quaternion();
      for (const [jid, jm] of Object.entries(jointMap)) {
        const a = legAim[jm.boneName]; if (!a) continue;
        const mir = jid[0]==="l" ? "r"+jid.slice(1) : jid[0]==="r" ? "l"+jid.slice(1) : jid;
        const pv = Math.abs(joints[jid] ?? 0), pm = Math.abs(joints[mir] ?? pv);
        const frac = Math.min(1, ((pv+pm)/2) / 60);
        const qFull = new THREE.Quaternion().setFromUnitVectors(a.curDir, a.targetDir);
        const qAmt  = new THREE.Quaternion().slerpQuaternions(IDENT, qFull, frac);
        const restWorld = a.parentWQ.clone().multiply(a.rest);
        const desired   = qAmt.clone().multiply(restWorld);
        a.bone.quaternion.copy(a.parentWQ.clone().invert().multiply(desired));
      }
    } else {
      for (const [jid, jm] of Object.entries(jointMap)) {
        const rec = bonesNorm[norm(jm.boneName)]; if (!rec) continue;
        const tv = trueAxis[norm(jm.boneName)];
        const axis = tv || AX[jm.axis] || AX.X;
        const q = new THREE.Quaternion().setFromAxisAngle(axis, (joints[jid] ?? 0) * Math.PI/180);
        rec.bone.quaternion.copy(rec.rest).multiply(q);
      }
    }
  }
  // blend 전용: 지정 애니메이션 클립을 위상(0~1)으로 적용 → 실제 gait/동작이 보임
  function setAnimPhase(animName, frac) {
    if (!mixer) return;
    const key = keyFor(animName) || keyFor("walk") || Object.keys(actions)[0];
    const e = key && actions[key]; if (!e) return;
    if (activeAnim !== key) {
      for (const k in actions) { const on = (k === key); actions[k].action.enabled = on; actions[k].action.setEffectiveWeight(on ? 1 : 0); }
      activeAnim = key;
    }
    e.action.time = (((frac % 1) + 1) % 1) * e.dur;
    mixer.update(0);
  }
  const setWalkPhase = frac => setAnimPhase("walk", frac);   // 하위호환

  setJoints({}); // rest 포즈로 시작

  return { setJoints, setAnimPhase, setWalkPhase, hasWalkClip: !!mixer,
           matchedBones: Object.keys(bones).length, mappedBones: Object.keys(jointMap).length, renderer, scene, camera };

  // ── 헬퍼 (함수 선언이라 hoisting됨) ──
  function tipOf(b){ let c=b; for(let i=0;i<4;i++){const ch=c.children.find(x=>x.isBone); if(!ch)break; c=ch;} return c.getWorldPosition(new THREE.Vector3()); }

  function extractAxes(clip){
    const map={};
    for(const tr of clip.tracks){
      if(!/\.quaternion$/.test(tr.name)) continue;
      const bn=tr.name.replace(/\.quaternion$/,"").split("/").pop();
      const v=tr.values, n=Math.floor(v.length/4); if(n<2) continue;
      const q0=new THREE.Quaternion(v[0],v[1],v[2],v[3]).invert();
      let bestAng=0,best=null;
      for(let i=1;i<n;i++){
        const qi=new THREE.Quaternion(v[i*4],v[i*4+1],v[i*4+2],v[i*4+3]);
        const d=q0.clone().multiply(qi); const ang=2*Math.acos(Math.min(1,Math.abs(d.w)));
        if(ang>bestAng){ bestAng=ang; best=d; }
      }
      if(best){ const s=Math.sqrt(Math.max(0,1-best.w*best.w)); if(s>1e-5){
        const ax=new THREE.Vector3(best.x/s,best.y/s,best.z/s); if(best.w<0) ax.multiplyScalar(-1);
        map[norm(bn)]=ax; } }
    }
    return map;
  }

  function orientAxesTuck(){
    for(const jm of Object.values(jointMap)){
      const rec=bonesNorm[norm(jm.boneName)]; const ax=trueAxis[norm(jm.boneName)];
      if(!rec||!ax) continue;
      rec.bone.updateWorldMatrix(true,true);
      const p0=tipOf(rec.bone);
      const q=new THREE.Quaternion().setFromAxisAngle(ax, 12*Math.PI/180);
      rec.bone.quaternion.copy(rec.rest).multiply(q); rec.bone.updateWorldMatrix(false,true);
      const p1=tipOf(rec.bone);
      rec.bone.quaternion.copy(rec.rest); rec.bone.updateWorldMatrix(false,true);
      const dY=p1.y-p0.y;
      const r0=Math.hypot(p0.x-bodyCenter.x,p0.z-bodyCenter.z), r1=Math.hypot(p1.x-bodyCenter.x,p1.z-bodyCenter.z);
      if(dY+(r1-r0)*0.5>0) ax.multiplyScalar(-1);
    }
  }

  function buildLegAim(){
    const DOWN=new THREE.Vector3(0,-1,0); legAim={};
    for(const jm of Object.values(jointMap)){
      const rec=bonesNorm[norm(jm.boneName)]; if(!rec) continue;
      rec.bone.updateWorldMatrix(true,true);
      const bp=rec.bone.getWorldPosition(new THREE.Vector3());
      const tip=tipOf(rec.bone);
      const curDir=tip.clone().sub(bp); if(curDir.lengthSq()<1e-8) continue; curDir.normalize();
      const inward=new THREE.Vector3(bodyCenter.x-bp.x,0,bodyCenter.z-bp.z);
      if(inward.lengthSq()<1e-8) inward.set(-curDir.x,0,-curDir.z);
      inward.normalize();
      const targetDir=DOWN.clone().add(inward.multiplyScalar(0.45)).normalize();
      const pq=rec.bone.parent.getWorldQuaternion(new THREE.Quaternion());
      legAim[jm.boneName]={ bone:rec.bone, rest:rec.rest.clone(), parentWQ:pq, curDir, targetDir };
    }
  }
}
