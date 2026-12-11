# 관련 연구 및 "읽고 적용한 것" 정리 (확장판)

졸업논문 근거 자료. 각 논문에서 **무엇을 보았고**, 그것을 **내 프로젝트에 어떻게 적용/대응했는지**를
한 줄로 대응시킨다. (★ = 졸업논문 단계에서 새로 도입·적용. ◆ = Day1 매핑 재설계 근거)

> 서지 정확도: HandAvatar·Hand2Any·MediaPipe·RULA·LDLJ/SPARC는 저자/연도/DOI 확인 완료.
> arXiv 항목은 식별번호 확인. 최종 제출 전 각 항목 1회 재확인 권장(특히 저자 표기).

---

## A. 매핑의 토대 — 손→비인간형 아바타

| # | 논문 | 무엇을 보았나 | 내 프로젝트에 어떻게 |
|---|---|---|---|
| 1 | **HandAvatar: Embodying Non-Humanoid Virtual Avatars through Hands** — Jiang, Li, He, Lindlbauer, Yan, *CHI 2023* (doi:10.1145/3544548.3581027) | 손 DOF↔비인간형 관절 매핑을 **정수계획법**으로 정형화, 목적함수 **Q = 제어정밀도·구조유사성·편안함** 3항. 8종 선호 관찰연구 후 자동 매핑 생성, body-to-avatar 대비 정밀·저피로. | 전체 매핑 파이프라인(Q·ILP·기준포즈)을 **소스 없이 수식만으로 RGB 재구현**. Depth 제거, MediaPipe 20-DOF. 거미·말 적용. |
| 2 | **Hand2Any: Hand-to-Any Motion Mapping with Few-Shot User Adaptation** — Shinohara et al., *ECCVW 2024* (doi:10.1007/978-3-031-92387-6_28, pp.407–423) | user-agnostic + user-specific(소수 예시 적응) 두 매핑, 가변 관절 구조 아바타 구동. **소수 사용자만 개인화 선호** 보고. | "자동 최적 매핑이 실제로 잘 조작되는가"는 별도 검증 필요 → 졸업논문 **사용자 평가** 당위. 개인화 대신 **캘리브레이션 기준포즈 정렬**로 접근. |
| 3 | **Semantics2Hands: Transferring Hand Motion Semantics between Avatars** — Ye, Jia, Xing, *ACM Multimedia 2023* (arXiv:2308.05920) | 서로 다른 손 아바타 간 동작 **의미 보존 리타게팅**(반지도 학습). | 손↔아바타가 형태가 달라도 "의미 있는 대응"을 찾는 문제의식 공유. 본 연구는 학습 대신 **ROM·편안함 기반 해석적 매핑**을 택한 차별점으로 배치. |

## B. 서로 다른 형태(morphology) 간 모션 리타게팅

| # | 논문 | 무엇을 보았나 | 내 프로젝트에 어떻게 |
|---|---|---|---|
| 4 | **Retargetting Motion to New Characters** — Gleicher, *SIGGRAPH 1998* | 같은 위상·다른 비율 스켈레톤으로 모션 이식(공간 제약 최적화). 리타게팅의 출발점. | "모션을 다른 몸으로 옮긴다"는 문제의 고전. 본 연구는 위상이 **근본적으로 다른**(손↔8다리) 비동형 매핑으로 확장됨을 대비. |
| 5 | **Real-time Motion Retargeting to Highly Varied User-Created Morphologies** — Hecker et al., *ACM TOG 2008 (Spore)* | 제작 시점에 없던 **임의 사용자 생성 스켈레톤**에 실시간 이식. | 임의 동물 스켈레톤에 매핑을 **런타임 확장**하는 목표와 직결(신규 동물 추가 당위). |
| 6 | **Motion Retargeting between body parts / GBP** — Abdul-Massih, Yoo, Benes, *CGF 2016* | 몸을 부위 그룹(몸통·다리·꼬리)으로 나눠 서로 다른 형태 간 매핑 정의. | 거미 다리·말 척추를 **부위별로 손가락에 배정**하는 매핑 설계와 같은 결. |
| 7 | **ReConForM (2025) / PALUM (2026, arXiv:2601.07272)** | 접촉 보존·비동형 스켈레톤 리타게팅의 최신 학습·최적화 기법. | 최신 동향으로 포지셔닝. 본 연구는 **실시간 사용자 제어**가 목적이라 오프라인 리타게팅과 구분됨을 명시. |

## C. 손→로봇손 리타게팅·텔레오퍼레이션 ◆(재설계 근거 집중)

| # | 논문 | 무엇을 보았나 | 내 프로젝트에 어떻게 |
|---|---|---|---|
| 8 | **RAPID Hand: ... Dexterous Manipulation Platform** — Wan et al., *NeurIPS 2025* (arXiv:2506.07490) | 저가·20-DoF 손 하드웨어 + 지각·텔레오퍼레이션 통합 플랫폼. | 비전 기반 손 teleoperation의 하드웨어 선례(맥락). ⚠️ **이전에 '균일 스케일 왜곡' 주장의 출처로 잘못 인용 → 수정**: 그 주장은 이 논문에 없음. |
| 9◆ | **Analyzing Key Objectives in Human-to-Robot Retargeting for Dexterous Manipulation** — Xin, Yu, Jiang, Zhang, Li (arXiv:2506.09384) | 리타게팅에서 **정렬 기준 선택이 손끝 정확도를 좌우**하며, 전역 손목 위치 정렬이 항상 최선은 아님(엄지 끝 기준이 더 나을 수 있음). | 본 시스템의 **손목 제어 배정 0%** 관찰과 맥을 같이함. 재설계 1차 근거는 **자체 진단+오프라인 측정**, 본 문헌은 '정렬 기준의 중요성' 일반 맥락으로 인용. |
| 10 | **DexPilot** (arXiv:1910.03135) | 저가 비전 기반 손→Allegro 손 텔레오퍼레이션, **기능 유사성 비용함수 최소화**로 리타게팅. | HandAvatar의 Q(유사성 항)와 같은 계열의 "유사성 최소화" 사고 확인. 본 연구는 사람손→동물로 확장. |
| 11 | **Robotic Telekinesis** (arXiv:2202.10448) | 단일 RGB로 16-DOF 손 구동, 인터넷 손 영상 학습. | **RGB 단독·마커리스 제어** 가능성의 선례 → 본 연구의 웹캠 전용 접근 뒷받침. |
| 12 | **Smooth Operator: real-time sampling-based kinematic hand retargeting** (arXiv:2607.07491) | 그래디언트 리타게팅의 **지터(jitter)** 문제를 샘플링으로 완화. | 중간보고서가 진단한 Keyframe **끊김(jerk)** 문제와 동형 → Sequential(궤적 재생)로 대응한 서사의 외부 근거. |
| 13 | **Global-Local Interface, selective direct/singularity-avoiding mapping** (arXiv:2502.09960) + **clutching**(Da Vinci 등) | 대범위 위치지정 ↔ 미세 조작을 분리, **clutching으로 기준 자세 재설정**. | Direct(직결)와 Sequential/로코모션(궤적)의 **분리 제어**, 캘리브로 **기준점 재설정**하는 설계와 대응. |

## D. 제어 방식 — 예시 기반 블렌딩 vs 연속 매핑

| # | 논문 | 무엇을 보았나 | 내 프로젝트에 어떻게 |
|---|---|---|---|
| 14 | **Verbs and Adverbs: Multidimensional Motion Interpolation** — Rose, Cohen, Bodenheimer, *IEEE CG&A 1998* | 예시 모션을 **RBF+다항식으로 보간**해 파라미터로 제어. | **Keyframe(소프트맥스 가중 블렌딩)** 모드의 직접적 계보 — 저장 포즈를 가중 혼합하는 발상. |
| 15 | **Animation Overdubbing: Mixing Multiple Pose Remappings** — *ACM 2024* (doi:10.1145/3681755.3688944) | 비인간형 캐릭터를 **여러 포즈 리매핑의 혼합**으로 애니메이트. | Keyframe·Blend 모드(여러 키프레임 혼합)와 같은 계열의 관련 연구. |
| 16 | **An Analysis of Motion Blending Techniques** — USC ICT (SmartBody) | Barycentric/RBF/KNN/Inverse-blend 비교. | 블렌딩 기법 선택의 비교 근거 — 본 연구 softmax 블렌딩의 위치 설정. |

## E. 손 추적 입력

| # | 논문 | 무엇을 보았나 | 내 프로젝트에 어떻게 |
|---|---|---|---|
| 17 | **MediaPipe Hands: On-device Real-time Hand Tracking** — Zhang et al., 2020 (arXiv:2006.10214) | 단일 프레임에서 **21개 3D 랜드마크**, 팜검출→랜드마크 2단계, 모바일 실시간. | 입력단 그대로 채택 — 21 랜드마크 → 인접 3점 각도 → **20-DOF** 산출. 깊이 불안정한 벌림 대신 손목 DOF 포함. |

## F. 비인간형 아바타 임베디먼트 (동기·의의)

| # | 논문 | 무엇을 보았나 | 내 프로젝트에 어떻게 |
|---|---|---|---|
| 18 | **Beyond Human: Animals as an Escape from Stereotype Avatars in VR Games** — 2019 (arXiv:1907.07466) | 비인간형 아바타의 **신체 소유감 잠재력**이 과소평가됨, 동물 아바타 VR은 드묾. | 연구 **동기**: 왜 동물 아바타를 손으로 제어하는가 — 비인간형 임베디먼트의 가치. |
| 19 | **Human Tails: Ownership and Control of Extended Humanoid Avatars** — Steptoe et al., *JCMC 2013* | 엉덩이 움직임으로 제어한 **꼬리**가 소유감·회피반응 유발, **동기(synchronous) 제어가 소유감·행위주체감↑**. | 신체에 없는 부위(여분 다리·꼬리)도 제어 가능·소유 가능 → 동물 다리를 손가락으로 제어하는 접근 정당화. **실시간 동기 제어**의 중요성 근거. |

## G. 평가 지표 ★

| # | 논문 | 무엇을 보았나 | 내 프로젝트에 어떻게 |
|---|---|---|---|
| 20★ | **On the Analysis of Movement Smoothness** — Balasubramanian et al., *JNER 2015*; **SPARC** (Balasubramanian, Melendez-Calderon, Burdet, 2012) | **LDLJ·SPARC** = 모션 부드러움 무차원 표준 지표(속도 기반). | **제어 방식 부드러움을 오프라인 정량 비교**(`eval_control_methods.py`)에 jerk RMS·LDLJ 채택. |
| 21★ | **SUS** — Brooke, 1996 | 표준 사용성 10문항 척도(0~100). | 3방식 **사용성** 설문. |
| 22★ | **NASA-TLX** — Hart & Staveland, 1988 | 6항목 작업부하 척도. | 3방식 **인지·신체 부하** 설문. |
| 22b★◆ | **Avatar Embodiment Questionnaire** — Gonzalez-Franco & Peck, *Frontiers in Robotics and AI 2018* (doi:10.3389/frobt.2018.00074); 개정 Peck & Gonzalez-Franco 2021; **VEQ** — Roth & Latoschik | 임베디먼트를 **소유감·행위주체감(agency)·신체도식**으로 표준 측정. | **인사이트1 적용**: Agency/Ownership 문항 각색 4개 추가(`embodiment` 1~7↑) — 이 연구의 핵심 주장(손으로 비인간형 아바타 체화)을 직접 측정. |
| 23 | **RULA** — McAtamney & Corlett, *Applied Ergonomics 24(2):91–99, 1993* | 상지 자세 부하 점수화(그룹 A: 팔·손목). | 매핑 목적함수 **편안함 F**의 기반. |
| 24★ | **Consumed Endurance** — Hincapié-Ramos et al., *CHI 2014*; **Cumulative arm fatigue** — Jang et al., *CHI 2017* | 미드에어 **"gorilla arm" 피로**의 정량 지표·완화(팔 지지·굽힌 팔꿈치). | 착석·손바닥 카메라 지향 자세의 **전완 피로 완화** 분석(손목 부하 0% 발견)과 연결. |

## H. 손 생체역학 (DOF 정의)

| # | 논문 | 무엇을 보았나 | 내 프로젝트에 어떻게 |
|---|---|---|---|
| 25 | **Hume et al., 1990** (손가락 관절 ROM·자연 굴신 비율) | 손가락 관절 가동범위·IFA 자연 굴신 비율. | 20-DOF 손 모델 min/max/rest 및 F의 IFA 비율(`constants.py`)에 사용. |

---

## 핵심 포지셔닝 (한 문단, 재설계 포함)

본 연구는 HandAvatar[1]의 ILP 기반 목적함수 Q를 토대로 Depth 의존·코드 미공개·수동 로코모션을
RGB 재구현으로 메운 캡스톤 위에서, Hand2Any[2]가 제기한 **"자동 최적 매핑의 실제 조작성"** 문제를
사용자 평가로 검증한다. 또한 본 시스템에서 관찰된 **포화**(기준점이 관절 ROM 한쪽에 치우침)와 **손목 제어 배정 0%**를,
리타게팅에서 **정렬 기준 선택이 결과를 좌우**한다는 분석[9]과 연결하고, **기준포즈 ROM 비례
재정렬**(재설계)로 포화를 해소하였다(1차 근거는 자체 오프라인 측정 §4.2). 제어 방식은 예시 기반 블렌딩[14,15]과 연속 매핑의 절충이며,
그 부드러움·응답성 trade-off를 모션 품질 지표[20]로 계측하고 SUS·NASA-TLX[21,22]로 사용자 평가한다.

## 참고문헌 (초안, 최종 번호는 논문 본문 순서로 재배열)

1. Y. Jiang, Z. Li, M. He, D. Lindlbauer, Y. Yan. *HandAvatar: Embodying Non-Humanoid Virtual Avatars through Hands.* CHI 2023. doi:10.1145/3544548.3581027
2. Shinohara et al. *Hand2Any: Hand-to-Any Motion Mapping with Few-Shot User Adaptation for Avatar Manipulation.* ECCV Workshops 2024. doi:10.1007/978-3-031-92387-6_28
3. Z. Ye, J. Jia, J. Xing. *Semantics2Hands: Transferring Hand Motion Semantics between Avatars.* ACM Multimedia 2023. arXiv:2308.05920
4. M. Gleicher. *Retargetting Motion to New Characters.* SIGGRAPH 1998.
5. C. Hecker et al. *Real-time Motion Retargeting to Highly Varied User-Created Morphologies.* ACM TOG (SIGGRAPH) 2008.
6. M. Abdul-Massih, I. Yoo, B. Beneš. *Motion Style Retargeting to Characters with Different Morphologies.* Computer Graphics Forum 2016.
7. *ReConForM: Real-time Contact-aware Motion Retargeting.* 2025. (비동형·접촉 보존 리타게팅 최신 동향) [서지 재확인]
8. Z. Wan et al. *RAPID Hand: A Robust, Affordable, Perception-Integrated, Dexterous Manipulation Platform for Generalist Robot Autonomy.* NeurIPS 2025. arXiv:2506.07490
9. C. Xin, M. Yu, Y. Jiang, Z. Zhang, X. Li. *Analyzing Key Objectives in Human-to-Robot Retargeting for Dexterous Manipulation.* 2025. arXiv:2506.09384
10. A. Handa et al. *DexPilot: Vision-Based Teleoperation of Dexterous Robotic Hand-Arm System.* ICRA 2020. arXiv:1910.03135
11. A. Sivakumar et al. *Robotic Telekinesis: Learning a Robotic Hand Imitator by Watching Humans on YouTube.* RSS 2022. arXiv:2202.10448
12. *Smooth Operator: A Real-Time Sampling-Based Algorithm for Kinematic Hand Retargeting.* arXiv:2607.07491
13. Zhou et al. *Global-Local Interface with Selective Direct and Singularity-Avoiding Motion Mapping for Intuitive Teleoperation.* arXiv:2502.09960
14. C. Rose, M. Cohen, B. Bodenheimer. *Verbs and Adverbs: Multidimensional Motion Interpolation.* IEEE Computer Graphics & Applications 1998.
15. T. Yamaguchi, Y. Hatada, T. Narumi. *Animation Overdubbing: Animating Non-humanoid Characters by Mixing Multiple Pose Remappings.* SIGGRAPH Asia 2024 Emerging Technologies. doi:10.1145/3681755.3688944
16. Y. Feng et al. *An Analysis of Motion Blending Techniques.* (SmartBody, USC ICT).
17. F. Zhang et al. *MediaPipe Hands: On-device Real-time Hand Tracking.* 2020. arXiv:2006.10214
18. A. Krekhov, S. Cmentowski, K. Emmerich, J. Krüger. *Beyond Human: Animals as an Escape from Stereotype Avatars in Virtual Reality Games.* CHI PLAY 2019. doi:10.1145/3311350.3347172
19. W. Steptoe, A. Steed, M. Slater. *Human Tails: Ownership and Control of Extended Humanoid Avatars.* J. Computer-Mediated Communication, 2013.
20. S. Balasubramanian et al. *On the Analysis of Movement Smoothness.* JNER 2015; *(SPARC)* 2012.
21. J. Brooke. *SUS: A Quick and Dirty Usability Scale.* 1996.
22. S. Hart, L. Staveland. *Development of NASA-TLX.* 1988.
23. L. McAtamney, E. N. Corlett. *RULA: a survey method for the investigation of work-related upper limb disorders.* Applied Ergonomics 24(2):91–99, 1993.
24. J. D. Hincapié-Ramos et al. *Consumed Endurance: a metric to quantify arm fatigue of mid-air interactions.* CHI 2014; S. Jang et al. *Modeling Cumulative Arm Fatigue in Mid-Air Interaction.* CHI 2017.
25. Hume et al. *(Finger joint ROM / natural flexion ratios.)* 1990.
