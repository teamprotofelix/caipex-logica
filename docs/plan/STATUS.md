# LOGICA v0.2 개발 기록

[개발계획서](CODEX_RUNBOOK.md) · [후속 개발 계획](ROADMAP.md) · [산출물 계약](../OUTPUT_CONTRACT.md)

재개 시 원격 main, 아래 브랜치의 PR 상태와 최신 커밋, Actions 결과를 대조한다.
병합 전에는 해당 PR에서 수정하고 명시적 승인을 기다린다. 병합 후 main의 검증과
Pages 배포, https://logica.moip.ai.kr/ 및 LOGICA.txt 본문을 확인하고 다음 PR에 이력을 남긴다.

| 단계 | 브랜치 | 상태 및 PR | 검증과 남은 작업 |
|---|---|---|---|
| P01 산출물 계약 | feat/analysis-contract | [PR #1](https://github.com/teamprotofelix/caipex-logica/pull/1) 병합 완료 | main 검증·Pages·공개 파일 일치 |
| P02 한국어 변환 | feat/chatgpt-translation | [PR #2](https://github.com/teamprotofelix/caipex-logica/pull/2) 병합 완료 | main 검증·Pages·공개 파일 일치 |
| P03 검사 영역 | fix/verification-domain | [PR #3](https://github.com/teamprotofelix/caipex-logica/pull/3) 병합 완료 | main 검증·Pages·공개 파일 일치 |
| P04 코드 비교 | feat/semantic-diff | [PR #4](https://github.com/teamprotofelix/caipex-logica/pull/4) 병합 완료 | main 검증·Pages·공개 파일 일치 |
| P05 통합 실행 | feat/review-bundle | [PR #5](https://github.com/teamprotofelix/caipex-logica/pull/5) 병합 완료 | main 검증·Pages·공개 파일 일치 |
| P06 이어하기 | feat/corpus-resume | [PR #6](https://github.com/teamprotofelix/caipex-logica/pull/6) 병합 완료 | main 검증·Pages·공개 파일 일치 |
| P07 배포 | feat/distribution | [PR #7](https://github.com/teamprotofelix/caipex-logica/pull/7) 병합 완료 | main 검증·Pages·공개 파일 및 키트 재생 확인 |
| P08 인수시험 | docs/post-p07-roadmap | [PR #8](https://github.com/teamprotofelix/caipex-logica/pull/8) 병합 완료 | 시험 도구 구현, 실사용 부분 확인·후보판 유지 |
| P09 원문 추적 | feat/source-audit | [PR #9](https://github.com/teamprotofelix/caipex-logica/pull/9) 병합 완료 | main 검증·배포·공개 키트 확인 |
| P10 번역 검토 | feat/translation-audit | [PR #10](https://github.com/teamprotofelix/caipex-logica/pull/10) 병합 완료 | main 검증·배포·공개 키트 확인 |
| P11 검증 범위 | feat/domain-scaling | [PR #11](https://github.com/teamprotofelix/caipex-logica/pull/11) 병합 완료 | main 검증·배포·공개 키트 확인 |
| P12 장문 통합 | feat/corpus-integration | [PR #12](https://github.com/teamprotofelix/caipex-logica/pull/12) 병합 완료 | main 검증·배포·공개 키트 확인 |
| P13 진단보고서 | feat/review-evidence | [PR #13](https://github.com/teamprotofelix/caipex-logica/pull/13) 병합 완료 | main 검증·배포·공개 키트 확인, 실사용 인수 보류 |
| P14 EGL 기준선 | feat/egl-baseline | [PR #14](https://github.com/teamprotofelix/caipex-logica/pull/14) 병합 완료 | main 검사·공개 키트 확인, 실제 4행 미실시 |
| P15 표현 한계 | feat/egl-gap-map | [PR #15](https://github.com/teamprotofelix/caipex-logica/pull/15) 병합 완료 | main 검사·배포 및 공개 키트 확인 |
| P16 컴파일러 | feat/egl-ir-contract | [PR #16](https://github.com/teamprotofelix/caipex-logica/pull/16) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P17 타입과 객체 | feat/egl-types | [PR #17](https://github.com/teamprotofelix/caipex-logica/pull/17) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P18 유한 집합 | feat/egl-sets | [PR #18](https://github.com/teamprotofelix/caipex-logica/pull/18) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P19 기한 | feat/egl-deadlines | [PR #19](https://github.com/teamprotofelix/caipex-logica/pull/19) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P20 도출 사실 | feat/egl-derived-facts | [PR #20](https://github.com/teamprotofelix/caipex-logica/pull/20) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P21 예외 | feat/egl-exceptions | [PR #21](https://github.com/teamprotofelix/caipex-logica/pull/21) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P22 양태 | feat/egl-modalities | [PR #22](https://github.com/teamprotofelix/caipex-logica/pull/22) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P23 이관 | feat/egl-migration | [PR #23](https://github.com/teamprotofelix/caipex-logica/pull/23) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P24 존재 검사 | feat/logic-backend | [PR #24](https://github.com/teamprotofelix/caipex-logica/pull/24) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P25 개정 영향 | feat/rule-impact | [PR #25](https://github.com/teamprotofelix/caipex-logica/pull/25) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P26 절차 | feat/egl-procedure | [PR #26](https://github.com/teamprotofelix/caipex-logica/pull/26) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P27 경로 탐색 | feat/temporal-checks | [PR #27](https://github.com/teamprotofelix/caipex-logica/pull/27) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P28 반례 근거 | feat/evidence-trace | [PR #28](https://github.com/teamprotofelix/caipex-logica/pull/28) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P29 개념 사전 | feat/legal-concepts | [PR #29](https://github.com/teamprotofelix/caipex-logica/pull/29) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P30 법적 근거 | feat/legal-authorities | [PR #30](https://github.com/teamprotofelix/caipex-logica/pull/30) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P31 개정 영향 | feat/revision-effects | [PR #31](https://github.com/teamprotofelix/caipex-logica/pull/31) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P32 전권 검사 범위 | feat/corpus-validation | [PR #32](https://github.com/teamprotofelix/caipex-logica/pull/32) | 병합 완료 · main 검증·Pages·공개 파일 일치 |
| P33 독립 인수 | test/independent-acceptance | [PR #33](https://github.com/teamprotofelix/caipex-logica/pull/33) | 도구 병합·배포 완료, 실제 대화 39행 미실시 |
| P34 후보판 통합 | release/egl-candidate | [PR #34](https://github.com/teamprotofelix/caipex-logica/pull/34) 병합 완료 | 0.2 후보판 유지 · 정식 공개 보류 |
| P35 발췌문 실행 | feat/pilot-review | [PR #35](https://github.com/teamprotofelix/caipex-logica/pull/35) 병합 완료 | [실행 절차](../PILOT.md) · 합성 입력 한정 |
| P36 원본 대장 | feat/source-intake | [PR #36](https://github.com/teamprotofelix/caipex-logica/pull/36) 병합 완료 | [실측 절차](../SOURCE.md) · 의미 검토 미실시 |
| P37 판독 구조 | feat/layout-evidence | [PR #37](https://github.com/teamprotofelix/caipex-logica/pull/37) 병합 완료 | [판독 작업표](../../templates/translation.md) · KR7 부분 표본 |
| P38 예상 판단표 | feat/translation-cases | [PR #38](https://github.com/teamprotofelix/caipex-logica/pull/38) 병합 완료 | [사건 대조](../../prompts/translation.md) · KR7 368쪽 미확정 1건 |
| P39 소규모 실측 | test/field-pilot | [PR #39](https://github.com/teamprotofelix/caipex-logica/pull/39) 병합 완료 | [개발 점검](../BENCHMARK.md) · 진단관 실측 NOT_RUN |
| P40 확장 번역 묶음 | feat/typed-translation | [PR #40](https://github.com/teamprotofelix/caipex-logica/pull/40) 병합 완료 | [묶음 0.4](../REVIEW.md) · IR 2.1~2.3 |
| P41 도출·예외·양태 | feat/rule-provenance | [PR #41](https://github.com/teamprotofelix/caipex-logica/pull/41) 병합 완료 | [지정 사건 원인 추적](../REVIEW.md) · IR 2.4~2.6 |
| P42 절차 검증 | feat/procedure-coverage | [PR #42](https://github.com/teamprotofelix/caipex-logica/pull/42) 병합 완료 | [절차 적용 범위](../DIAGNOSTICS.md) · IR 2.7 |
| P43 개념·인용·개정 | feat/review-context | [PR #43](https://github.com/teamprotofelix/caipex-logica/pull/43) 병합 완료 | [선택 입력과 재계산](../REVIEW.md) · 묶음 0.4 |
| P44 질문별 검증 범위 | feat/verification-scope | [PR #44](https://github.com/teamprotofelix/caipex-logica/pull/44) 병합 완료 | [동시 발동 검사](../SOLVER.md) · 논리·유한 정수 |
| P45 확장 구간 처리 | feat/typed-corpus | [PR #45](https://github.com/teamprotofelix/caipex-logica/pull/45) 병합 완료 | [구간별 중단·재개](../BATCHING.md) · 묶음 0.4 |
| P46 통합 진단보고서 | feat/diagnostic-delivery | [PR #46](https://github.com/teamprotofelix/caipex-logica/pull/46) 병합 완료 | [진단별 검토와 재검사](../OUTPUT_CONTRACT.md) |
| P47 KR7 비공개 실측 | test/kr7-corpus | [PR #47](https://github.com/teamprotofelix/caipex-logica/pull/47) 병합 완료 | [구간별 부분 실측](../BENCHMARK.md) |
| P48 독립 인수 증거 점검 | test/independent-trial | [PR #48](https://github.com/teamprotofelix/caipex-logica/pull/48) 병합 완료 | [39행 미실시 · A10 통과](P48/acceptance.json) |
| P49 실측 집계 회귀시험 | fix/field-regressions | [PR #49](https://github.com/teamprotofelix/caipex-logica/pull/49) 병합 완료 | [집계 수정 · 독립 재시험 미실시](../BENCHMARK.md) |
| P50 공개 가능성 재판정 | release/readiness-review | [PR #50](https://github.com/teamprotofelix/caipex-logica/pull/50) 병합 완료 | [0.2 후보판 유지](P50/main-readiness.json) |
| P51 번역 전 원문 목록 | feat/source-inventory | [PR #51](https://github.com/teamprotofelix/caipex-logica/pull/51) 병합 완료 | [목록 대조](../INVENTORY.md) · [EGL 실습](../EGL_GUIDE.md) |
| P52 표·도식·각주 | feat/layout-review | [PR #52](https://github.com/teamprotofelix/caipex-logica/pull/52) 검토 | [판독 절차](../../templates/translation.md) |

## P01

- 시작 시 원격 main은 계획서와 같은 ec7f2b4fe66ef6a79e8d6b2279a9fbcd4bf8ceb9f4edb249a9f0adb41d1cdaf6였다. 열린 PR과 로컬 변경은 없었다. 기존 시험 8개와 빌드가 통과했다.
- 계획서 §6의 공통 명령과 §2의 보정 명령을 실행했다. notice IR 구조가 일치하고 512개 사건에서 effect와 basisOnly가 재현됐다. 보정 32개 사건에서 보정검토=false가 공백 후보로 남는다. P03까지 실제 공백으로 단정하지 않는다.
- 가상 문장 2개에서 네 사건을 열거했다. 접수와 철회가 모두 참이면 충돌 1건, 수정 가설에서 0건이다. 실제 심사기준 변환이나 전문가 검토는 수행하지 않았다.
- 자체 리뷰에서 한글 조사가 붙은 반례 ID 검사를 수정하고 거부 입력별 기대 오류를 확인했다. 도구와 배포물은 변경하지 않았다.

- 3352ae1에서 [첫 Actions 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52546021964)이 통과했다. PR에서 배포는 생략됐다.
- 후속 리뷰에서 진단이 발동 규칙이나 원문 한쪽을 누락해도 통과하는 두 사례를 재현했다. 발동 집합과 진단의 규칙, 대응표와 질문의 원문 집합을 대조하도록 수정했다. 로컬 14개 시험(거부 사례 13개 포함) 및 빌드 통과.
- [최종 PR 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52546162498)이 성공한 0b117d0을 사용자 승인 후 [46e4a2b](https://github.com/teamprotofelix/caipex-logica/commit/46e4a2b81439119e55d453ed7cefd881f9e05f5dc55b3237d83804b6024bcd79)로 병합했다.
- [main Actions](https://github.com/teamprotofelix/caipex-logica/actions/runs/52547399806)의 verify와 deploy가 성공했다. upload-artifact@v4의 Node 20 지원 종료 경고는 P07에서 점검한다.
- 배포 후 https://logica.moip.ai.kr/ (6,278바이트), CHATGPT.md (5,835바이트), LOGICA.txt (19,852바이트)를 HTTPS로 받아 모두 200과 로컬 빌드의 바이트 일치를 확인했다. P01은 공개 콘텐츠가 그대로여서 본문만으로 배포 커밋을 식별할 수 없다.

## P02

- 시작점은 P01 병합 커밋 46e4a2b다. 기존 14개 시험과 빌드가 통과했다. 이전에는 한국어 대응 파일만 독립적으로 검사하는 CLI가 없었다.
- CHATGPT.md와 [작성 절차](../TRANSLATION.md), 요청 예시·작성표, [가상 판단표](../../examples/translation/README.md), tools/source_map.py를 추가 또는 갱신했다. CI가 자동으로 실행하도록 tests/test_translation.py에 시험을 두었다.
- python3 -m tools.source_map examples/translation 결과는 14개 단위 중 9개 연결, 5개 제외, 사실 10개, A/B 각 8개 규칙이다. S14의 두 참조는 미확인이며 가상 원문은 부분 처리다. 접수 참, 서명 참, 철회 참, 무효 거짓, 본인확인 거짓이면 A8 참, B8 거짓이다.
- 자체 리뷰에서 진행표 외부의 999쪽이 허용되는 현상을 재현하고 범위 중간 누락까지 거부하도록 수정했다. 문서의 최소 예제를 그대로 추출해 검사하고 참·거짓·미상을 대조했다.
- 로컬 공통 시험 37개(기존 14, 대응 8, 의미 15), 정적 빌드, notice IR 구조 비교가 통과했다. 512개 사건에서 effect와 basisOnly가 재현됐다.
- CLI는 대응 관계만 검사한다. 의미 시험은 가상 사례 한정이다. 실제 PDF, 독립 작성자, 새 ChatGPT 대화, 전문가 확인은 미실시다. P03 시작 전 P02 병합 승인과 main 배포를 확인한다.
- [4c69928의 PR 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52548760074)이 성공했다. PR 배포는 생략됐다. [최신 검사](https://github.com/teamprotofelix/caipex-logica/pull/2/checks)를 병합 대상 커밋과 대조한다.
- 사용자 승인 후 [최종 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52548860353)이 통과한 a70ee95를 [de645a4](https://github.com/teamprotofelix/caipex-logica/commit/de645a423764ac8d65e9b640f14650c8e47a5f06f9a25bb8e7374c4c767e3198)로 병합했다.
- [main Actions](https://github.com/teamprotofelix/caipex-logica/actions/runs/52550105555)의 verify·deploy가 성공했다. 배포 후 https://logica.moip.ai.kr/ (6,278바이트), CHATGPT.md (9,039바이트), LOGICA.txt (23,056바이트) 모두 HTTPS 200이며 로컬 빌드와 바이트가 일치했다.

## P03

- de645a4에서 기존 시험 37개와 빌드가 통과했다. 보정 예제의 --target은 32개 중 보정검토=false를 COM-001 candidate로 출력했다.
- [검사기 사양](../EGL.md)과 [질문 예제](../../examples/amend.checks.json)를 갱신했다. --target의 출력 부재는 unobserved로 표시한다. --checks에서만 명시적 판단 의무와 양태에 따라 COM-001을 검사한다. IR 0.1을 유지한다.
- 보정 예제는 검증 가정에 따라 필수 8건, 적용 밖 24건, 공백 0건이다. 별도 가상 판단표에서 D=true, A=false 누락을 찾고 행 복원 후 공백 소멸을 확인했다. 이 결과는 실제 법적 판단의 완전성을 보증하지 않는다.
- 자체 리뷰에서 명시적 배타 쌍과 기본 충돌의 중복 보고를 재현해 수정했다. 부분 평가 함수 임포트 누락도 수정하고 CLI로 재검사했다. 다른 해석의 동명 모델을 혼용하지 않도록 폴더와 해석 ID를 대조한다.
- 로컬 57개 시험과 정적 빌드 통과. 두 스키마 확인, notice IR 구조 일치, 512개 사건의 effect·basisOnly, P02 연결 검사 통과. 새 --checks는 jsonschema가 필요하다. 15개 이상 사실의 전수 탐색은 UNKNOWN이다. 임의 논리 동치와 실제 PDF 해석은 검증하지 않았다.
- [90b0e10의 PR 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52550905651)이 성공했다. PR 배포는 생략됐다. [최신 검사](https://github.com/teamprotofelix/caipex-logica/pull/3/checks)를 승인 대상 커밋과 대조하고 병합 후 main 검증·배포·공개 파일을 확인한 뒤 P04를 시작한다.
- 사용자 승인 후 [최종 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52550989315)이 통과한 da7a9e9를 [5c201e0](https://github.com/teamprotofelix/caipex-logica/commit/5c201e01e18d73342678453e3ec2d52724fd683f94468d736262c8962298f84c)으로 병합했다.
- [main Actions](https://github.com/teamprotofelix/caipex-logica/actions/runs/52552237495)의 verify·deploy가 성공했다. 배포 후 https://logica.moip.ai.kr/ (6,278바이트), CHATGPT.md (9,039바이트), LOGICA.txt (26,943바이트) 모두 HTTPS 200이며 로컬 빌드와 바이트가 일치했다.

## P04

- 시작점은 P03 병합 커밋 5c201e0이다. 변경 전 로컬 57개 시험과 빌드가 통과했다. 기존 --compare의 재통지 결과를 저장해 변경 후 바이트 일치를 확인했다.
- [비교·재생 절차](../VERIFICATION.md)에 따라 tools/compare.py, tools/witness.py, 가상 변이 7개와 tests/test_compare.py를 추가했다. 원본은 보존하고 사본에서만 변경한다. 기준 시점과 근거 대응은 사용자가 확인해야 한다.
- 재통지 512건에서 effect 15건, basisOnly 1건을 관찰했다. 첫 effect의 축약 입력 6개를 고정한 8개 보완에서 같은 차이를 확인했다. 동일 모델의 차이는 0건이다. 독립 근거의 개별 삭제는 결론 유지, 동시 삭제는 결론 변경, 양태 변경은 O1 유지·O2 변화로 확인했다.
- 자체 리뷰에서 동일 행위의 두 주체 사이에 근거가 교환되는 경우를 놓치는 문제를 재현했다. 공통 출력별 근거 귀속을 비교하도록 수정하고 회귀시험을 추가했다.
- 로컬 시험 71개와 빌드, notice IR 구조 비교 통과. 재통지 및 가상 변이 7개 보고서를 CLI로 다시 실행해 일치를 확인했다. O3 절차·기한은 NOT_FORMALIZED다. 부분집합 최소만 검증하며 실제 법적 적절성과 최소 개수는 미확인이다.
- [be21e77의 PR 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52552901880)이 성공했다. PR 배포는 생략됐다. [최신 검사](https://github.com/teamprotofelix/caipex-logica/pull/4/checks)를 승인 대상 커밋과 대조하고 병합 후 main 검증·배포·공개 파일을 확인한 뒤 P05를 시작한다.
- [최종 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52553001908)이 통과한 b2baf2b를 사용자 승인 후 [81c41ae](https://github.com/teamprotofelix/caipex-logica/commit/81c41aef4827e79a486892d3e28c6eceae60e9a1dde0fc53847f5ea8fdcf0333)로 병합했다.
- [main Actions](https://github.com/teamprotofelix/caipex-logica/actions/runs/52553858249)의 verify·deploy가 성공했다. 배포 후 https://logica.moip.ai.kr/ (6,278바이트), CHATGPT.md (9,039바이트), LOGICA.txt (26,943바이트)는 모두 HTTPS 200이며 로컬 빌드와 바이트가 일치했다.

## P05

- P04 병합 커밋 81c41ae에서 기존 시험 71개와 빌드가 통과했다. 개별 검사 결과를 분석 묶음으로 생성·검증·재생·압축하는 CLI가 없었다.
- [통합 실행 안내](../REVIEW.md)의 review, validate, replay, pack을 5809224에서 순서대로 실행했다. 네 명령의 종료값은 0이며 unzip -t로 ZIP 무결성을 확인했다. 가상 원안과 수정안이 같은 사건 4개에서 각각 충돌 1건과 0건을 보였고 전후 출력 변화는 1건이다. 실행 산출물은 private에 두고 가상 입력만 커밋했다.
- 자체 리뷰에서 요청 범위의 일부가 진행표에서 누락돼도 완료로 표시되는 문제를 수정했다. 미완료 모델과 미상 질문을 구별하고, 발견이 없는 경우에도 허용 입력과 발동 출력의 해시를 재생 검증한다.
- 기존 71개와 신규 통합 20개, 총 91개 로컬 시험과 빌드 통과. notice IR 구조 일치와 512건의 effect·basisOnly도 재현했다. 입력 오류, 범위 초과, 예상표 불일치, 경로 이탈, 링크, 변조, 기존 파일 덮어쓰기 거부를 시험했다.
- 실행기는 사전 작성한 입력과 jsonschema가 필요하다. PDF 자동 해석과 원문 진위, 법적 타당성, 실제 새 ChatGPT 대화는 미검증이다. P06은 승인 후 main 배포 확인을 마치고 시작한다.
- [5fcc57b의 PR 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52554873861)이 성공했다. 배포는 생략됐다. [최신 검사](https://github.com/teamprotofelix/caipex-logica/pull/5/checks)에서 승인 대상 커밋을 대조한다.
- 사용자 승인 후 [최종 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52554976968)이 통과한 43fc04e를 [2399f6b](https://github.com/teamprotofelix/caipex-logica/commit/2399f6b50ef9f3680098dec80abf0f0ca7c10a161e834d61c40e7edb53e6adc8)로 병합했다.
- [main Actions](https://github.com/teamprotofelix/caipex-logica/actions/runs/52555236073)의 verify·deploy가 성공했다. 배포 후 https://logica.moip.ai.kr/ (6,278바이트), CHATGPT.md (9,039바이트), LOGICA.txt (26,943바이트)는 모두 HTTPS 200이며 로컬 빌드와 바이트가 일치했다.

## P06

- P05 병합 커밋 2399f6b에서 기존 시험 91개와 빌드가 통과했다. 기준 CSV는 작업별 재개 상태와 통합 검증을 저장하지 않았다.
- [이어하기 지침](../BATCHING.md), tools/batches.py, 진행표 스키마와 가상 발췌본을 추가했다. 원문·사전·도구 버전과 계획을 대조하고 구간 소유권과 문맥, 형식화와 열거 진행률을 나눴다.
- KR7의 854쪽이 112구간에 한 번씩 배정됨을 확인했다. docs/batches.csv는 원본 그대로다. 실제 KR7 PDF를 열거나 전권 변환하지 않았다.
- 가상 문서 4쪽 중 3쪽의 내용 검토가 끝났고 4개 단위 중 2개가 규칙에 연결됐다. CLI로 일괄 실행과 중단·재개를 각각 수행했다. 결과 파일은 바이트 단위로 일치했다. 표가 누락된 B002는 blocked이며 전권은 NOT_RUN, 종료값은 3이다. 현재 등록된 규칙의 구간 간 충돌 1개와 예시 불일치 1개를 재현했다.
- 자체 리뷰에서 최초 충돌이 같은 구간 안에서 발생하면 뒤의 장 간 충돌을 놓치는 문제와 메모리 내 입력 변경이 기존 진행표에 전파되는 문제를 수정했다.
- 기존 91개와 신규 17개, 총 108개 로컬 시험과 빌드가 통과했다. notice IR 구조 일치, 512개 사건의 effect·basisOnly를 확인했다. 의미상 동의어와 원본 쪽 대응의 정확성은 작성자 검토가 필요하다. P07은 승인 후 main 배포 확인을 마치고 시작한다.
- [19c4af7의 PR 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52556095120)이 성공했다. PR 배포는 생략됐다. [최신 검사](https://github.com/teamprotofelix/caipex-logica/pull/6/checks)에서 승인 대상 커밋을 대조한다.
- 사용자 승인 후 [최종 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52556192339)이 통과한 e1437fb를 [ea30bd1](https://github.com/teamprotofelix/caipex-logica/commit/ea30bd1cffbdbb8c4ada6985c85365f55f258c1f150956a5e258aab37b1b51bf)로 병합했다.
- [main Actions](https://github.com/teamprotofelix/caipex-logica/actions/runs/52558951505)의 verify·deploy가 성공했다. 배포 후 https://logica.moip.ai.kr/ (6,278바이트), CHATGPT.md (9,039바이트), LOGICA.txt (26,943바이트)는 모두 HTTPS 200이며 로컬 빌드와 바이트가 일치했다.

## P07

- P06 병합 커밋 ea30bd1에서 108개 시험과 빌드가 통과했다. 기존 공개 파일 세 개의 경로를 유지하며 release.json과 LOGICA-kit.zip을 추가했다. README, ChatGPT 지침과 네 가지 편집·복사 명령문을 맞췄다.
- [진단 카탈로그](../DIAGNOSTICS.md) 59개 중 자동 3개, 후보 4개, 수동 46개, 미지원 6개다. 자동·후보의 시험 메서드와 실행 수준을 확인한다. 수동과 미지원 ID는 실행 결과가 아니다.
- 로컬 Chromium에서 1366, 768, 390, 320px 너비로 한글 편집·복사·복원, 가로 넘침, TXT·ZIP 다운로드 바이트, CHATGPT.md·release.json 링크와 데모를 확인했다. 모바일은 에뮬레이션이다.
- 기존 108개와 신규 5개, 총 113개 시험 및 빌드 통과. notice IR 구조 일치와 512건의 effect·basisOnly를 확인했다. 새 폴더에서 ZIP을 풀고 python3 -S tests/offline.py로 파일 해시, 가상 입력의 IR과 LOG-001 후보 한 건, 보고서 검증·재생·압축을 확인했다. 표준 라이브러리 검사는 동봉 스키마 범위로 제한된다.
- 자체 리뷰에서 허용 목록에 보고서 경로가 잘못 추가될 위험을 줄이기 위해 경로 범위와 가상 예제 해시를 검사했다. 비공개 경로, 링크, PDF, 키 패턴, 변조와 추가 파일 거부를 시험했다. 본문에 포함된 민감정보는 수동 검토가 필요하다.
- [f02deac의 PR 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52560345810)에서 원본 추출, 시험, 빌드, 커밋 대조와 압축 해제 후 검사가 통과했다. [최신 검사](https://github.com/teamprotofelix/caipex-logica/pull/7/checks)에서 승인 대상 커밋을 대조한다.
- 사용자 승인 후 [최종 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52560478701)이 통과한 db37fd7을 [2b5eee2](https://github.com/teamprotofelix/caipex-logica/commit/2b5eee2e832935b28c8588931ce591dc142271a8650ac3568a38f195cdc5f160)로 병합했다. [main Actions](https://github.com/teamprotofelix/caipex-logica/actions/runs/52561563672)의 verify·deploy와 로컬 113개 시험 및 빌드가 성공했다.
- https://logica.moip.ai.kr/ (13,168바이트), CHATGPT.md (9,989), LOGICA.txt (49,780), release.json (886), LOGICA-kit.zip (160,866)은 모두 HTTPS 200이며 병합본의 로컬 빌드와 바이트가 일치했다. 버전 0.2와 전체 커밋 ID, 공개 파일·키트 내부 해시를 대조했다. ZIP SHA-256은 `468297490168d46d5ca45dc25933f8708bd1394316a4c0b5c9d410393e9f78d4`이다.
- 실제 다운로드한 ZIP을 새 폴더에서 풀어 python3 -S tests/offline.py로 가상 보고서를 재생했다. P07 당시 네트워크 차단 및 새 ChatGPT 대화는 미실시였다. 후속 구현은 [후속 개발 계획](ROADMAP.md)의 P08이며 P09 이후는 제안 단계다.

## P08

- 사용자 요청으로 기존 PR #8에 [인수시험](../ACCEPTANCE.md)과 [실측 기록](../BENCHMARK.md)을 통합했다. 113개 기존 시험과 CLI 5개·채점표 2개가 통과했다. 빌드와 새 디렉터리 A10의 소켓 차단 및 키트 실행을 확인했다.
- 자체 리뷰에서 경로별 실적 혼합과 공란 합격을 막도록 중복·누락·증거 검사를 추가했다. 네트워크 차단은 별도 프로세스에서 확인한다.
- URL 경로의 A12 첨부 누락만 실제 대화에서 관찰했다. 다음 세션은 시험용 PDF, 첨부 가능 환경, 진단관 독립 표본을 확보해 미실시 항목부터 검증한다. 후보판을 유지하며 정식 릴리스는 하지 않는다.
- [PR #8 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52563518180)이 성공한 0f519b1을 사용자 승인 후 48d8b1c로 병합했다. [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52695537255)와 로컬 시험 120개가 성공했다. HTTPS 200인 공개 파일 5개가 로컬과 일치했고 실제 ZIP에서 소켓 차단 후 재생에 성공했다. [해시와 상세 결과](https://github.com/teamprotofelix/caipex-logica/pull/8)를 참고한다.

## P09

- 기준판 48d8b1c에서 전체 120개 시험과 빌드 통과. 기존 파일 간 연결 검사만으로는 대응표와 진행표 양쪽에서 사라진 원문을 찾기 어려웠다.
- [원문 목록 대조](../TRANSLATION.md)와 [분석 묶음](../REVIEW.md)에 PDF 쪽·인쇄 쪽, 표 좌표, 각주·단서 귀속, 판독 보류 근거와 규칙별 역추적을 추가했다. 목록 없는 묶음은 기존 재생을 유지한다. 대조 결과는 NOT_RUN이다.
- 가상 예제 14개 단위에서 형식화 9개, 제외 4개, 보류 1개로 종료값 3을 확인했다. 완료 표본의 규칙 4개를 역추적했다. 표가 빠진 묶음은 partial이며 complete로 변조하면 검증에서 거부했다.
- 자체 검토에서 부모 위치 오류가 하위 단위의 형식화율을 부풀리지 않도록 수정했다. 배포 검사에서 실패한 문서 절 링크도 수정했다. 신규 15개를 포함한 135개 시험, 빌드, 네트워크 차단 키트, notice IR 구조 일치, 512건의 효과·근거 차이 검사를 통과했다.
- 원문 목록의 정확성, 실제 PDF와의 의미 일치, P08 실사용 잔여 항목은 미검증이다. [브랜치 PR](https://github.com/teamprotofelix/caipex-logica/pulls?q=is%3Apr+head%3Afeat%2Fsource-audit)과 [main 배포](https://github.com/teamprotofelix/caipex-logica/actions/workflows/pages.yml?query=branch%3Amain)를 대조한다.
- [3add834의 GitHub Actions](https://github.com/teamprotofelix/caipex-logica/actions/runs/52696353864)에서 시험·빌드·키트 검증이 통과했다. [PR #9](https://github.com/teamprotofelix/caipex-logica/pull/9)에 최종 커밋과 공개 주소의 검증 결과를 기록한다.

- 사용자 승인 후 [최종 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52696452492)을 통과한 e2e3c15를 ff28f1a로 병합했다. [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52696522217)와 로컬 135개 시험이 성공했다. 공개 파일 5개가 HTTPS 200이며 바이트가 일치했다. 실제 ZIP에서 소켓 차단 재생과 원문 대조 JSON 일치를 확인했다. 상세 해시는 [PR #9](https://github.com/teamprotofelix/caipex-logica/pull/9)에 기록했다.

## P10

- 기준판 ff28f1a에서 135개 시험과 빌드 통과. 기존에는 임의 사건표 검사는 있었지만 원문 해석 조건식과 실제 규칙의 허용 사건 전체를 대조하지 않았다.
- [독립 해석 입력](../TRANSLATION.md)과 [묶음 재생](../REVIEW.md)에 translationChecks를 연결했다. 가정이 있는 묶음은 translation-audit.json과 보고서를 생성한다. 대조하지 않은 규칙과 전문가 검토 여부를 분리한다.
- 가상 S13은 접수만으로 충분하다는 가정에 대해 A8이 1,024건 모두 일치했고 B8은 256건 달랐다. A1의 의무·허용 교체는 192건, 예외 삭제는 64건, 최상위 연산자 교체는 384건 달랐다. 가정 3개, 미지정 13개이며 S14는 보류여서 종료값 3이다.
- 자체 검토에서 근거 보류와 양쪽 미발동이 정상 일치로 처리되지 않도록 확인했다. 예상 규칙 누락 시 부분 처리와 재생을 시험했고 대조 결과를 변조해 해시를 다시 계산해도 검증에서 거부했다. 시점은 입력한 이진 조건으로만 비교한다.
- 신규 16개를 포함해 로컬 151개 시험, 빌드, 소켓 차단 키트, notice IR 구조 일치와 512개 사건 비교를 확인했다. TRN-001~004, COM-002, SEM-006은 후보로만 집계한다. 현재 자동 3, 후보 10, 수동 40, 미지원 6이다. 실제 PDF의 의미와 법적 타당성은 미검증이다.
- [0c78922의 PR 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52698103689)이 통과했다. [PR #10](https://github.com/teamprotofelix/caipex-logica/pull/10)에서 최종 커밋, main 배포와 공개 키트의 비교 결과를 확인한다.
- 사용자 승인 후 [최종 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52698225474)이 통과한 b6aa3ba를 88fece2로 병합했다. [main 검증과 배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52698300839) 및 로컬 151개 시험이 성공했다. 공개 파일 5개가 HTTPS 200이며 로컬과 일치했다. 실제 ZIP에서 소켓 차단 재생과 번역 검토 JSON 일치를 확인했다. 해시는 [PR #10](https://github.com/teamprotofelix/caipex-logica/pull/10)에 기록했다.

## P11

- 기준판 88fece2에서 151개 시험과 빌드 통과. 기본 전수검사는 15개 이상 사실에서 UNKNOWN이다. [독립 탐색](../EGL.md)을 선택한 단일 모델 질문에서만 탐색 범위를 계산한다.
- 관찰 규칙의 조건·예외와 판단 의무를 제약 연결 단위로 확장한다. 별도 배경의 모순 및 관찰 밖 규칙의 도달성도 확인한다. 보고서와 run.json에서 실제 부분 할당과 전체 환산 수를 구분한다.
- 소형 모델 60개에서 기존 전수검사와 일치했다. [20개 사실 예제](../../examples/scaling/independent.egl)는 부분 할당 52건으로 전체 1,048,576개 중 허용 589,824건, 판단 의무 196,608건을 계산했다. 별도 진리표로 모든 조합을 대조했다. 공백 147,456건과 충돌 49,152건의 첫 반례를 각각 전체 모델에서 재생했다.
- 자체 검토에서 다른 규칙이 여러 집합을 가로지르는 경우와 보이지 않는 제약 모순, 반례 재생 실패, 해시를 갱신한 계수 변조를 시험했다. 기존 최상위 예제의 기본 전수검사 전제와 맞지 않는 대형 예제는 별도 폴더에 두고 전용 시험과 키트 시험에 등록했다.
- 신규 14개 포함 로컬 165개 시험과 빌드, 소켓 차단 키트, notice IR 및 512개 사건 비교가 통과했다. 결합 범위 14개, 전체 사실 256개, 추정 작업량 2,000,000의 한도를 적용한다. 한도 초과는 UNKNOWN이며 전후 비교·번역 대조·전권 통합 검사의 탐색 범위는 그대로다. 실제 전권 처리는 미검증이다.
- [94a3568의 PR 검증](https://github.com/teamprotofelix/caipex-logica/actions/runs/52700086983)이 성공했다. [PR #11](https://github.com/teamprotofelix/caipex-logica/pull/11)에서 최종 커밋과 배포된 독립 탐색 결과를 확인한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52700172541)와 [57e670b의 main 검사와 배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52700245475)가 성공했다. 공개 파일 5개와 로컬 빌드가 일치했고 공개 ZIP(81e561957e5bc41040b9792e15a862c4f4cb88a1430d88d15ac47c2475d6900a)의 소켓 차단 시험과 20개 사실 예제 대조도 통과했다.

## P12

- 원격 main 57e670b에서 기존 165개 시험과 빌드, 키트 검사가 통과했다. [구간별 실습](../BATCHING.md)에 기존 진행표를 유지하는 --audit 실행과 복구 절차를 추가했다.
- 가상 112쪽 112구간에서 B001을 나중에 입력해 일괄 실행과 같은 진행표를 얻고 B112와 충돌을 확인했다. 용어 정의 변경은 B001·B002·B111·B112까지 전파됐다. 자체 검토에서 전역 제약 용어 변경과 종전 규칙의 반대편 영향, 미선언 필요 요건의 복구를 보완했다.
- 로컬 175개 시험, 빌드, 소켓 차단 키트, IR 및 512건 비교 통과. 키트 발췌 예제는 일괄·재개 결과 파일이 동일했다. B002 판독 보류로 전권은 NOT_RUN이다. KR7 854쪽 112구간은 계획만 검사했다. 통합 모델은 여전히 이진 사실 14개까지 열거한다.
- [37cf7fa의 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52716984723)가 통과했다. 추가 검토에서 별칭을 다른 사실로 옮겼을 때 이전과 새 사실의 사용자 모두가 검토 대상이 되도록 보완했다. 추가 후 로컬 176개 시험과 빌드, 소켓 차단 키트, IR과 512건 비교가 통과했다. 최종 결과와 공개 키트 검사는 [PR #12](https://github.com/teamprotofelix/caipex-logica/pull/12)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52717125258)와 [43b40a2의 main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52717201760)가 성공했다. 공개 파일 5개가 로컬과 일치했다. 공개 ZIP(774124a69096afefa14bf9716d4e65b1080a103a3c4d6d2b02c5c1d6de3d51d1)의 소켓 차단 시험과 복구 기록 대조가 통과했다.

## P13

- 기준판 43b40a2의 176개 시험과 빌드가 통과했다. [보고서 첫 장](../REVIEW.md)에서 대표 진단과 원문·사건·같은 입력의 전후 판단·전문가 확인 상태를 연결했다. 기존 P05 묶음의 보고서 해시를 보존하고 실제 기준판 출력도 재생했다.
- 자체 검토에서 첫 차이가 다른 사건인 경우와 미실행·진단 0건 구분, 비교 질문 부재, 도달 불가, 전문가 상태 변조를 확인했다. 신규 6개 포함 182개 시험과 빌드, 소켓 차단 키트, IR 일치 및 512건 비교가 통과했다.
- [재시험 기록](../BENCHMARK.md)에 P08과 신규 표본 결과를 구분했다. 제3자의 직접 재생, 진단관 독립 표본과 실제 PDF를 사용한 경로별 대화 검증이 남아 있다. 다음 세션은 인수시험 절차에 따라 미실시 항목부터 확인한다. 정식판 판단은 보류한다.
- [4088a60의 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52782219042)가 성공했다. 최종 커밋과 main 배포, 공개 키트 재생 결과는 [PR #13](https://github.com/teamprotofelix/caipex-logica/pull/13)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52782382797)와 [3ed9b25의 main 검사와 배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52782474485)가 성공했다. 공개 파일 5개가 로컬 빌드와 일치했다. 공개 ZIP(1b31088e8f5c1c1d59ccf2d4f13149602ed10505ca07a6b0066a5f89c6d38118)의 소켓 차단 시험과 별도 폴더에서 묶음 2개, 사건 3건 재생이 통과했다.

## P14

- 원격 main 3ed9b25에서 182개 시험과 빌드 통과. [통합 계획](CAIPEX_LOGICA_P14-P34.md)과 [진행관리표](CAIPEX_LOGICA_P14-P34.csv)를 등록하고 [표본별 검증 도구](../EGL_BASELINE.md)를 구현했다. 현행 EGL 문법과 실행 의미는 유지했다.
- 자체 검토에서 건수만 같은 오답을 구분하도록 첫 변화 입력과 전후 출력 키를 검사했다. 미상·미실시를 0건으로 저장하지 않는지, 임의 명령·링크·덮어쓰기 거부와 비공개 인용·경로 제외를 확인했다.
- 로컬 시험 190개, 빌드, 소켓 차단 키트, IR과 512건 비교 통과. [집계](../BENCHMARK.md)는 완료 3행, 부분 2행, 미실시 4행이다. 다음 P15는 표현 한계와 번역 오류를 구분하고 비공개 실측이 없는 항목은 보류한다.
- [d273bac의 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52924311065)가 통과했다. 최종 커밋과 main 검증 및 공개 키트 대조 결과는 [PR #14](https://github.com/teamprotofelix/caipex-logica/pull/14)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52924403513)와 [ebb280e의 main 검증 및 배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52924474004)가 성공했다. 공개 파일 5개와 로컬 빌드가 일치했다. 공개 ZIP(f35b375c48d7ceb400128eb4e2d35393c5216959999e58aeeb085bc17950fe6f)에서 소켓 차단 시험과 JSON·Markdown 결과 대조가 통과했다.

## P15

- 원격 main ebb280e의 기존 190개 시험과 빌드를 확인하고 [표현 한계 검토](../EGL_GAP_MAP.md)를 구현했다. P14의 9표본과 S번호가 있는 11단위를 따로 집계했다. 가상 대조군에서 수동 전개, 번역 오류, 날짜 연산 미지원을 재현했다.
- 자체 검토에서 목록 변경, 근거 누락·중복, 미제공 자료의 정상 분류, 자유기술 유출과 출력 덮어쓰기를 검사했다. 199개 시험, 빌드, 소켓 차단 키트, IR과 512건 비교가 통과했다.
- [평가 설계](../ACCEPTANCE.md)에 P33 경로별 100단위·300건과 판정 기준을 고정했다. [표본 결과](../BENCHMARK.md)는 실제 PDF와 독립 평가의 성적을 포함하지 않는다. 다음 P16에서는 현행 불리언 규칙의 출력과 근거를 보존하는 새 컴파일 경로를 개발한다.
- [eaea07d의 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52927506842)가 통과했다. 최종 커밋과 main 배포 및 공개 결과 대조는 [PR #15](https://github.com/teamprotofelix/caipex-logica/pull/15)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52927605081)와 [d4ee9df의 main 검사와 배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52927680945)가 성공했다. 공개 파일 5개와 로컬 빌드가 일치했다. 공개 ZIP(808bb3059a106392543df88258b476bf295d433771d2584caa1f294292cb3e06) 소켓 차단 시험과 JSON·Markdown 대조 통과.

## P16

- 원격 main d4ee9df에서 기존 199개 시험과 빌드가 통과했다. [EGL 0.2 논리값 실험판](../EGL_02.md)에 버전 분기, AST와 위치 진단, 의미 IR 및 참조 실행기를 추가했다. 기존 0.1 IR은 보존한다.
- 자체 검토에서 미상값에 대한 제약 만족 가능성과 규칙 발동을 구분하고 저장 IR의 참조 변조, 중복·미정의 이름, 잘못된 타입과 S번호 누락을 검사했다. --v2로 0.1을 처리할 때 구판 파서의 구조와도 대조한다.
- 기존 소형 예제 6개에서 참·거짓·미상 입력 157,710조합의 상태·제약·발동·출력·근거가 일치했다. 20개 사실 예제는 구조 및 대표 입력 3건만 대조했다. 로컬 시험 212개, 빌드, 소켓 차단 키트와 기존 notice IR 및 512건 비교 통과.
- P17에서 정수·객체·열거형을 확장한다. 현재 0.2 입력은 tools/egl.py에서만 지원하며 분석 묶음 이관은 P23 대상이다. 실제 PDF와 독립 인수 평가는 미실시다.
- [ff85223의 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52928453789)가 통과했다. 최종 커밋과 main 검사·배포 및 공개 키트 대조는 [PR #16](https://github.com/teamprotofelix/caipex-logica/pull/16)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52928540802)와 [7054275의 main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52928622251)가 성공했다. 공개 파일 5개가 로컬과 일치했다. 공개 ZIP(4432f7ce7d63e6d6340185c14b2d9903be6b2d794923650789fff3a1677d1c73)의 소켓 차단 시험, IR v2·사건 출력과 512건 비교 통과.

## P17

- 원격 main 7054275에서 기존 212개 시험과 빌드 통과. [EGL 0.2 타입과 객체](../EGL_02.md)에 출원·청구항 필드, 판단 근거와 정수·열거형 동등 비교를 추가했다. IR 2.1의 객체 ID, 소속, 필드 타입과 원문 위치를 재컴파일로 대조한다.
- 자체 검토에서 조건·예외·필요 요건의 다른 항 참조, 다른 출원 접근, 논리와 정수 혼용, 근거 누락, 필수 키 누락과 미상, 변조된 IR을 시험했다. 가상 2개 항의 판단을 맞바꾸면 발동 규칙도 R1에서 R2로 바뀐다. 동일 대상 충돌 반례를 다시 입력해 재현했다.
- 로컬 222개 시험, 빌드, 소켓 차단 키트, 기존 notice IR과 512건 비교 통과. 예제는 등가 입력 32조합에서 충돌과 도달 불가 규칙이 없었다. 실제 PDF와 독립 평가 미실시. 0.2는 CLI 실험판이며 집합은 P18, 정수 대소 비교는 P19, 분석 묶음 이관은 P23에서 다룬다.
- [8557f48의 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52930678342)가 통과했다. 최종 CI와 main 배포, 공개 키트 실측은 [PR #17](https://github.com/teamprotofelix/caipex-logica/pull/17)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52930785289)와 [ee6a570의 main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52930890349)가 성공했다. 공개 파일 5개 일치, ZIP(de6eda7453c8885005f31e250f0ea32e9d981d5620f5bbaa055d4d8008e58449) 소켓 차단 시험과 IR 2.1 및 사건 결과 대조 통과.

## P18

- 원격 main ee6a570에서 222개 시험과 빌드 통과. [EGL 0.2 집합](../EGL_02.md)에 같은 출원의 청구항 집합, 목록 완전성, FORALL·EXISTS·COUNT, 조건별 항 ID와 개수 범위를 추가했다.
- 자체 검토 중 빈 집합에서도 조건 변경을 IR 재대조로 식별하도록 수정했다. 다른 출원 접근, 변수 범위 이탈, 중복 항과 서로 다른 필드 타입을 거부한다. 빈 목록은 변수와 문법만 검증한다.
- 완전·불완전 목록과 원소 0~2개의 참·거짓·미상 조합 26건에서 수동 전개 결과와 대조했다. COUNT 비교 5종과 경계 0~3을 포함한다. 충돌 반례 재입력, 불완전한 제약의 UNKNOWN도 확인했다. 중첩 수량자와 실제 PDF 독립 평가는 미실시다. 일반 정수 비교는 P19에서 진행한다.
- 로컬 시험 230개, 빌드, 소켓 차단 키트와 기존 notice IR 및 512건 비교가 통과했다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52932134306)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #18](https://github.com/teamprotofelix/caipex-logica/pull/18)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52932216273)와 [6b89eac의 main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52932321405)가 성공했다. 공개 파일 5개 일치. 공개 ZIP(c63862c53627d2293a7367cbff4f84c457fae3ba6c3ad418f513024f3a39578a)의 소켓 차단 시험, IR 2.2와 사건 결과 대조 통과.

## P19

- 원격 main 6b89eac에서 기존 230개 시험과 빌드 통과. [EGL 기한 계산](../EGL_02.md)에 정수 구간 비교, 날짜·기간·기한과 계산 정책을 추가했다. IR 2.3과 사건별 JSON 묶음에 정책과 달력의 근거·판본을 보존한다.
- 가상 기대표 9건과 기한 전날·당일·다음 날을 대조했다. 초일, 윤년, 월말, 주말과 연속 휴일, 정책·판본 미상, 달력 범위 이탈, 다른 객체 기산일 접근, 정수 구간 충돌 반례를 시험했다. 자체 검토에서 최대 날짜 초일 포함 계산의 중간 오버플로를 고쳤다. 비교 문법 도입 후 기존 오류 시험 1건이 실패하여 논리값 대소 비교 진단과 잔여 토큰 진단을 분리했다.
- 수정 후 로컬 240개 시험, 빌드, 소켓 차단 키트, 기존 notice IR과 512건 비교 통과. 실제 법정 달력·PDF 검증은 미실시다. 날짜 전수 탐색은 UNKNOWN이다. P20은 도출 사실, 기존 분석 ZIP 이관은 P23에서 다룬다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52970551060)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #19](https://github.com/teamprotofelix/caipex-logica/pull/19)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52970664190)와 [3159f5e의 main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52970758198)가 성공했다. 공개 파일 5개 일치. 공개 ZIP(8fe69fe89c8383c15a6317f4c6032dd8ef56438de1b639a48d822841d1037ddf) 소켓 차단 시험과 IR 2.3, 사건 결과 및 JSON 묶음 대조 통과.

## P20

- 원격 main 3159f5e에서 기존 240개 시험과 빌드 통과. [EGL 도출 사실](../EGL_02.md)에 논리값 도출과 실제 행위 입력을 추가했다. IR 2.4의 도출 노드에 조건·근거·직접 의존 관계를 기록한다. 사건 JSON에서 각 조건의 발동과 상반된 근거를 확인할 수 있다.
- 자체 검토에서 입력과 결론의 이름이 겹치면 순환으로 먼저 진단하는 문제를 수정했다. 3단계 도출 선언 순서 6가지, 완전 입력 16조합, 통지 의무와 이행 미상, 직접·간접 순환, 상반된 결론의 반례 재생, 제약 미확정 후보와 집합·기한 참조를 시험했다.
- 논리값의 비순환 추론만 지원한다. 날짜 전수 탐색, 실제 PDF 및 독립 평가는 미실시다. 예외 우선순위는 P21, 기존 분석 ZIP 이관은 P23에서 다룬다.
- 수정 후 로컬 시험 251개, 빌드, 소켓 차단 키트, 기존 notice IR 대조 및 512건 비교 통과.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52974535300)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #20](https://github.com/teamprotofelix/caipex-logica/pull/20)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52974629513)와 [c9cd98b의 main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52974738394)가 성공했다. 공개 파일 5개 일치. 공개 ZIP(b51c83bbb6a0e9e667ad14724bb91308618df905117e3c62e608ff0ae22b7cf7) 소켓 차단 시험과 IR 2.4, 사건 결과 및 JSON 묶음 대조 통과.

## P21

- 원격 main c9cd98b에서 기존 251개 시험과 빌드 통과. [EGL 예외와 재예외](../EGL_02.md)에 대상 규칙, 범위·주체·행위 검증, 우선 근거와 억제 경로를 추가했다. IR 2.5에서 관계 선언과 규칙 근거를 구분한다.
- 자체 검토에서 상위 조건이 미상이어도 하위 대체 조건이 참이면 상위 규칙은 최종 발동할 수 없도록 처리했다. 참·거짓 8조합과 미상 포함 27조합을 독립 기대표로 대조했다. 대상·범위 오류, 순환, 병렬 예외, 우선 근거 누락 시 충돌 반례 재생, 도출 사실 연동, 저장 IR 변조를 시험했다.
- 로컬 261개 시험, 빌드, 소켓 차단 키트, 기존 notice IR 및 512건 비교 통과. 가상 공개 모델만 사용했으며 실제 PDF와 우선 해석의 법적 타당성은 미검증이다. 양태 관계는 P22, 기존 분석 ZIP 이관은 P23에서 다룬다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52977498681)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #21](https://github.com/teamprotofelix/caipex-logica/pull/21)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52977587515)와 [15a6cd6의 main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52977675357)가 성공했다. 공개 파일 5개 일치. 공개 ZIP(5d9d07fe305d0cdea1f8a1fe55ffd5b4abdf17601aa475e4c15e428e8d5129b1) 소켓 차단 시험과 IR 2.5, 사건 결과 및 JSON 묶음 대조 통과.

## P22

- 원격 main 15a6cd6에서 기존 261개 시험과 빌드 통과. [양태 관계표](../EGL_02.md)에 의무·금지·허용·재량·면제와 작위·부작위를 정의했다. IR 2.6의 범위·주체·행위·대상·시점이 모두 같은 경우만 비교한다. 재량은 양쪽 선택을 보장하는 해석이다.
- 자체 검토에서 우선 근거가 없으면 대상 규칙이 제3의 규칙과 일으키는 충돌도 보류하도록 보완했다. 양태와 방향 100쌍을 독립 기대표와 대조했다. 면제와 금지의 구별, 시점·주체 등 5개 항목 불일치, 예외 적용, 나머지 6개 양태의 검사 제외 표시, 가상 제출 모델 8조합과 R1/R3 반례 재생을 검증했다.
- 로컬 271개 시험, 빌드, 소켓 차단 키트, 기존 notice IR 및 512건 비교 통과. 시점 구간 겹침, 동의어와 실제 법적 타당성을 자동 판단하지 않는다. 실제 PDF 독립 평가는 미실시다. 다음 P23은 이전 버전 변환 및 분석 묶음 통합이다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52985336832)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #22](https://github.com/teamprotofelix/caipex-logica/pull/22)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52985443455) 및 병합 62dca61의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52985521926) 통과. 공개 파일 5종 일치, 키트 SHA-256 c10ee5c2de99e67187fd9e918052863a6bc624057d1b3e2d0544432fc7fef210. IR 2.6 R1/R3 반례 확인.

## P23

- 원격 main 62dca61의 271개 시험과 빌드에서 시작했다. [실행 절차와 한도](../MIGRATION.md)에 변환, IR 검증, 진단, 포장과 재생 명령을 기록했다. CHATGPT.md와 배포 키트에 반영했다.
- 원본을 보존하고 EGL 0.1과 0.2의 구조, 허용 사건, 발동, 출력과 근거를 비교한다. 전수 비교는 논리 사실 14개 이하에 한한다. S번호 누락, 차이 또는 허용 사건 0건이면 쓰기 전에 중단한다.
- 자체 검토에서 정의 첫 콜론 보존, 해시를 다시 쓴 변조 자료 거부, 양태 충돌 두 규칙의 효과와 행·열 표시를 확인했다. basic과 alert의 이관 전후 진단과 반례 파일 일치. 가상 제출 예제 8조합 중 R1/R3 충돌 반례와 별도 지정 사건을 구분했다.
- 로컬 280개 시험, 빌드, 소켓 차단 키트, notice IR 및 512건 비교 통과. 구판 재생, 이관 폴더와 단일 모델 ZIP 검증·재생 성공. 확장 타입은 단일 파일로 검사하며 번역 폴더 질문 검증은 논리 모델에 한한다. 실제 PDF·법적 타당성 검증 미실시. 다음 P24는 선택적 SAT/SMT 검증이다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52987821514)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #23](https://github.com/teamprotofelix/caipex-logica/pull/23)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52987920049)와 병합 8401fef의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52988015197) 통과. 공개 파일 5개 일치, 키트 SHA-256 bcb06d2312d8312a0938cfaa008493ed714da0b0363a7978d3e0eb936922a74d. 이관·단일 모델 ZIP 재생 성공.

## P24

- 원격 main 8401fef의 기존 시험 280개와 빌드에서 시작했다. [선택형 존재 검사](../SOLVER.md)에 설치, 범위, 재현과 종료값을 기록했다. 검증기는 Linux 격리 자식에서 실행하며 표준 키트에는 포함하지 않는다.
- 확장 환경에서 python -m unittest discover -s tests/extended -p solver_cases.py -v 통과. 시드 2401로 만든 128개 모델에서 전수검사와 일치했다. SAT 36개 모두 재생했고 UNSAT 84개와 배경 모순 8개를 구별했다. 논리값 30개 모델과 1ms 시간 초과도 시험했다.
- 자체 검토로 검증기 버전, 반례 타입·범위·제약과 모든 요청 규칙 발동을 재확인하도록 보완했다. 가상 통지 예제에서 7일째 의무와 금지가 충돌하고 8~30일 범위에서는 동시 발동하지 않았다. 논리·유한 정수의 존재 질문에 한하며 건수·법적 타당성·실제 PDF 품질은 평가하지 않았다. 다음 P25는 의존 그래프와 변경 영향 검사다.
- python3 -m unittest discover -s tests -v 284개, python3 tools/build.py, 소켓 차단 키트, notice IR과 512건 비교 통과. 표준 환경은 검증기 미설치를 NOT_RUN으로 표시했다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52989260438)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #24](https://github.com/teamprotofelix/caipex-logica/pull/24)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52989351149)와 병합 458769b의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52989454125) 통과. 공개 파일 5개 일치, 키트 SHA-256 614f933aab1e61d16daf646922f6efe7439491f89ef57c9b119e8f337856dde2. 통지 7일째 SAT와 8~30일 UNSAT 재현.

## P25

- 원격 main 458769b의 284개 시험·빌드에서 시작했다. [개정 영향 검사](../IMPACT.md)에 두 판의 구간 표식, 별칭, 안전 조건, 실행 명령과 결과 판독법을 기록했다. 기존 체크포인트와 별도인 EGL 파일 두 개를 입력한다.
- python3 -m unittest discover -s tests -p test_impact.py -v 10개 통과. 가상 112구간의 예외 삭제로 B001과 B112에서 충돌했다. 개정판 규칙 3개 재검사와 109개 결과 재사용이 전체 재검사와 일치했다. 별칭 재지정과 미사용 정의 삭제도 대조했다. 사용 중인 정의 삭제는 전체 컴파일과 같은 오류로 검사 미실행이다.
- 자체 검토에서 구판의 삭제된 연결, 공유 S번호와 도출 결론, 남겨둔 반례와 발동 불가 규칙을 점검했다. 배경 모순이나 한도 초과 시 완료 규칙을 집계하지 않도록 보완했다. 확장 IR은 전체 재검사하고 별칭은 검토용으로만 쓴다. 실문서 품질 및 속도 향상은 미측정이다. 다음 P26은 절차와 상태 전이다.
- python3 -m unittest discover -s tests -v 294개, Z3 확장 3개, python3 tools/build.py, 소켓 차단 키트, notice IR과 512건 비교 통과. 추출 키트의 3구간 예제에서 부분 검사와 전체 검사 일치 및 R1/R3 재생을 확인했다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52992570995)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #25](https://github.com/teamprotofelix/caipex-logica/pull/25)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/52992676001)와 병합 80ea4dc의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/52992781898) 통과. 공개 파일 5개 일치, 키트 SHA-256 02141f4d97b7e294450bdcea0b6a7e5a9201271fb6898a9ff2451d4619cfe461. 개정 예제의 부분·전체 검사 일치와 R1/R3 재생 확인.

## P26

- 원격 main 80ea4dc의 294개 시험과 빌드에서 시작했다. [절차 실행](../PROCEDURE.md)에 상태·사건·초기·종료·전이 선언과 IR 2.7, 지정 경로 실행 및 묶음 재생 방법을 기록했다. 실행 내 사실은 고정한다.
- python3 -m unittest discover -s tests -p test_procedure.py -v 13개 통과. 정상 경로는 2단계 종결, 통지 생략은 R1 발동에도 결정 거부, 중지는 보류에서 진행 불가, 미연결 상태는 구조상 도달 불가다. 날짜 경계, 조건 미상, 복수 전이, 종료 뒤 사건과 잘못된 선언도 시험했다.
- 자체 검토에서 경로 종결과 규칙 미확정을 분리했다. 규칙·기한 미확정은 묶음에 partial로 남긴다. 표준 및 오프라인 스키마를 점검했다. 빌드한 키트의 세 사례에서 직접 실행과 ZIP 재생 결과가 일치하고 저장 IR 대조가 통과했다. 실제 PDF 독립 인수 미실시. 다음 P27은 필수 선행 절차·기한 위반·교착과 반복 경로 탐색이다.
- 오프라인 시험의 임시 출력 절대경로가 거부되어 시험만 상대경로로 수정했다. 수정 후 python3 -m unittest discover -s tests -v 307개, Z3 확장 3개, python3 tools/build.py, 소켓 차단 키트, notice IR과 512건 비교가 통과했다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53082560615)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #26](https://github.com/teamprotofelix/caipex-logica/pull/26)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53082628598)와 병합 a41168b의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53082692464) 통과. 공개 파일 5개 일치. 키트 SHA-256 dca7f3d3174035c493f521498b57c01ca73ad496ff98292b3e69ab0bdde0fd30. 정상·생략·중지 세 경로와 IR 2.7 대조 확인.

## P27

- 원격 main a41168b의 307개 시험과 빌드에서 시작했다. [절차 경로 탐색](../TEMPORAL.md)에 IR 2.7의 고정 사실·날짜와 선행·기한 질문, 탐색 한도 및 실행·재생 명령을 기록했다. 사건별 분기와 경로 이력을 유지하고 P26으로 반례를 재생한다.
- python3 -m unittest discover -s tests -p test_temporal.py -v 11개 통과. 우회·반복·이송·지연 16조합과 도착 상태가 같은 서로 다른 경로, 기한 경계, 미상과 복수 전이, 한도, 미도달 질문 및 재생 불일치를 시험했다.
- 자체 검토에서 기산 전 날짜 판단 보류와 전문가 근거가 붙은 기산일 비교를 보완했다. 경로 길이와 경로 수에 한도를 두며 사건별 시간 경과와 실제 법적 위반을 추론하지 않는다. 실제 PDF 독립 인수는 미실시다. 다음 P28은 반례 축소와 진단 근거 연결이다.
- python3 -m unittest discover -s tests -v 318개, Z3 확장 3개, python3 tools/build.py, 소켓 차단 키트, notice IR 및 512건 비교 통과. 정상·한도 내 미발견·위반 예제의 ZIP 재생과 직접 실행 일치. 위반 예제는 깊이 6, 상태 4개, 초기 포함 경로 16개, 반례 5건이며 순환으로 탐색 미완료다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53084358850)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #27](https://github.com/teamprotofelix/caipex-logica/pull/27)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53084433144)와 병합 2710b86의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53084505716) 통과. 공개 파일 5개 일치, 키트 SHA-256 427e6ec7def81cd5d35f8f99df9d04ed4e5845b356fbec23ac4cc66e4365dcca. 세 예제와 위반 경로 5건의 개별 재생 확인.

## P28

- 원격 main 2710b86의 318개 시험·빌드에서 시작했다. [반례 축소와 근거 확인](../EVIDENCE.md)에 review --evidence 옵션과 범위, 재현 방법을 기록했다. 기존 입력·반례·기본 실행은 유지한다.
- python3 -m unittest discover -s tests -p test_evidence.py -v 9개 통과. 이진 입력은 허용 보완 전부에서 같은 위반을 확인한다. 단일 모델은 128회 한도의 삭제 시험으로 최소성을 보증하지 않는다. 가상 절차의 반례 5개 모두 축소 전후 재현했다. 통지 누락에는 우회 조건만 남고 기한 초과에는 우회와 두 날짜가 남았다.
- 자체 검토에서 사건 하나씩 삭제로는 줄지 않는 순환 경로를 발견했다. 복귀 구간을 먼저 제거해 4단계를 2단계로 축소하고 같은 복귀 상태와 전이를 확인했다. 번역·절차 ZIP을 새 폴더에서 재생했으며 근거를 수정하고 해시를 갱신한 사본은 validate와 replay 모두 거부했다. 실제 PDF 독립 인수는 미실시다. 다음 P29는 정의 범위와 개념 관계다.
- python3 -m unittest discover -s tests -v 327개, Z3 확장 3개, python3 tools/build.py, 소켓 차단 키트, notice IR 및 512건 비교 통과. 경로 탐색의 깊이 한도와 partial 상태도 유지했다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53092314693)가 통과했다. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #28](https://github.com/teamprotofelix/caipex-logica/pull/28)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53092383205)와 병합 f1161bc의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53092443266)가 통과했다. 공개 파일 5개 일치, 키트 SHA-256 1e97619923153133a167d5344c7ece16b992f569f59df29cf3f3398051432a28. 두 묶음의 변조 탐지와 절차 반례 5건 축소 전후 재생을 확인했다.

## P29

- 원격 main f1161bc에서 시작했다. [판본별 용어 사전 검사](../CONCEPTS.md)를 추가했다. python3 tools/concepts.py examples/translation examples/concepts.json 실행 시 접수 두 뜻, 수리 후보 R2, 기준일접수의 R1·R3 상충을 재현했다. 예상 종료값은 3이다.
- 자체 검토에서 원문 지도 해시와 별도로 sourceId와 EGL 판본을 각각 확인하고, 사실 ID 연결 시 이름과 정의까지 대조하도록 보완했다. python3 -m unittest discover -s tests -p test_concepts.py -v 9개 통과. 3개 개념의 방향별 관계 4,096개 조합을 각각 8가지 소속 할당과 대조해 불일치 0건이었다.
- 가상 자료만 사용했다. 자연어 관계의 진위와 승인자 신원은 수동 확인한다. 기존 EGL 판정·ZIP은 그대로 유지한다. 실제 PDF 독립 인수 미실시. 배포 확인 뒤 P30에서 법적 근거 유형과 효력 범위를 다룬다.
- python3 -m unittest discover -s tests -v 336개, Z3 확장 3개, python3 tools/build.py, 소켓 차단 키트, notice IR 및 512건 비교 통과.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53106488284) 통과. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #29](https://github.com/teamprotofelix/caipex-logica/pull/29)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53106556351)와 병합 0fe6700의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53106638157)가 통과했다. 공개 파일 5개 일치, 키트 SHA-256 37b4dbec2f0d6c4017b528751d487dec75f5b7c7d0907d0c88a1159f2624ebc9. 동명 분리·후보 보류·배타 상충 재현.

## P30

- 원격 main 0fe6700에서 시작했다. [법적 근거 대조](../AUTHORITIES.md)는 해석별 EGL과 원문 지도에 인용 목록을 연결한다. python3 tools/authorities.py examples/translation examples/authorities.json 실행 시 A1 충돌 후보, A2 이동과 판본 차이, A3 삭제, A4 출처 누락과 위법성 검토 사유, A5~A8 인용 누락을 재현했다. 예상 종료값은 3이다.
- 자체 검토에서 원문 지도만으로는 같은 판본의 EGL 변경을 알 수 없어 모델 해시 대조를 추가했다. 충돌 조합 외의 양태 차이도 검토 대상으로 남긴다. 전문가 확인으로 후보를 확정하거나 진단을 지우지 않는다.
- 가상 자료만 사용했다. 공식 자료 조회·판례 사실관계 판단·전문가 인증·실제 PDF 인수는 미실시다. 기존 EGL 판정과 ZIP은 유지한다. 배포 확인 후 P31에서 시행일·경과규정과 개정 영향을 다룬다.
- python3 -m unittest discover -s tests -v 345개(신규 9개), Z3 확장 3개, python3 tools/build.py, 소켓 차단 키트, notice IR 및 512건 비교 통과. 잘못된 입력은 종료값 2로 거부했다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53108469922) 통과. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #30](https://github.com/teamprotofelix/caipex-logica/pull/30)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53108563495)와 병합 e9b9476의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53108638298)가 통과했다. 공개 파일 5개 일치, 키트 SHA-256 62e146793de1ef567c50f1e44bd5124aae6c89e36195b031995a9825f0f17dd5. 인용 진단 6개와 누락 4건 재현.

## P31

- 원격 main e9b9476에서 시작했다. [개정 영향 대조](../REVISION.md)의 명령으로 가상 사건 6건을 실행했다. 시행 전날 구판, 당일 및 이후 신판, 경과규정 구판을 확인했다. 접수일 미상의 적용판 보류와 흠결 미상의 비교 불가를 분리했다. 예상 종료값은 3이다.
- 자체 검토에서 접수일이 판단일보다 늦어도 양쪽 결과가 나오는 문제를 수정했다. 같은 효과라도 마감일이 바뀌면 판단 변화로 기록한다. 판본 파일을 바꿔 넣으면 해시 대조로 거부했다.
- 한 쌍의 판본과 접수일 경과규정을 다룬다. 소급 시행·복수 경과규정·절차 경로 비교와 실제 PDF 독립 인수는 미실시다. 배포 확인 후 P32에서 전권 실행과 재개를 점검한다.
- python3 -m unittest discover -s tests -v 355개(신규 10개), Z3 확장 3개, python3 tools/build.py, 소켓 차단 키트, notice IR 및 512건 비교 통과.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53114870939) 통과. 최종 CI와 main 배포 및 공개 키트 실측은 [PR #31](https://github.com/teamprotofelix/caipex-logica/pull/31)에 기록한다.
- [최종 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53114951220)와 병합 d824bb9의 [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53115022497)가 통과했다. 공개 파일 5개 일치, 키트 SHA-256 2122515b3c2a2e55af2d3d43e0021b0e16ee3086b369cf6b5e4ae8003869545a. 가상 6건의 판본 선택과 비교 및 보류 2건 재현.

## P32

- 원격 main d824bb9에서 시작했다. [전권 검사 범위](../BATCHING.md)의 --inventory 예제를 실행했다. 가상 발췌본 4문장 중 열거 2건, 명시적 제외 1건, 판독 보류로 미실행 1건이다. 전권은 NOT_RUN이며 일괄·재개 진행표와 범위 보고서가 각각 바이트 단위로 일치했다.
- 자체 검토에서 제출된 문장만 집계하면 누락된 S번호를 발견할 수 없음을 확인했다. 목록 대비 누락은 done을 partial로 낮추고 목록 변경·생략 재개를 거부한다. 원문 해시를 바꿔 KR7 이름이나 같은 854쪽·112구간 배정을 재사용하는 시험도 거부했다.
- test_inventory_112에서 독립된 가상 112쪽·112구간을 56구간 이후 재개해 일괄 진행표 및 집계와 일치했다. 열거 연결 문장 112건, 미실행 0건이다. 실제 KR7 PDF는 제공되지 않아 판독·번역·실측하지 않았다. 목록 자체의 완전성은 별도 확인이 필요하다. 병합과 배포 검증 뒤 P33 독립 인수로 진행한다.
- 새 판독 보류 ID 검사가 중복 귀속 오류보다 먼저 실행돼 기존 시험 1건이 실패했다. 두 조건의 입력을 분리해 재개 시험 17건을 재확인했다. python3 -m unittest discover -s tests -v 364개, Z3 확장 3개, python3 tools/build.py, 소켓 차단 키트, notice IR 및 512건 비교 통과.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53117507232) 통과. 최종 CI는 [PR #32](https://github.com/teamprotofelix/caipex-logica/pull/32) 본문 참조. 병합·배포 미실시.
- [최종 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53117583721)와 구간 시험 20개를 확인하고 5cdcd59로 병합했다. [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53118660033) 성공, 공개 파일 5개 일치, ZIP SHA-256 55e040aeddbe80676fceba1809b147ddc9a4ee098f3fa8c8547ae7ef8aee6e5d. 소켓 차단과 가상 발췌본의 일괄·재개 진행표 및 집계 바이트 대조 통과.

## P33

- 원격 main 5cdcd59에서 시작했다. [독립 평가 절차](../ACCEPTANCE.md)와 [실측 기록](../BENCHMARK.md)을 갱신했다. tests/e2e/independent.py의 seal, freeze, score로 원본·비공개 정답과 최초 응답을 분리해 고정하고 재생 기록과 대조한다. 개인정보와 정답은 공개하지 않는다.
- 자체 검토 후 다른 대화의 재생 로그를 해시만 바꿔 연결하지 못하도록 대화 ID·판본·고정 파일·재생자를 대조했다. 해석 혼합과 불완전한 사건, 의무·금지 역전의 합격을 차단했다. python3 -m unittest discover -s tests -p test_independent.py -v 합성 11건 통과.
- 공개 키트의 별도 폴더에서 기본 합성 묶음 validate·replay를 실행했다. 개발자 자체 확인이며 제3자 실적은 없다. 배포 5cdcd59 A10은 PASS, 새 대화는 URL·TXT·ZIP 각 13행 NOT_RUN, score 종료값 3이다. 독립 표본·정답, 최초 응답과 별도 평가자 재생 증거가 없어 품질 점수는 산출하지 않았다. P34 공개 판정에는 미충족으로 이관하고 후보판을 유지한다.
- python3 -m unittest discover -s tests -v 375개, Z3 확장 3개, python3 tools/build.py, 소켓 차단 키트, notice IR 및 512건 비교 통과.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53119119549) 통과. 최종 CI는 [PR #33](https://github.com/teamprotofelix/caipex-logica/pull/33) 본문 참조. 병합·배포 미실시.
- [최종 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53119197504)와 독립 채점 시험 11개를 확인하고 4988c59로 병합했다. [main 검증·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53120038318) 성공, 공개 파일 5개 일치, ZIP SHA-256 41a0d042f1e2916061a9dedb3f6f9d0fdf57dc6fb9d7a31bab62dc88eeae30b5. 공개 키트 소켓 차단 A10 통과. 배포 4988c59 기준 독립 채점은 39행 NOT_RUN, complete=false, 종료값 3이다.

## P34

- 원격 main 4988c59에서 시작했다. [후보판 호환표와 공개 판정](../CANDIDATE.md)에 언어·IR·분석 묶음과 실행 예제, 이관 및 복구 절차를 연결했다. 사이트와 TXT의 0.1 단독 표시를 수정하고 KIT.json과 release.json에 동일한 지원 목록과 공개 상태를 기록한다.
- 자체 검토에서 배포 파일과 해시를 함께 변경하면 자체 해시 대조만으로는 확인할 수 없어 python3 tools/build.py --verify-site에 신뢰한 체크아웃의 재빌드 대조를 추가했다. 다른 커밋, 상태 변경, 해시를 갱신한 사이트 변경을 거부한다. 배포 관련 시험 8개 통과.
- 실제 KR7 전권 검증, 독립 평가 39행과 A11 품질 실측, 제3자 재생 및 전문가 승인 미확인. 실제 자료 유출과 미설명 오류의 0건 충족 여부도 확정하지 않는다. 0.2 후보판을 유지한다. 1.0 태그와 정식 공개는 별도 승인 전 진행하지 않는다.
- python3 -m unittest discover -s tests -v 378개, Z3 확장 3개, python3 tools/build.py, --verify-site _site, 새 폴더 소켓 차단 및 호환 예제 9개 컴파일, notice IR과 512건 비교 통과. 후보판 문서의 접수 규칙 R1 발동 및 가상 묶음 재생도 확인했다.
- [첫 PR 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53120458637) 통과. [PR #34 최종 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53120522261)와 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53121551837) 통과. 병합 8c4162b9b5a534e13c64810a039284f19227473616098cdc0d5321bf6374413e. 공개 파일 5개 HTTP 200·재빌드 일치 및 소켓 차단 A10 통과. ZIP SHA-256 387b26ab50b446dedd9ae721bc0b691cb1e32d6677517bc71e94c80cf5302e93.

## P35

- 원격 main과 공개 release.json의 8c4162b를 대조하고 [P35–P50 계획](CAIPEX_LOGICA_P35-P50.md)과 [관리표](CAIPEX_LOGICA_P35-P50.csv)를 등록했다. 기존 review --evidence로 basic의 W1을 재현했다. 새 tools/pilot.py는 번역 폴더와 원문 대장을 대조하고 검증·재생한 결과만 포장한다.
- 자체 리뷰에서 목록 대조와 검토가 서로 다른 파일을 읽을 가능성을 제거했다. review_files가 동일 입력 바이트를 사용한다. 원래 번역 폴더와 다른 정상 묶음, 근거와 해시를 함께 바꾼 묶음 모두 종료값 2로 거부했다. 보류 S02와 원문 대장 미제공은 종료값 3이고 ZIP을 만들지 않았다.
- 접수·철회 동시 참에서 R1과 R2의 LOG-001을 재현했다. 예외·주체·시점 맥락별 독립 대조에서 충돌이 사라지고 예상 출력이 일치했다. 합성 입력만 사용했다. 실제 PDF·판본 대조는 P36 과제다. P33 독립 인수 39행은 미실시이고 0.2 후보판을 유지한다.
- 단위·통합 385개(신규 7개), Z3 확장 3개, 저장 IR 일치, notice 512건 비교, 빌드와 --verify-site _site, 추출 키트의 소켓 차단 A10 통과.
- [첫 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53122443256) verify·solver 통과. [최종 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53122533553)와 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53122606414) 통과. 병합 7868fa49fe410de9817c789b964a007f4b0fc0d725d3a45712828b5034233d08. 공개 파일 5개 HTTP 200·재빌드 일치, 공개 A10과 LOG-001 ZIP 재대조 통과. 키트 SHA-256 f8006a08f00819189946603eef2c71827e899e82a34ab28292175146e8a2e6f9.

## P36

- 원격 main과 공개 release.json의 7868fa4를 확인했다. 기존 구간 계획의 originalPages는 역순도 통과해 순서 검사를 추가했다. tools/intake.py와 발췌 스키마로 원본·요청 범위·인쇄 번호·발췌 PDF를 대조한다. 선택 의존성 PyMuPDF가 없으면 범위 미확인으로 종료한다.
- 비공개 KR7 실측에서 원본 12,266,980바이트와 해시 일치, 물리 854쪽·112구간·책갈피 624개, 인쇄 쪽 후보 742개 대조. 짧은 텍스트 70쪽은 이미지 확인 대상이다. PyMuPDF 1.26.6으로 전체 대장 및 47·48·368·391쪽 발췌 대장 재계산 일치. 역순 PDF, 중복 PDF, 목차 변경 대장은 각각 종료값 2, python3 -S에서 PDF 도구 부재는 3을 확인했다.
- 자체 리뷰에서 오프라인 스키마 호환성, 정수 범위 검사, 누락·중복, 입력과 결과의 분리, 공개 키트의 PDF·private 제외를 확인했다. 실제 문서는 저장소에 넣지 않는다. 이 작업 공간에서는 private/kr7.pdf와 private/request36.json을 사용했다. 후속 세션은 [원본 확인 절차](../SOURCE.md)부터 실행한다.
- 368쪽 표와 391쪽 흐름도는 렌더링으로 위치만 확인했다. P37에서 병합 셀, 화살표의 방향과 귀속을 판독한다. 본문 전체 EGL 변환·법적 판단·독립 인수는 미실시다. 이번 PR의 최종 CI와 병합 상태는 PR 본문과 원격 상태를 대조한다.
- 로컬 전체 시험 392개(신규 합성 7개), Z3 확장 3개, notice 저장 IR과 512건 비교, 빌드·재빌드 일치, 소켓 차단 키트 A10 통과.
- [PR #36 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53123896272)와 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53124225997) 성공. 9a7926dfc2b9ee2d647c0329fafa794effecca01c990313a0d6f9939262676e5 병합 후 공개 5개 HTTP 200·재빌드 일치, 공개 A10 및 비공개 4쪽 대장 대조 통과. 키트 SHA-256 56ff9b0cb6b0f8a604e76d598edbf4b700a78de1f6e7f76abdd0feec297fe8cc.

## P37

- 원격 main과 공개 커밋 9a7926d 및 KR7 해시를 확인했다. 기존 좌표에 병합 폭과 높이, 머리글, 주석 귀속, 방향과 쪽 경계 연결을 추가했다. 대장과 대응표의 인용·방법·확인자를 대조하며 보고서에도 표시한다. layout이 없는 기존 자료의 판독 완료를 추정하지 않는다.
- 실제 PDF에서 물리 47·48·368·391쪽을 다시 대조했다. 원본 이미지 2.4배 확대 후 Codex가 단독 판독했다. 표 5개 머리글·7개 본문 셀·괄호 주석 1개, 도식 10개 노드·8개 실선 연결, 쪽 경계의 본문과 후속 항목 2개를 기록했다. 368쪽은 병합을 펼쳐 4행 × 4열이다. 391쪽은 좌우에 반복되는 동일 번호를 별도 위치로 분리했다. 해당 시작점과 귀속은 사람이 추가 확인해야 한다.
- 비공개 재현은 P36 원본 검증 후 python3 tools/source_map.py private/layout37 --layout private/ledger37.json 으로 수행한다. 이번 표본은 33단위, 종료 3, partial이다. 대응표와 대장은 같은 판독에서 작성했다. 전체 경로·점선·심판 및 소송 부분, 독립 전사 대조, 법적 의미와 EGL 번역은 미실시다. 원본·대장·실제 발췌는 공개 저장소에 넣지 않았다.
- 실제 판독 데이터 복사본에서 병합 폭 변경, 주석 귀속 변경, 실선 반전, 쪽 경계 오류, 머리글 누락을 각각 거부했다. 자체 리뷰에서 판독 전용 경로의 EGL 의존성을 제거하고 진행표 내 빈 쪽을 부분 결과로 표시했다. 합성 검사와 실측을 분리했다. PR 병합과 배포는 별도 승인 후 진행한다.
- P38은 표본별 주체·조건·시점·예외와 예상 사건을 모델 작성 전에 고정하고, 해석별 결과를 분리한다. 이번 개발 표본은 독립 인수에 재사용하지 않는다.
- 로컬 전체 403개(신규 합성 11개), 확장 Z3 3개, 저장 IR 대조, notice 512건, 빌드·재빌드 대조, 키트 소켓 차단 A10 통과. 추출 키트의 python3 -S 판독 결과도 동일했다. 최종 CI 링크는 PR 본문에서 확인한다.
- [PR #37 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53147138072)와 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53148755250) 성공. 병합 ec0d6b70cabcdf3072c907beab38011b76a5cf104aa0303801564605f9e62673. 공개 파일 5개 HTTP 200·재빌드 일치, 소켓 차단 A10과 실측 33개 partial 재현. 공개 키트 SHA-256 539ebb6ac1f568592c69263f01c640b658e1c31e081317ac8d60e62fa7a703d8.

## P38

- 원격 main과 공개 커밋 ec0d6b7을 확인하고 P36 원본과 4쪽 발췌를 재대조했다. 원문과 정상·반대·경계 사건을 번역 전에 고정하는 freeze와 해석별 EGL을 실행하는 check를 구현했다. IR 2~2.3을 지원한다. 원문에 없는 보완은 가정으로 분리하고 정답 미확정·계산 미확정·제약 밖 사건을 채점에서 제외한다.
- 비공개 KR7 368쪽 표 하단 행을 사용했다. S003·S009·S012·S013의 예상표와 원문 대응표를 고정한 다음 A와 B를 따로 작성했다. 주석 적용 범위에 따라 심사 중 제3항만 위반한 B2에서 모델 출력이 달랐다. 각 해석의 채점 대상 4건은 일치, B2는 미확정으로 partial이다. 등록 후 예외를 삭제한 A 복사본은 B1에서 1/4 불일치를 검출했다. 같은 작성자의 개발 표본이며 법적 결론·독립 인수·전권 검증은 미실시다.
- 자체 검토에서 수량 비교가 IR 2.3을 사용함을 확인해 지원 범위를 수정했다. 미확정 사건의 실제 출력과 계산 상태는 별도로 남긴다. 합성 시험으로 의무·허용, 부정 범위, 예외 삭제, 수량 경계, 주체 변경을 검출했다. 원본·실제 자료는 비공개로 보존한다. P39는 PR 승인·배포 확인 후 실제 4개 개발 범위와 독립 검토자 확보 여부를 확인한다.
- 전체 410개(신규 7개), Z3 확장 3개, 저장 IR, notice 512건, 빌드와 재빌드 대조, 추출 키트 소켓 차단 A10 통과. 비공개 ZIP을 풀어 python3 -S로 원안과 변이 결과 바이트 일치를 확인했다. 최종 CI는 PR 본문을 참조한다.
- [PR #38 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53149266772)와 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53150556306) 성공. 병합 961d588e25a67d9965ee7b3b132d71e8acdfd75569118fc4497e744e3d1cad82. 공개 파일 5개 HTTP 200·재빌드 일치, 소켓 차단 A10, 공개 키트에서 실제 368쪽 partial 결과 일치. 키트 SHA-256 6e3c4434e1b411035f5e880d574a00db011b8135dc4734a67a8b0cf438a82c27.

## P39

- 원격 main과 공개 커밋 961d588을 대조하고 KR7 원본의 6쪽을 렌더링해 확인했다. P36 대조 MATCH 후 P38 예상표를 먼저 고정하고 개발 모델 5개를 별도로 작성했다. 네 범위의 결과와 재현 절차는 [개발 점검표](../BENCHMARK.md)에 기록했다. 원문·모델·예상표·실제 출력은 private 아래에 두고 커밋하지 않았다.
- 개발용 24단위 중 규칙 연결 16개, 제외 6개, 보류 2개, 목록 내 누락 0개다. 네 범위에서 해석별 합계 20건을 실행해 재생했다. 785쪽 검색 불가 사건의 출력 차이는 해석 의존적이다. 368쪽 표와 실체 요건은 부분 보류다.
- 자체 리뷰에서 해석 간 사건 입력 불일치와 801쪽 (2) 혼입을 거부하도록 검사했다. 재생 실패 시 최초 결과를 유지한다. 합성 시험으로 결합 조건 약화와 별도 경로 삭제를 재현했다.
- 진단관 대조, 최초 무수정 대화, 사람 수정, 제3자 반례 재생은 증거가 없어 미실시다. P39 공식 실측과 독립 점수는 보류한다. 이후 검토 기록을 확보하면 최초 응답과 수정 이력을 분리해 보완한다. P40의 선행 단계는 P38이다.
- 전체 418개(신규 합성 8개), Z3 확장 3개, 저장 IR·512건 비교, 빌드·재빌드 대조 및 소켓 차단 키트 A10 통과. 비공개 ZIP을 별도 키트에서 Python -S로 재실행해 결과 파일 일치를 확인했다. 최종 CI는 PR 본문에서 확인한다.
- [PR #39 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53151174447)와 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53151388933) 성공. 병합 67499fc58986d5562013f285596117b4b47bf6a836259ab2973ea1769061446e. 공개 파일 5개 HTTP 200·재빌드 일치, 소켓 차단 A10, 실제 자료의 개발 결과 재현 일치. 공개 ZIP SHA-256 47274ade211dd5b60ac897001fbef9cab30788375896292667283a89112dea8e. 진단관 실측은 미실시다.

## P40

- 원격 main과 공개 버전 67499fc를 확인했다. 단일 모델에서 쓰던 IR 2.1~2.3을 원문 단위와 연결하는 묶음 0.4를 추가했다. typed.json, model.egl, case.json, source-map.jsonl을 입력으로 받는다. review·validate·replay·pack과 --trusted 원본 대조를 [검토 절차](../REVIEW.md)에 기록했다.
- 기준판의 0.2·0.3 묶음 각 1개와 egl-analysis-1 묶음 3개를 변경 후 재생했다. 새 0.4와 기존 세 단일 모델의 IR·실행·진단·반례 파일이 각각 일치했다. P39 공개 키트와 P40 코드로 기존 컴파일러 예제 14개를 실행해 상태·산출물 기반 runId 차이 0건을 확인했다.
- 비공개 P39 201쪽 청구항 인용 모델을 적용했다. 단일 인용 대상 두 경우, 무인용, 복수 인용의 출력이 모두 P39와 일치했다. 복수 인용은 S104에서 C3와 /rules/2를 거쳐 택일기재 의무까지 추적했다. 기존 개발 표본이며 독립 정확도 실측은 미실시다.
- 자체 검토에서 변조 시 manifest보다 실제 변경 파일을 먼저 표시하고 신뢰 입력 폴더 내부 포장을 거부하도록 수정했다. 단위·타입·위치 변경 및 입력 전체 재생성 시의 --trusted 대조를 시험했다. 입력 원본을 따로 보관하지 않으면 일관되게 교체한 일체의 파일을 진본과 구별할 수 없다.
- 날짜 예제의 지정 사건 마감일은 2024-03-04이며 날짜 전체 탐색은 partial이다. 0.4의 범위는 한 해석과 한 사건이다. IR 2.4~2.6의 원인 경로는 P41에서 다룬다.
- 전체 425개(신규 7개), Z3 확장 3개, 저장 IR과 512건 비교, 빌드·재빌드 대조 및 소켓 차단 A10 통과. 추출 키트에서 201쪽 네 묶음을 --trusted로 재생했다. 최종 CI는 PR 본문에서 확인한다.
- [PR #40 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53151999041) 및 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53152272352) 성공. 병합 afe22f9f70d51ea3fbbf0ca51fd21da0a1823e68ea58f6adbf40d21a53e718bc. 공개 5개 HTTP 200·재빌드 일치, 다운로드 키트 A10 통과. ZIP SHA-256 ebe686469e85ef4faafe673cfa520aabd4b353d7127e1e7e140056ec44cd76be.

## P41

- 공개 main afe22f9에서 분기했다. 번역 묶음 0.4에서 IR 2.4~2.6 지정 사건의 효과 → 규칙 → 예외 관계·조건 → 도출 절·입력 사실을 추적한다. 기존 실행기의 조건 평가를 공유한다. [재현 명령](../REVIEW.md)과 합성 예제 3종을 추가했다.
- 비공개 KR7 201쪽 S104의 두 인용 대상에 한정해 복수 인용 여부를 논리식과 그 부정으로 정의했다. D1·D2는 이 정의의 양방향이며 새 법적 요건이 아니다. P40 기존 묶음 네 건과 P41 네 건을 원본 대조 재생하고 적합성·발동·효과·충돌 출력을 비교해 차이 0건을 확인했다. 예외와 양태는 합성 시험이다. 독립 전문가 검토는 미실시다.
- 자체 검토에서 실제 행위와 사실의 원문 연결 일치를 강제하고 제약 밖 미평가, 도출 근거 부재·미상·상충을 구별했다. 같은 효과의 근거 변화, 재예외, 우선 근거 부재, 미상 예외, 대상별 충돌, 관계 포인터 변조 거부를 시험했다. 추적 경로는 최소 원인 증명이 아니다. P42에서 절차 모델을 다룬다.
- 전체 433개(신규 8개), 별도 Z3 확장 3개, 빌드·재빌드 비교, 소켓 차단 A10 통과. 추출 키트로 KR7 4개를 --trusted 재생했다. 최종 CI는 PR 본문을 참조한다.
- [PR #41 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53152819440) 및 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53156219883) 성공. 병합 87d5493e840cf06e4a5d88c0bb73a406322ba035f889cc0b3d1e7ab4723ed44d. 공개 5개 HTTP 200·재빌드 일치, 다운로드 키트 A10 통과. ZIP SHA-256 8316b84760341c5c27bacb3e41e1001d7f2780516be3de3555a6eeca220fe545.

## P42

- 공개 main 87d5493에서 분기했다. 번역 묶음 0.4에 IR 2.7 기록과 고정 사실 탐색을 연결했다. [재현 절차](../REVIEW.md)와 [적용 범위](../DIAGNOSTICS.md)를 확인한다. PRC-001은 명시한 선행 관계, PRC-003은 도달한 비종료 상태의 출구 차단에 한해 후보로 변경했다. 전체 59종 중 자동 3, 후보 12, 수동 40, 미지원 4다.
- 자체 검토에서 최초 종결 경로를 재생하고 처리한 사건과 거부된 전이 후보를 구별했다. 기존 단일 모델 형식은 유지한다. 참조 누락과 포인터 변경을 거부했다. 합성 사례에서 선행 누락·교착·정상 종결·깊이 한도, 조건 미상과 다른 출구가 있는 거부를 대조했다. 유한 순환은 무한 반복 증명이 아니다.
- 비공개 KR7 801쪽(인쇄 8301) P39 A03의 재통지 재량을 고정하고 가상 절차를 모델링했다. 최초통지와 재통지 기록은 COMPLETED, 최초통지만 있으면 OPEN, 재통지만 있으면 REJECTED, 깊이 3 탐색 NORMAL, 깊이 1은 NOT_FOUND_WITHIN_LIMIT다. 재통지완료는 이 발췌 모델의 종료점이다. 실제 사건 이력이나 독립 법률 검토가 아니다. P43은 개념·근거·개정 영향 연결 단계다.
- 전체 438개(신규 5개), 별도 Z3 확장 3개, 빌드·재빌드 및 소켓 차단 A10 통과. 추출 키트에서 비공개 5건을 --trusted 재생했다. complete 2건과 partial 3건이 재현됐다. 최종 CI는 PR 본문을 참조한다.
- [PR #42 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53156759319) 및 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53157011363) 성공. 병합 c702738acd7880cceab8e79fa0806af0d736d0959b9633a295ba0da034b09cb7. 공개 5개 HTTP 200·재빌드 일치, 다운로드 키트 A10 통과. ZIP SHA-256 fceaa4e7efa138beab59b6cd9465a914dc0dbeacc2e05e10e376eaabded2264e.

## P43

- 공개 main c702738에서 분기했다. [묶음 0.4의 선택 입력](../REVIEW.md) context.json에 판본·해석·사건·모델·대응표를 연결했다. 세 보조 검사를 기존 엔진으로 재계산하고 context-review.json 및 보고서에 진단별 직접 인용과 참고 인용, 반례별 판본 선택 사유를 구분한다.
- 자체 검토에서 양태의 방향·대상·시점이 등록 자료에 없을 때 CHECK_MODAL_CONTEXT를 남기고 보류하도록 수정했다. 미확정 판본, 동명 용어·미승인 동의어, 이동·삭제 조문, 시행 전후·경과규정, 출처 누락, 다른 모델과 저장 결과 혼입을 합성 자료로 시험했다.
- 비공개 P42의 KR7 801쪽 재통지 모델 3건에 개념 2개와 지침 인용 2건을 연결했다. 정상 종결·순서 거부·깊이 한도 각각의 IR·실행·진단·반례 파일은 P42와 일치했다. 인용은 전문가 미확인이라 전부 partial이다. 구판 및 법령 효력 실측은 미실시다. 다음 P44는 대형 모델의 검증 범위 확대다.
- 전체 448개(신규 10개), Z3 확장 3개, 빌드·재빌드 일치 및 소켓 차단 A10 통과. 추출 키트에서 KR7 3건과 합성 1건을 --trusted 재생했다. 최종 CI는 PR 본문 참조.
- [PR #43 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53205769768) 및 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53208911705) 성공. 병합 68491fe900b8fd71887898904e56b74539e17b77459cfdfc63cdfe94aed180fc. 공개 5개 HTTP 200·재빌드 일치, 다운로드 키트 A10 통과. ZIP SHA-256 11110bff38b4bb3703dc445f34d680757b610c6fdf1b2a0596d34746a9ec7255.

## P44

- 공개 main 68491fe에서 분기했다. [질문별 검증](../SOLVER.md)에서 --strategy auto로 대표값 전수·독립 분할·선택 Z3·보류 경로를 기록한다. 기존 Z3 전용 기본값은 유지했다. 기존 domain_scaling의 연결 성분과 표준 실행기·검증기 프로세스를 재사용했다.
- P39의 비공개 KR7 A02·A03·A05 해석 A를 합친 17개 논리 사실 모델은 기존 전수 한도 14개를 넘었다. N3 질문은 131,072개 전체 조합에서 관련 5개 사실의 32개 조합으로 줄었다. 여섯 규칙 동시 발동은 분할 상한 536개 중 530개를 방문했다. 9개 질문에서 분할과 Z3 판정이 모두 SAT로 일치했고 원본에서 재생했다. 임의 결합한 개발 표본이며 실제 사건과 전권 검증은 미실시다.
- 자체 검토에서 질문과 분리된 제약도 검사하고 재생 시 모든 제약이 참인지 확인했다. 결합 제약, 빈 배경, 시간 초과, 검증기 부재, 미확정 도출과 재예외를 대조했다. 시드 4401 독립 열거 128건(SAT 34, UNSAT 61, OUTSIDE 33)에서 full·partition·auto 모두 차이 0건, SAT 102회 재생 실패 0건이다. 날짜·집합·절차 등 지원 밖 질문은 보류한다.
- 전체 453개(신규 5개), Z3 확장 4개(신규 자동 전환 포함), 빌드·재빌드 대조, 소켓 차단 A10 통과. 추출 키트의 N3 출력도 작업 트리와 일치했다. 최종 CI는 PR 본문 참조. 승인 후 배포를 확인하고 P45에서 구간별 중단·재개를 다룬다.
- [PR #44 CI](https://github.com/teamprotofelix/caipex-logica/actions/runs/53209484832) 및 [main 검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53245218276) 성공. 병합 ba0f500a530eebc75fba88ed13e19a8ad577441e9968b6d9d425b544e0bde8c2. 공개 5개 HTTP 200·재빌드 일치, 다운로드 키트 A10 통과. ZIP SHA-256 de8b2fd9e99c428b323f1d518fd0b29f5910c4c77d4d0c68c853c66598a9275e.

## P45

- 공개 main ba0f500에서 분기했다. [확장 구간 처리](../BATCHING.md)는 --typed로 묶음 0.4를 처리하고 EGL 0.1 --batch와 분리한다. 원문·사전·참조·범위·진단·반례·미실행 수를 집계한다. 별도 보관한 integrity가 없거나 엔진이 달라지면 이전 구간을 재실행한다. 구간 간 논리 통합과 전권 검증은 미실시다.
- 합성 112구간을 추출 키트에서 1·56·111구간 뒤에 중단하고 재개했다. 세 진행표 모두 일괄 실행과 바이트 일치(진단 112, 반례 112, 미실행 0). 자체 검토 중 참조 수정이 이전 진행표에도 반영되는 객체 공유 문제를 수정했다. B112→S001 참조 삭제, 전이적 영향, 사전 불일치, 미등록 형식 혼합과 진행표 변경도 대조했다.
- 비공개 KR7 원문 해시를 확인하고 201쪽 B026의 P41 복수 인용 사건부터 시작해 추출 키트에서 801쪽 B105의 P43 재통지 사건을 추가했다. 일괄 결과와 바이트 일치. 발췌 12단위 중 제외 3개, B105 인용 검토 대기, 미실행 110구간이다. 독립 전권 목록 미제공으로 누락 수는 미확정이다. 다음은 P46 사용자용 통합 진단보고서다.
- 전체 458개(신규 5개), 별도 Z3 확장 4개, 빌드·재빌드 대조, 소켓 차단 A10 통과. 최종 CI는 PR 본문 참조.
- [PR #45 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53245804671) 후 승인 병합. main 4d84e966241ffac5cd4703a2146a021f597ed3147658eef3fb6aabe6b21f0122 [검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53247127531) 성공. logica.moip.ai.kr 공개 파일 5개 HTTP 200, 로컬 빌드와 일치, 재빌드 MATCH, 공개 ZIP SHA-256 c05a074f4c9c98ae268553b9bdefe2e0f77b5897e5b29d6ea77f1d5e2f0c5862, 추출 A10 통과.

## P46

- main 4d84e96에서 분기했다. review --delivery로 묶음 0.4의 진단 ID, 인용과 코드 위치, 사건별 재생 결과, 번역 및 원문 검토 질문을 연결한다. --candidate는 가상 수정안을 재컴파일하고 동일 입력을 대조한다. 기존 보조 검토는 원본에만 귀속한다.
- 자체 검토 중 중복 제목과 시험의 절대 경로 사용을 수정했다. 가상 context에서 예외 추가 시 진단 1→0, 보류 유지. 후보를 법적 결론으로 채택하지 않았다. 보고서·JSON·반례·수정안 변조, 빈 인용과 판본 변경을 검사했다.
- KR7 원본 해시 일치 확인 후 기존 801쪽 비공개 발췌에서 재통지만 기록한 가상 사건 1건(REJECTED), 순서대로 기록한 사건 0건. 양쪽 모두 인용 검토 대기로 partial. review·신뢰 입력 replay·pack의 실행 ID가 사건별로 일치했다. PDF 재판독과 전권 검증은 미실시다. 승인 병합과 공개본 확인 후 P47에서 발췌 및 인접 구간부터 측정한다.
- 전체 464개(신규 6개), Z3 확장 4개, 빌드·재빌드 대조, 추출 키트 소켓 차단 A10과 가상 수정안 ZIP 재생 통과. 최종 CI는 PR 본문 참조.
- [PR #46 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53247622442)와 승인 병합 후 main f888250cbac0adf325e0d9fe3a8ef3d199460598bb9edd8475955c9b62cf6a33 [검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53248517206) 성공. 공개 5개 파일 HTTP 200, 바이트 일치, 재빌드 MATCH, 공개 키트 SHA-256 dc0f5c98b643c028650606eba80d7e23550f89a2496d82c413a7fab92c13018d, 추출 A10 통과.

## P47

- main f888250에서 분기했다. P36 원본 및 발췌 대장을 재확인하고 P39 네 범위와 인접 발췌를 실행했다. 기존 구간 처리와 실행 대상 대조, 854쪽·112구간 배정 확인. 부분 실측이며 실측 수치·인용·사건은 비공개로 보관했다.
- 자체 검토에서 S번호와 위치가 같은 인용 변경 및 보류 단위 재연결을 거부하도록 보강했다. 탐색 한도에 걸린 질문은 별도 깊이 대조로 재실행했다. 보조 검토와 독립 판단은 남아 있다.
- 이어서 같은 작업공간의 private/p47 계획과 입력, private/p47kit/measurement.json을 확인한다. 첫 미실행 구간부터 독립 원문 목록과 예상 사건을 확보해 새 경로에서 재측정한다. 비공개 자료가 없으면 재실행 미확인으로 둔다. 승인 병합과 공개 배포 확인 후 P48에서 독립 평가 증거를 점검한다.
- 전체 472개(신규 8개), Z3 확장 4개, 빌드·재빌드 MATCH, 추출 키트 소켓 차단 A10 통과. 추출 키트에서 비공개 PDF를 사용한 부분 실측과 모델 재생 확인. CI 링크는 PR 본문 참조.
- [PR #47 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53284376414) 후 승인 병합. main c4f1b0ac29cc2f3c254dc12d824b8ab5e5d678691838926e6bd53f39632dcde9 [검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53285107477) 성공. 공개 파일 5개 HTTP 200, 로컬 빌드 일치, 재빌드 MATCH. ZIP SHA-256 02c6b0a025e38f146df0e2c02a7f8a947753b8cfd313b602a1cb1f75d02ed8bb. 추출 A10 통과.

## P48

- main c4f1b0a에서 분기했다. private/p48/site와 evidence에 배포 파일 및 A10 기록을 고정했다. 기존 P33 score와 새 audit의 최초 응답 판정 및 A10이 일치한다. 두 종료값은 3이다. [실측 기록](../BENCHMARK.md)과 [재현 절차](../ACCEPTANCE.md)를 참조한다.
- 자체 검토에서 여러 실행을 이어 붙인 A10 로그와 행 간 역할 교차를 거부하도록 보강했다. 독립 진단관·시험자·재생자의 원자료가 없어 최초 대화 39행과 그 안의 A11 세 경로는 미실시다. 개발용 입력을 독립 증거로 재사용하지 않았다. 정식 공개 차단 유지.
- 승인 병합 후 새 배포본을 별도로 확인한다. P49는 P39·P47·P48의 결함 후보를 검토해 재현 가능한 결함만 수정한다. 증거가 없는 독립 재시험은 미실시로 두고 새 판본에 이전 점수를 승계하지 않는다.
- 전체 477개(신규 5개), Z3 확장 4개, 빌드·재빌드 MATCH 및 추출 키트 A10 통과. 비공개 보관본을 새 폴더에서 재점검해 판정표 바이트 일치 확인. 최종 CI는 PR 본문 참조.
- [PR #48 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53285573747) 후 main 9719ba33e8bdbb7b929b9e3a1ca0f09d5c190dbfce887a3392145451e89babbd에 병합했다. [검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53287790099) 성공. 공개 5개 파일 HTTP 200과 바이트 일치, 재빌드 MATCH. ZIP SHA-256 7e15df9a8bb9d77c74750096fa0e3e7ff157e35beaa89109258365df9b6a2258. private/live48에서 새 A10 통과, audit 결과 39행 미실시 및 BLOCKED.

## P49

- main 9719ba3에서 분기했다. [합성 반례와 재현 명령](../BENCHMARK.md)을 기록했다. P39 제외 단위와 신규 표본 누락을 검사하고 P47 집계 시 재생 실패의 연결과 일치 판정을 제거했다. 확인 불가 단위는 별도 집계하고 계획 총수와 대조한다.
- 기존 비공개 표본을 private/p49kit에 재실행했다. 원본과 별도 보관하며 개발자가 확인한 자료를 독립 표본으로 사용하지 않는다. 보류 조건과 모델 해석 차이는 현 상태를 유지한다. 독립 재시험은 미실시다.
- 승인 병합 후 새 배포판의 A10과 인수 증거를 다시 확인하고 P50 공개 가능성 재판정을 진행한다. 미실시 상태에서 정식 공개와 1.0 태그 발행은 차단한다.
- 전체 483개(신규 6개), Z3 확장 4개, 빌드·재빌드 MATCH, 추출 키트 A10 통과. 이전 공개 키트와 수정 키트에서 같은 시험 14개를 실행해 실패 4→0 확인. 별도 사본의 규칙 역참조 및 제외 원문 연결 오류도 차단했다. CI는 PR 본문 참조.
- [PR #49 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53288286100) 후 승인 병합. main 28c93b90e7e826f754a98333459b03c2810e0699fd779262b9f22ba0f29adbdd의 [검사·배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53289347696) 성공. 공개 파일 5개 HTTP 200, 바이트 일치 및 재빌드 MATCH. 공개 ZIP SHA-256 e446016ead449309fba87fff96c10e0acb0fb7a0b06fe9dea5b8f8f83d99ee2a. 공개 ZIP 추출 A10 통과.

## P50

- main 28c93b9에서 분기했다. [판정표](P50/readiness.json)와 [증거 재검사 절차](../CANDIDATE.md)를 기록했다. 공개 파일 백업을 새 폴더에 복원해 재빌드 대조 및 별도 A10 통과. 실제 Pages 롤백은 미실시다.
- private/live49에 같은 배포본의 main CI, 공개 파일, P48 평가 증거, 복원 기록과 P49 실측을 분리 보관했다. 배포 키트로 재실행한 비공개 발췌 산출물이 기존과 일치했다. 전권 실측은 부분이며 독립 대화 39행 미실시, 중대 결함 검토·전문가 확인·정식 공개 승인 대기다. 공개 차단 및 후보판 유지. 새 판본에는 이 점수를 승계하지 않는다.
- 자체 검토에서 배포 명세 해시, CI 대상 커밋과 배포 작업, 실측 파일 변경, 전권 완료 주장 및 다른 판본의 복구 로그를 대조했다. P50은 공개 여부 재판정 단계다. 사용자 승인 후 병합과 새 배포를 검증하고 다음 세션에 새 증거를 인계한다. 미실행 구간의 원문 목록 확정과 독립 진단관의 비공개 신규 표본 준비가 남았다. 1.0 태그는 별도 승인 대상이다.
- 전체 490개(신규 7개), 저장 IR·notice 512건 대조, Z3 확장 4개, 빌드·재빌드 MATCH와 추출 키트 A10 통과. 비공개 보관 ZIP에서 판정표 재현 일치. CI는 PR 본문 참조.
- [PR #50 검사](https://github.com/teamprotofelix/caipex-logica/actions/runs/53289882493) 후 main 21fc1643e30417ebbeaea1d0bb12de9bb4ed7d040441dd63553d5422eb601428로 승인 병합했다. [main 검사 및 배포](https://github.com/teamprotofelix/caipex-logica/actions/runs/53291604954) 성공. 공개 파일 5개 HTTP 200 및 재빌드 MATCH. ZIP SHA-256 e5755d778ece7ab15cf4f0b2f433c8e3de47bc03bcf35fd3c2396660c35d4ee1. 새 키트와 백업 복원본에서 A10 각각 통과했다. Pages 롤백은 미실시다.
- private/live50의 동일 배포 키트로 KR7 부분 실측과 [공개 판정](P50/main-readiness.json)을 재실행했다. 독립 대화 39행 미실시, 중대 결함·전문가 검토 및 공개 승인 대기로 BLOCKED다. [병합 전 대상](P50/readiness.json)의 증거는 보존했다.

## P51–P72 후속 계획

- [개발계획서](CAIPEX_LOGICA_P51-P72.md)와 [단계별 관리표](CAIPEX_LOGICA_P51-P72.csv)를 feat/source-inventory에 준비했다. 계획 수립 시 기준판 자동시험 490개, Z3 4개, 빌드 및 공개 파일 대조를 확인했다.

## P51 · 원문 목록 고정과 대조

- feat/source-inventory에서 freeze/check, 스키마, 합성 정상·누락 예제, 오프라인 키트와 한국어 EGL 안내서를 추가했다. 기존 P32 시험을 유지하고 tests/test_source_inventory.py에 회귀시험을 분리했다.
- 자동시험 499개와 Z3 4개, 빌드·사이트 검증, 소켓 차단 A10 통과. 합성 3단위 중 연결 2·제외 1, S01 삭제 시 누락 1. 자체 검토에서 해석명 단독 연결과 내보낸 구간 목록 변경을 거부하도록 했다.
- KR7 전권 대장의 854쪽과 112구간 배정 대조. B001 1–8쪽, 목차 17쪽, B007 47쪽과 B048 368쪽의 일부를 비공개 초안으로 실행했다. 368쪽 표 재판독 보류, 독립 검토 미실시로 종료 3, 전권 누락 수 미확정. 실제 인수·정식판 판정은 보류한다.
- c0398fb 병합. [main Actions](https://github.com/teamprotofelix/caipex-logica/actions/runs/53293974658) 성공, 공개 5개 일치, 공개 및 로컬 복원 키트 A10 통과. 정식판 보류.

## P52 · 표·도식·각주 판독

- 행 머리글과 병합 범위 검사, 판독본 SHA-256 대조, 연결된 미판독 근거의 규칙 차단을 구현했다. 합성 examples/layout 11단위와 키트 재현 명령은 templates/translation.md에 있다.
- KR7 368쪽 표와 391쪽 도식의 이미지를 다시 확인했다. P37 전사를 보완한 33단위(47–48쪽 연결 포함)를 단독 검토한 뒤 기준 사본을 고정했다. 셀 삭제, 화살표 반전, 주석 삭제, 다음 쪽 연결 삭제를 두 작업 사본에 동시에 적용해 모두 해당 ID와 종료 2를 확인했다.
- 등록 범위는 partial(3)이다. 점선·심판·소송 경로와 독립 판독, 의미 검토는 미실시다. PDF와 실제 전사는 비공개로 유지한다.
- 자동시험 508개, Z3 4개, 빌드와 사이트 검증 및 네트워크 차단 A10 통과. 최종 CI·병합·배포는 PR #52 본문과 Actions에서 확인하고 다음 P53 기록에 반영한다.
