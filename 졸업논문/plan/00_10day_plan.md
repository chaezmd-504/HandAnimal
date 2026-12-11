# 졸업논문 10-Day 완성 플랜 (2026-12-09 ~ 12-18, 제출 ~12-19)

> 과제명: RGB 웹캠 기반 비인간형 동물 아바타의 실시간 손 제어 시스템
> 신청자: 강채원 (2022103383) · 지도교수: 오승재
> 원칙: **사람·Unity 손 = 나 / 코드·분석·문서 = Claude Code.** 하루 12h+.

## 남은 본체 (중간보고서가 "11월에 할 것"이라 한 것)
1. 매핑 재설계(포화 제거) — ✅ Day1 완료
2. 사용자 평가 harness(과제 로깅) — ✅ Day1 완료
3. 사용자 평가 5~6명 실제 수행 — Day5~6
4. 최종 분석 + 최종 논문 — Day7~10

## 날짜별 개요
| Day | 날짜 | 핵심 | 주체 |
|:--:|:--:|---|:--:|
| 1 | 12/09 | P1 매핑 재설계 + P2 평가 harness 구현·검증 | Claude ✅ |
| 2 | 12/10 | Unity 파일럿(P0)·버그수정 / **평가 설계 보강(임베디먼트 문항)** / 논문 골격 | 나+Claude |
| 3 | 12/11 | 파일럿 리허설·타겟 확정 / 관련연구·방법 초안 / (선택)비균일 scale 비교 | 나+Claude |
| 4 | 12/12 | 실험 준비 완료(설문·동의·일정), 사전 1명 | 나 |
| 5 | 12/13 | 실험 참가자 1~3 | 나 |
| 6 | 12/14 | 실험 참가자 4~6 | 나 |
| 7 | 12/15 | 데이터 분석·그림 (analyze_study) | Claude |
| 8 | 12/16 | 최종논문 결과·논의 작성 | Claude |
| 9 | 12/17 | 논문 전체 통합 + docx 생성 | Claude |
| 10 | 12/18 | 교정·그림 다듬기·여유 | 나+Claude |
| — | 12/19 | **제출** / 12/20 버퍼 | 나 |

## 논문 검색 — 기반 워크스트림 (끼워맞추기 ✗ / 인사이트 주도 ✓)
논문 검색은 하루 작업이 아니라 **전 기간 기반 활동**이다. 문헌에서 **인사이트**를 얻어
그것으로 설계·평가·논의를 **결정**한다(사후 정당화가 아니라). 상세: `plan/lit_review.md`.
- 산출물: `졸업논문/related_work.md`(25편 대응표), `plan/lit_review.md`(인사이트→결정).
- **인사이트가 바꾼 것**:
  1. 평가에 **임베디먼트/주체감 문항 추가**(제목이 임베디먼트인데 안 쟀음) → Day2~3, P3 전 확정 필수.
  2. 과제 오차 **기능가중 민감도 점검** → Day7.
  3. **Q의 부드러움 항 부재**를 한계로 명시 → Day8.
  4. (선택) **비균일 scale** 2차 오프라인 비교 → Day2 여유 시.
  5. 개인화·별도 피로문항은 **안 함**(문헌상 이득 적음) → 시간 절약.

## 산출물 위치 (where things are)
- **코드(신규)**: `python/mapping/mapping_engine.py`(recenter_references), `python/evaluation/task_logger.py`, `python/evaluation/analyze_study.py`, `python/scripts/eval_recenter.py`
- **런타임 플래그**: `python/main.py` — `--recenter`, `--study <P>`, `--study-targets N`
- **실험 데이터**: `졸업논문/study/{P}__{method}.csv` (자동), `졸업논문/study/questionnaire.csv` (수기), `졸업논문/study/raw/`
- **그림**: `졸업논문/figs/` (recenter_before_after.png, study_results.png, method_comparison_*.png 등)
- **문서**: `졸업논문/study/실험_프로토콜.md`, `졸업논문/related_work.md`, `졸업논문/중간보고서.md`
- **플랜/로그**: `졸업논문/plan/` (이 폴더 — day01~day10.md)

## 위험 요소
- 미검증: Unity에서 `--study` 미리보기·`--recenter` 체감 (Day2 파일럿에서 확인).
- 실험 참가자 일정(5~6명) — Day4까지 섭외·예약 확정 필요.
- 소표본(n=5~6) → 통계는 기술통계+Friedman 보조, "경향" 서술 중심.
