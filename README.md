# 웹 동물 아바타 제어 실험 (web study)

RGB 웹캠 손 제어로 비인간형 동물 아바타(거미)를 조종하는 세 가지 매핑 방식
(**Direct / Keyframe / Blend**)을 브라우저에서 비교하는 피험자 내(within-subject) 실험 앱.
설치·로그인 없이 링크만으로 참가 가능.

## 구성
```
web/
├── study.html          실험 앱 (환영 → 방식별 과제 → 설문 → 결과 CSV)
├── check.html          참가 전 사전 점검 (카메라·양손 인식 10초 확인) — 원격 세션 실패 방지
├── engine.js           매핑 엔진 JS 포팅 (Direct/Keyframe/Blend + recenter) — 단일 진실 원천
├── study_logic.js      앱의 순수 로직(목표선정·오차·설문채점·경로효율) — DOM 비의존, 테스트 공유
├── spike.html          초기 손추적 스파이크 (DOF 추출 확인용)
├── data/               실제 매핑·스켈레톤·포즈 데이터 (파이썬 파이프라인에서 복사)
│   ├── spider_mapping.json  spider.json  spider_poses.json  bone_map_spider.json
│   └── horse_* (예비)
├── results_server.py   (선택) 정적 서빙 + 결과 수집 서버 (표준 라이브러리)
└── tests/
    ├── gen_reference.py       파이썬 원본 엔진 출력 생성 (py_out.json)
    ├── parity_test.mjs        engine.js vs 파이썬 동일성 (Direct/Keyframe/Blend/recenter)
    ├── study_logic_test.mjs   study_logic.js 단위 테스트 (카메라 불필요)
    └── run_all.mjs            위 3개를 한 번에 실행하는 진입점
```

## 검증 (중요)
`engine.js`(브라우저용 JS 포팅)가 파이썬 원본 엔진(`mapping_engine.py`/`keyframe_engine.py`)과
**동일한 관절 출력**을 내는지 parity 테스트로 보장한다. Unity 파이프라인과 매핑 수식이 같으므로
웹 실험 결과의 내적 타당성이 확보된다.
```bash
cd 졸업논문/web/tests
node run_all.mjs     # 기준 생성 → parity → study_logic 일괄 (python + node 필요)
```
- **parity**: **computeDOF**(랜드마크→20DOF) / Direct / Keyframe / **Blend** / recenter — 전부 `maxDiff=0.000`.
  - `computeDOF`: 손 랜드마크→각도 추출(palm-local 3D/2D·굴신·손가락 커플링)이 `hand_tracker.compute_dof_angles` 와 일치.
    → 입력 레이어부터 매핑까지 **웹앱 전체 수치 경로**가 Python/Unity 파이프라인과 동일함을 보장.
  - Blend 는 Python `get_sequential_pose` 의 Euler 최단경로 보간까지 동일하게 맞춰 bit-exact.
- **study_logic**: 목표선정·오차(대칭·단조성)·설문채점(SUS/TLX/임베디먼트 경계값)·경로효율 21개 단위 테스트.
- 개별 실행도 가능: `python gen_reference.py` → `node parity_test.mjs` / `node study_logic_test.mjs`.

## 로컬 실행
카메라는 **localhost 또는 https** 에서만 작동한다.
```bash
cd 졸업논문/web
python results_server.py 8000      # 또는 python -m http.server 8000 (전송 버튼 비활성)
# 브라우저:  http://localhost:8000/study.html
```
- `study.html?sim=1` : 카메라 없이 가짜 손 입력으로 UI·렌더·흐름 점검(개발용).

## 친구들에게 링크로 (원격)
정적 파일이므로 아무 정적 호스트에 올리면 된다. **https가 자동 제공**되어 카메라가 작동한다.
- **GitHub Pages**: `web/` 내용을 레포에 푸시 → Settings→Pages→브랜치 지정 → `.../study.html` 공유.
- **Netlify drop**: https://app.netlify.com/drop 에 `web/` 폴더를 끌어다 놓기 → 즉시 URL.
- 결과 수집: 원격에서는 참가자가 **"결과 CSV 내려받기"** 로 저장 후 전달하는 방식이 가장 단순.
  (서버 수집을 원하면 `results_server.py` 를 공개 호스트에 올리고 study.html 의 POST 경로를 그 주소로.)

## 실험 흐름
1. 참가자 ID 입력(예: `P01`) → Latin-square 로 방식 순서 자동 배정(P1~P6).
2. 방식마다: 안내 → 과제 → 설문.
   - **Direct / Keyframe**: 회색 목표 자세에 현재(초록) 거미를 맞추는 목표포즈 과제 3개(일치 유지 시 자동 완료, 완료시간 기록).
   - **Blend**: 20초 자유 보행(목표 없음, 동적 제어 체험).
   - 설문: **SUS 10 · NASA-TLX 6 · 임베디먼트 4**(Gonzalez-Franco & Peck 2018 축약).
3. 종료 → 결과 CSV. 헤더:
   `participant,method,sus,tlx,embodiment,target,time_s,matched,reached,min_err,path_ratio`
   - `min_err`(ROM 정규화 최소 오차), `path_ratio`(경로 효율 ∈[0,1], 높을수록 곧장 접근 — task_logger/analyze_study 와 동일 방향), `reached`(목표 달성) 를 trial마다 기록.

### 견고성
- **진행 자동저장/복구**: 방식 완료마다 `localStorage` 에 저장 → 새로고침·크래시 후 '이어서 진행' 제공(완료분 보존).
- **친절한 에러**: 카메라 권한 거부/장치 없음/사용 중, 모델·데이터 로딩 실패, 비보안 출처를 각각 한국어로 안내.
- **양손 안내**: bilateral 과제 중 양손이 안 보이면 실시간 경고.

## 분석 (수집 → 통계·그림)
웹 결과 CSV(또는 `results_server` 의 `results/` JSON·`all_results.csv`)를 분석 포맷으로 변환 후 집계한다.
```bash
cd python
python evaluation/ingest_web_results.py  졸업논문/web/results   # 또는 내려받은 result_*.csv 들
#   → 졸업논문/study/{participant}__{method}.csv  +  questionnaire.csv 생성
python evaluation/analyze_study.py                              # 평균±SD + Friedman + figs/study_results.png
```
- `ingest_web_results.py` 가 trial 행을 `analyze_study.py` 가 읽는 두 포맷(과제 CSV·설문 CSV)으로 분리한다.
  blend 는 목표 과제가 없으므로 설문만 기록(과제 지표는 Direct/Keyframe).
- 전체 체인은 합성 데이터로 E2E 검증됨(요약표·Friedman·그림 생성 확인).

## 한계 (논문에 명시)
- 아바타는 실제 FBX 메시가 아니라 **절차적 리그(8다리×3마디)** — 스켈레톤 JSON에 3D 위치가 없기 때문.
  매핑 수식은 Unity와 동일(parity 검증)하나 **렌더 외형은 다르다** → 외적 타당성(실제 아바타로의 일반화)은 제한.
  세 방식이 동일 렌더를 공유하므로 **방식 간 비교(내적 타당성)**는 유효.
- Blend(재생형)는 정적 목표포즈 과제와 성격이 다름 → 자유 보행으로 분리 측정(직접 제어↔재생 스펙트럼 반영).
- **엔진 적용 범위**: `engine.js` 의 Keyframe/Blend 는 관절값을 스칼라로 블렌딩한다. spider 포즈는 관절당 float 1개라
  파이썬 원본과 bit-exact(검증 완료). 반면 **horse 포즈는 xyz 3축 dict** 이라, 파이썬은 축별로 블렌딩 후
  대표축을 뽑고 engine.js 는 포즈별 대표축을 뽑아 블렌딩해 **다축 포즈에서 결과가 달라질 수 있다**.
  따라서 현재 웹 실험은 **spider 전용**이며, horse 웹 지원은 (a) xyz-aware 블렌딩 (b) horse 절차적 렌더러가
  추가로 필요한 향후 과제다. Direct·recenter 는 포즈를 쓰지 않으므로 horse 에서도 동일하다.
