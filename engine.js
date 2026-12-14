// engine.js — 파이썬 mapping_engine.py / keyframe_engine.py 의 JS 포팅 (단일 진실 원천)
// 앱(study.html)과 parity 테스트(tests/parity_test.mjs)가 동일 코드를 사용한다.

export const HAND_DOFS=[
 {name:"wrist_flex",min:-70,max:70,rest:0},{name:"wrist_dev",min:-25,max:25,rest:0},{name:"wrist_rot",min:-90,max:90,rest:0},
 {name:"thumb_cmc",min:0,max:60,rest:20},{name:"thumb_abd",min:0,max:70,rest:15},{name:"thumb_mcp",min:0,max:60,rest:20},{name:"thumb_ip",min:0,max:80,rest:15},
 {name:"index_mcp",min:0,max:90,rest:10},{name:"index_pip",min:0,max:110,rest:10},{name:"index_dip",min:0,max:90,rest:10},
 {name:"middle_mcp",min:0,max:90,rest:10},{name:"middle_pip",min:0,max:110,rest:10},{name:"middle_dip",min:0,max:90,rest:10},
 {name:"ring_mcp",min:0,max:90,rest:10},{name:"ring_pip",min:0,max:110,rest:10},{name:"ring_dip",min:0,max:90,rest:10},
 {name:"pinky_cmc",min:0,max:30,rest:5},{name:"pinky_mcp",min:0,max:80,rest:10},{name:"pinky_pip",min:0,max:100,rest:10},{name:"pinky_dip",min:0,max:80,rest:10}];
export const DOF_NAMES=HAND_DOFS.map(d=>d.name);
export const HD=Object.fromEntries(HAND_DOFS.map(d=>[d.name,d]));
export const DOF_IDX=Object.fromEntries(DOF_NAMES.map((n,i)=>[n,i]));

const sub=(a,b)=>({x:a.x-b.x,y:a.y-b.y,z:(a.z||0)-(b.z||0)});
const dot=(a,b)=>a.x*b.x+a.y*b.y+(a.z||0)*(b.z||0);
const vnorm=a=>Math.hypot(a.x,a.y,(a.z||0));
const cross=(a,b)=>({x:a.y*b.z-a.z*b.y,y:a.z*b.x-a.x*b.z,z:a.x*b.y-a.y*b.x});
export const clip=(v,lo,hi)=>Math.min(hi,Math.max(lo,v));
const round2=v=>Math.round(v*100)/100;
function bendAngle(p1,p2,p3){const v1=sub(p1,p2),v2=sub(p3,p2),n1=vnorm(v1),n2=vnorm(v2);if(n1===0||n2===0)return 0;return Math.acos(clip(dot(v1,v2)/(n1*n2),-1,1))*180/Math.PI;}
function palmLocal3D(lm){const o=lm[0];const vx0=sub(lm[5],o);const xl=vnorm(vx0);if(xl<1e-8)return lm;const vx={x:vx0.x/xl,y:vx0.y/xl,z:vx0.z/xl};let vz=cross(sub(lm[5],o),sub(lm[17],o));const zl=vnorm(vz);if(zl<1e-8)return lm;vz={x:vz.x/zl,y:vz.y/zl,z:vz.z/zl};const vy=cross(vz,vx);return lm.map(p=>{const d=sub(p,o);return{x:dot(vx,d),y:dot(vy,d),z:dot(vz,d)};});}
function imgPalmLocal2D(img){const o=img[0];let vx=sub(img[5],o);const xl=Math.hypot(vx.x,vx.y);if(xl<1e-8)return img.map(p=>({x:p.x,y:p.y,z:0}));vx={x:vx.x/xl,y:vx.y/xl};const vy={x:-vx.y,y:vx.x};return img.map(p=>{const dx=p.x-o.x,dy=p.y-o.y;return{x:vx.x*dx+vx.y*dy,y:vy.x*dx+vy.y*dy,z:0};});}

// MediaPipe 랜드마크 → 20-DOF (hand_tracker.compute_dof_angles 포팅)
export function computeDOF(world,img){
  const r={};
  const vIdx=sub(world[5],world[0]),vPnk=sub(world[17],world[0]);let pn=cross(vIdx,vPnk);const nl=vnorm(pn);if(nl>1e-8){pn={x:pn.x/nl,y:pn.y/nl,z:pn.z/nl};}
  r.wrist_flex=clip(Math.asin(clip(pn.y,-1,1))*180/Math.PI*(70/90),-70,70);
  r.wrist_dev=clip(Math.asin(clip(pn.x,-1,1))*180/Math.PI*(25/90),-25,25);
  const vs={x:world[5].x-world[17].x,y:world[5].y-world[17].y};
  r.wrist_rot=clip(Math.atan2(-vs.y,vs.x)*180/Math.PI,-90,90);
  const c3=palmLocal3D(world);
  r.thumb_cmc=clip(180-bendAngle(c3[0],c3[1],c3[2]),0,60);r.thumb_abd=clip(bendAngle(c3[5],c3[0],c3[1]),0,70);
  r.thumb_mcp=clip(180-bendAngle(c3[1],c3[2],c3[3]),0,60);r.thumb_ip=clip(180-bendAngle(c3[2],c3[3],c3[4]),0,80);
  const c2=imgPalmLocal2D(img);
  r.index_mcp=clip(180-bendAngle(c2[0],c2[5],c2[6]),0,90);r.index_pip=clip(180-bendAngle(c2[5],c2[6],c2[7]),0,110);r.index_dip=clip(180-bendAngle(c2[6],c2[7],c2[8]),0,90);
  r.middle_mcp=clip(180-bendAngle(c2[0],c2[9],c2[10]),0,90);r.middle_pip=clip(180-bendAngle(c2[9],c2[10],c2[11]),0,110);r.middle_dip=clip(180-bendAngle(c2[10],c2[11],c2[12]),0,90);
  r.ring_mcp=clip(180-bendAngle(c2[0],c2[13],c2[14]),0,90);r.ring_pip=clip(180-bendAngle(c2[13],c2[14],c2[15]),0,110);r.ring_dip=clip(180-bendAngle(c2[14],c2[15],c2[16]),0,90);
  r.pinky_cmc=clip(180-bendAngle(c2[13],c2[17],c2[18]),0,30);r.pinky_mcp=clip(180-bendAngle(c2[0],c2[17],c2[18]),0,80);r.pinky_pip=clip(180-bendAngle(c2[17],c2[18],c2[19]),0,100);r.pinky_dip=clip(180-bendAngle(c2[18],c2[19],c2[20]),0,80);
  const PK=1.5,DK=0.8;
  for(const fn of ["index","middle","ring","pinky"]){const f=r[fn+"_mcp"]*0.55+r[fn+"_pip"]/PK*0.30+r[fn+"_dip"]/DK*0.15;r[fn+"_mcp"]=clip(f,0,90);r[fn+"_pip"]=clip(f*PK,0,110);r[fn+"_dip"]=clip(f*DK,0,90);}
  return r;
}

export const dofVec=d=>DOF_NAMES.map(n=>+(d?.[n]??0));
export function softmax(x){const m=Math.max(...x);const e=x.map(v=>Math.exp(v-m));const s=e.reduce((a,b)=>a+b,0);return e.map(v=>v/s);}

// data = {mapping, skeleton, poses, bone}  (각 JSON 파싱 결과)
export function createEngine(data,{temperature=8.0}={}){
  const MAP=data.mapping, SKEL=data.skeleton, POSES=data.poses, BONE=data.bone||{};
  const ROM=Object.fromEntries((SKEL.joints||[]).map(j=>[j.id,[j.min_angle,j.max_angle]]));
  const BILATERAL=MAP.mode==="bilateral"||Object.values(MAP.mapping).some(i=>i.hand);
  const refH=MAP.reference_pose_H, refA0=MAP.reference_pose_A;

  const MAPPED=[], LEGS=[];
  for(const[jid,info]of Object.entries(MAP.mapping)){
    const segs=[jid,...(info.chain_followers||[]).map(f=>f.id)];
    LEGS.push({side:info.hand||"right",segs});
    for(const j of segs) if(!MAPPED.includes(j)) MAPPED.push(j);
  }

  function recenter(base){
    const A={...base};
    const proj=(jid,hn)=>{if(ROM[jid]){const[a,b]=ROM[jid];A[jid]=round2(a+hn*(b-a));}};
    for(const[jid,info]of Object.entries(MAP.mapping)){
      const hd=HD[info.hand_dof_name];if(!hd)continue;const hand=info.hand||"right";
      const src=BILATERAL?refH[hand]:refH;const href=(src&&info.hand_dof_name in src)?src[info.hand_dof_name]:hd.rest;
      let hn=clip((href-hd.min)/(hd.max-hd.min+1e-8),0,1);
      proj(jid,hn);for(const f of(info.chain_followers||[]))proj(f.id,hn);
    }
    return A;
  }
  const refA=recenter(refA0);

  // Direct (mapping_engine.transform_bilateral + transform_clamped)
  function transformDirect(hands,refAUsed=refA){
    const res={};
    for(const[jid,info]of Object.entries(MAP.mapping)){
      const hand=info.hand||"right",dof=info.hand_dof_name,scale=info.scale_factor,aRef=refAUsed[jid]||0;
      const dd=BILATERAL?hands[hand]:(hands.right||hands.left);let primary;
      if(!dd||!Object.keys(dd).length){primary=round2(aRef);}
      else{const hCur=dd[dof]||0;const src=BILATERAL?refH[hand]:refH;const hRef=(src&&dof in src)?src[dof]:hCur;
        let delta=hCur-hRef;const DZ=5;if(Math.abs(delta)<DZ)delta=0;else delta-=DZ*(delta>0?1:-1);primary=round2(aRef+delta*scale);}
      res[jid]=primary;const d2=primary-(refAUsed[jid]||0);
      for(const f of(info.chain_followers||[]))res[f.id]=round2((refAUsed[f.id]||0)+d2*f.ratio);
    }
    for(const j in res){const rm=ROM[j];if(rm)res[j]=clip(res[j],rm[0],rm[1]);}
    return res;
  }

  // Keyframe (keyframe_engine._build_keyframes + _blend)  — 전체 20-DOF 거리 (파이썬 _blend 와 동일)
  const TRIGGERS=POSES.map(pose=>{
    const tl=dofVec(BILATERAL?refH.left:refH), tr=dofVec(BILATERAL?refH.right:refH);
    for(const[jid,info]of Object.entries(MAP.mapping)){
      const aRef=+(refA0[jid]??0);const raw=pose[jid];
      let aVal; if(raw&&typeof raw==="object"){aVal=[raw.x||0,raw.y||0,raw.z||0].reduce((a,b)=>Math.abs(b)>Math.abs(a)?b:a,0);}else{aVal=+(raw??aRef);}
      const scale=+info.scale_factor;const dof=info.hand_dof_name;const hand=info.hand||"right";
      if(Math.abs(scale)<1e-6||DOF_IDX[dof]==null)continue;
      const src=BILATERAL?refH[hand]:refH;const refh=+(src?.[dof]??0);const hVal=refh+(aVal-aRef)/scale;const idx=DOF_IDX[dof];
      if(hand==="left")tl[idx]=hVal;else tr[idx]=hVal;
    }
    return{left:tl,right:tr};
  });
  function l2full(a,b){let s=0;for(let i=0;i<a.length;i++){const d=a[i]-b[i];s+=d*d;}return Math.sqrt(s);}
  function poseScalar(pose,jid){const raw=pose[jid];if(raw&&typeof raw==="object")return [raw.x||0,raw.y||0,raw.z||0].reduce((a,b)=>Math.abs(b)>Math.abs(a)?b:a,0);return +(raw??0);}
  // 애니별 최대 프레임 인덱스 — dominant 포즈를 FBX 클립 위상(0~1)으로 변환해 '실제 애니 프레임' 그대로 렌더
  const ANIM_MAXF={};for(const p of POSES){const f=p._frame||0;if(f>(ANIM_MAXF[p._anim]||0))ANIM_MAXF[p._anim]=f;}
  // walk 애니 1종 선정(blend의 WALK_NAME과 동일 규칙: 정확히 'walk' 우선, 없으면 walk 포함 첫째) — WalkBack 등 제외
  const ALL_ANIMS=[...new Set(POSES.map(p=>p._anim))];
  const WALK_ANIM=ALL_ANIMS.find(k=>/^walk$/i.test(k))||ALL_ANIMS.find(k=>/walk/i.test(k))||ALL_ANIMS[0];
  // walkOnly=true면 이 walk 애니 포즈만 블렌드(공격/죽음/뒤로걷기 등 비보행 제외)
  const WALK_POSE_IDX=POSES.map((p,i)=>p._anim===WALK_ANIM?i:-1).filter(i=>i>=0);
  let kfStateObj={anim:(POSES[0]?._anim)||"Walk",frac:0};
  function transformKeyframe(hands,walkOnly=false){
    const hl=dofVec(hands.left||{}),hr=dofVec(hands.right||{});
    const cand=(walkOnly&&WALK_POSE_IDX.length)?WALK_POSE_IDX:POSES.map((_,i)=>i);
    const dist=cand.map(i=>{const t=TRIGGERS[i];return BILATERAL?(l2full(hl,t.left)+l2full(hr,t.right)):l2full(hr,t.right);});
    const wv=softmax(dist.map(d=>-d*temperature));
    let bk=0;for(let k=1;k<wv.length;k++)if(wv[k]>wv[bk])bk=k;   // dominant 포즈(argmax)
    const bp=POSES[cand[bk]];const mf=ANIM_MAXF[bp._anim]||1;
    kfStateObj={anim:bp._anim,frac:mf?((bp._frame||0)/mf):0};
    const res={};for(const j of MAPPED){let v=0;for(let k=0;k<cand.length;k++)v+=wv[k]*poseScalar(POSES[cand[k]],j);res[j]=round2(v);}
    return res;
  }
  function keyframeState(){return kfStateObj;}   // 마지막 transformKeyframe의 dominant 애니/위상

  // Blend — 다중 애니메이션 상태머신 (Unity 본체 설계):
  //  · 평소: Walk 연속 재생, 손 움직임 "양"이 보행 커서 속도 (= 기존 transform_sequential)
  //  · 손 DOF가 '급변'하면 동작(Attack) 애니메이션을 처음~끝 1회 재생 후 Walk로 복귀
  //  닮은 프레임 혼동을 피하려 기하 최근접이 아니라 '사건(급변) 트리거'로 동작을 구분한다.
  const BY_ANIM={}; for(const po of POSES){(BY_ANIM[po._anim]=BY_ANIM[po._anim]||[]).push(po);}
  for(const k in BY_ANIM) BY_ANIM[k].sort((a,b)=>a._frame-b._frame);
  // 애니 이름은 동물마다 다름(거미 "Walk" / 말 "Horse_001_walk"). 이름 정규식으로 탐지 → 동물 불문 동작.
  const ANIM_KEYS=Object.keys(BY_ANIM);
  const WALK_NAME=ANIM_KEYS.find(k=>/^walk$/i.test(k))||ANIM_KEYS.find(k=>/walk/i.test(k))||ANIM_KEYS[0];
  const WALK=BY_ANIM[WALK_NAME]||[];
  const ACTION_NAME=ANIM_KEYS.find(k=>/attack|death|bite|kick/i.test(k))||null;
  const ACTION=ACTION_NAME?BY_ANIM[ACTION_NAME]:[];
  // 동작 애니의 '특징 DOF 서명' — 그 애니에서 가장 많이 움직이는 관절(=실제로 변하는 것)을 담당하는
  // 손 DOF에 가중치를 둔 40차원 단위벡터(왼손 0~19 + 오른손 20~39). Attack이면 검지(index_dip)가 지배적.
  // 손의 급변이 이 방향과 정렬될 때만 = '그 동작 특유의 손가락 움직임'일 때만 트리거한다.
  // 다리를 실제로 구동하는 DOF 위치(40차원 중). 트리거 판정은 이 공간에서만 — 손가락 굽힘 시
  // mcp/pip/dip이 커플링돼 같이 움직이므로, 다리 구동 DOF(예: index_dip)로 손가락 단위 움직임을 대표.
  const NB=DOF_NAMES.length;
  const MAPPED_POS=[...new Set(Object.values(MAP.mapping).map(i=>(i.hand==="left"?0:NB)+i.hand_dof_idx).filter(p=>!isNaN(p)))];
  function animSignature(frames){
    if(!frames||frames.length<2)return null;
    const w=new Array(NB*2).fill(0);
    for(const[jid,info]of Object.entries(MAP.mapping)){
      const d=info.hand_dof_idx;if(d==null)continue;
      let mn=1e9,mx=-1e9;for(const f of frames){const v=poseScalar(f,jid);if(v<mn)mn=v;if(v>mx)mx=v;}
      w[(info.hand==="left"?0:NB)+d]+=(mx-mn);
    }
    const n=Math.hypot(...w);return n<1e-8?null:w.map(v=>v/n);
  }
  const ACTION_SIG=animSignature(ACTION);
  let seqCursor=0,seqPrev=null,seqEma=0,charEma=0;
  let actionPhase=-1,cooldown=0;              // actionPhase<0 = Walk 모드
  let blendStateObj={anim:WALK_NAME,frac:0};
  function resetBlend(){seqCursor=0;seqPrev=null;seqEma=0;charEma=0;actionPhase=-1;cooldown=0;blendStateObj={anim:WALK_NAME,frac:0};}
  // 프레임 리스트를 실수 커서에서 보간 (Euler 최단경로)
  function interpFrames(list,cursor){
    const n=list.length;if(!n)return{};
    const lo=Math.floor(cursor)%n,hi=Math.min(lo+1,n-1),t=cursor-Math.floor(cursor);
    const sp=(a,b)=>{const d=(((b-a+180)%360)+360)%360-180;return a+d*t;};
    const res={};for(const j of MAPPED){res[j]=round2(sp(poseScalar(list[lo],j),poseScalar(list[hi],j)));}
    return res;
  }
  function transformBlend(hands,{gain=0.02,speedEma=0.25,spike=40,simThresh=0.6,relFactor=2.5,charEmaA=0.15,actionRate=0.5,cooldownFrames=20}={}){
    if(!WALK.length)return{};
    const vec=dofVec(hands.left||{}).concat(dofVec(hands.right||{}));
    let speed=0,speedM=0,charSpeed=0;   // speed=전체(walk 커서용), speedM/charSpeed=다리 구동 DOF 공간(트리거용)
    if(seqPrev&&seqPrev.length===vec.length){
      let s=0,sm=0,proj=0;
      for(let i=0;i<vec.length;i++){const d=vec[i]-seqPrev[i];s+=d*d;}
      for(const i of MAPPED_POS){const d=vec[i]-seqPrev[i];sm+=d*d;if(ACTION_SIG)proj+=d*ACTION_SIG[i];}
      speed=Math.sqrt(s);speedM=Math.sqrt(sm);charSpeed=Math.abs(proj);
    }
    seqPrev=vec;seqEma=speedEma*speed+(1-speedEma)*seqEma;
    const cos=speedM>1e-6?charSpeed/speedM:0;   // 움직임이 특징 방향과 얼마나 정렬됐나(0~1)
    const prevCharEma=charEma;charEma=charEmaA*charSpeed+(1-charEmaA)*charEma;  // 평소 특징속도(걷기 기준선)
    if(cooldown>0)cooldown--;
    // 특징 DOF 트리거(3조건 모두):
    //  ① charSpeed>spike (절대 하한)  ② cos>simThresh (그 동작 방향에 집중)
    //  ③ charSpeed>relFactor×평소기준선 (걷던 것보다 '갑자기 훨씬 큰' 급변) → 걷기 중 오발동 억제
    // Walk도 검지를 쓰므로 방향만으론 못 가림 → '평소 대비 급상승'이 동작/보행을 가르는 핵심.
    if(actionPhase<0 && ACTION_SIG && ACTION.length>1 && cooldown===0
       && charSpeed>spike && cos>simThresh && charSpeed>relFactor*prevCharEma){actionPhase=0;}
    let res;
    if(actionPhase>=0){
      res=interpFrames(ACTION,actionPhase);
      blendStateObj={anim:ACTION_NAME,frac:Math.min(1,actionPhase/(ACTION.length-1))};
      actionPhase+=actionRate;
      if(actionPhase>=ACTION.length-1){actionPhase=-1;cooldown=cooldownFrames;}  // 동작 끝 → Walk 복귀
    }else{
      seqCursor=(seqCursor+gain*seqEma)%WALK.length;
      res=interpFrames(WALK,seqCursor);
      blendStateObj={anim:WALK_NAME,frac:seqCursor/WALK.length};
    }
    return res;
  }

  // blend 현재 재생 애니메이션·위상 — FBX 클립을 같은 애니/위상으로 재생시키기 위해 노출
  function blendState(){return blendStateObj;}
  function blendFrac(){return blendStateObj.frac;}   // 하위호환
  return {ROM,MAPPED,LEGS,POSES,WALK,refH,refA0,refA,BILATERAL,ACTION_SIG,MAPPED_POS,ACTION_NAME,
          recenter,transformDirect,transformKeyframe,keyframeState,transformBlend,resetBlend,blendFrac,blendState};
}
