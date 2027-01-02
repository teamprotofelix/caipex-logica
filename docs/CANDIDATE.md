# LOGICA 0.2 후보판 사용과 공개 판정

**공개 판정은 후보판 유지다.** 독립 인수 39행은 미실시이며 전문가 검토와 정식 공개 승인도 남아 있다. 1.0 태그는 발행하지 않는다. 사용자는 원문 위치와 판본을 확인하고 판단 후보를 전문가에게 검토받는다.

## 입력과 호환성

도구 버전, EGL 첫 줄의 언어 버전, 컴파일된 IR의 버전, manifest.json의 formatVersion을 각각 확인한다. EGL 파일 첫 줄에서 언어 버전 뒤의 이름은 심사기준의 판본이다.

| 입력과 기능 | IR | 실행 예제 |
|---|---|---|
| [EGL 0.1](EGL.md) 이진 논리와 기존 번역 폴더 | 0.1 | [재통지](../examples/notice.egl) |
| [EGL 0.2 실험판](EGL_02.md) 논리 규칙과 원문 위치 | 2 | [접수](../examples/compiler/receipt.egl) |
| 정수·열거형·객체 필드 | 2.1 | [청구항](../examples/compiler/claims.egl) |
| 집합과 수량 조건 | 2.2 | [청구항 집합](../examples/compiler/sets.egl) |
| 날짜·달력·기간 계산 | 2.3 | [제출기한](../examples/compiler/deadlines.egl) |
| 도출 사실과 실제 행위 | 2.4 | [심사대상](../examples/compiler/derived.egl) |
| 원칙·예외·재예외 | 2.5 | [공개 예외](../examples/compiler/exceptions.egl) |
| 양태 관계와 부작위 | 2.6 | [제출 의무](../examples/compiler/modalities.egl) |
| [절차](PROCEDURE.md)와 [유한 경로 탐색](TEMPORAL.md) | 2.7 | [통지 절차](../examples/compiler/procedure.egl) |

번역 폴더는 EGL 0.1에 묶음 0.2, EGL 0.2의 논리 부분집합에 묶음 0.3을 쓴다. IR 2.1~2.7 모델에 원문 대응표와 지정 사건이 있으면 [번역 묶음 0.4](REVIEW.md)를 쓴다. 확장 선언이 있는 단일 0.2 모델은 egl-analysis-1을 사용한다. 단일 모델 실행으로 PDF 전체의 번역 대응을 검증할 수 없다. [구간별 검사](BATCHING.md)는 EGL 0.1 통합과 EGL 0.2 묶음 0.4의 구간별 집계를 별도로 지원한다.

## 처음 실행하기

ZIP을 새 폴더에 풀고 Python 3.10 이상으로 실행한다. 다음 예제는 접수하고 철회하지 않은 사건에서 기록 의무가 발동하는지 확인한다. 입력과 결과는 비공개 폴더에 둔다.

~~~sh
python3 -S tools/egl.py examples/compiler/receipt.egl --verify-ir examples/compiler/receipt.ir.json
python3 -S tools/egl.py examples/compiler/receipt.egl --facts '{"접수":true,"철회":false}'
python3 -S tools/logica.py review --evidence --input tests/fixtures/review/basic --out private/demo34
python3 -S tools/logica.py replay --bundle private/demo34
~~~

첫 명령의 MATCH, 둘째 명령의 activation.R1과 근거 S번호를 확인한다. 마지막 두 명령은 별도 가상 번역 폴더의 report.md와 반례를 재생한다. 새 출력 경로를 사용한다. [이관 절차](MIGRATION.md)에 따라 원본을 보존하고 이진 논리 모델의 허용 사건·판단·근거가 일치할 때만 전환한다. 기존 묶음의 버전 문자열을 직접 수정하지 않는다.

## 무엇을 검사할 수 있나

[진단 카탈로그](DIAGNOSTICS.md) 59종은 자동 3종, 검토 후보 12종, 수동 40종, 미지원 4종이다. 아래 추가 검사는 별도 입력을 사용하며 59종에 중복 가산하지 않는다.

- [반례 근거](EVIDENCE.md)는 축소 전후의 조건과 발동 경로를 추적한다. 최소성이 증명된 범위만 표시한다.
- [개념](CONCEPTS.md)과 [법적 근거](AUTHORITIES.md)는 등록한 관계 및 인용을 검사한다. 동의어 승인과 법적 판단은 전문가가 확인한다.
- [개정 영향](REVISION.md)은 적용판과 두 판본의 가상 판단 차이를 구분한다. 기한·절차의 미확정, 유한 탐색의 한도와 미실행 구간을 공개한다.
- [선택적 검증기](SOLVER.md)는 별도 환경이 필요하다. 표준 키트에서 미설치 상태는 NOT_RUN이다.

## 공개 근거와 복구

### P50 재판정 · 0.2 후보판 유지

[PR #49 병합 커밋](https://github.com/teamprotofelix/caipex-logica/commit/28c93b90e7e826f754a98333459b03c2810e0699fd779262b9f22ba0f29adbdd)을 대상으로 판정했다. [기계 판정표](https://github.com/teamprotofelix/caipex-logica/blob/main/docs/plan/P50/readiness.json)의 BLOCKED는 1.0 정식 공개에 적용된다. 이후 배포에는 새 증거가 필요하다.

| 관문 | 확인 결과 | 다음 조치 |
|---|---|---|
| 기술 검증 | [main 검사와 Pages](https://github.com/teamprotofelix/caipex-logica/actions/runs/53289347696)의 verify·solver·deploy 통과. 공개 파일 5개 일치, ZIP의 A10 통과 | 배포 커밋이 바뀌면 재빌드와 A10을 반복한다. |
| 복구 | 보관한 파일 5개를 새 경로로 복원해 재빌드와 대조하고 다시 추출한 키트의 A10 통과 | 실제 Pages 롤백은 미실시다. 장애 시 아래 절차를 따른다. |
| KR7 | 공개 키트로 비공개 발췌 재실행. 전권 실측은 부분 처리다. | 독립 원문 목록을 확정하고 미실행 구간, 판독 보류와 한도에 걸린 검사를 처리한다. |
| 독립 인수 | URL·TXT·ZIP 각 13행 미실시. A11 품질과 독립 재생률 미산출 | [평가 절차](https://github.com/teamprotofelix/caipex-logica/blob/main/docs/ACCEPTANCE.md)에 따라 개발자가 보지 않은 100단위와 300사건을 봉인하고 세 경로를 분리 실행한다. |
| 중대 결함과 전문가 검토 | 미설명 판단 차이, 근거 없는 규칙, 누락 은폐, 양태 역전, 재생 실패 및 자료 유출이 모두 0인지 미확인 | 전문가가 원문과 해석 차이, 반례, 공개 파일을 대조하고 결함 수정 후 새 표본으로 독립 재시험한다. |
| 공개 승인 | 미승인 | 필수 증거가 모두 충족된 뒤 정식 공개 및 태그 발행 승인을 별도로 받는다. |

#### 증거 재검사

저장소에서 아래 명령을 실행한다. 평가 폴더는 같은 배포의 site, [P48 원본 평가 폴더](https://github.com/teamprotofelix/caipex-logica/blob/main/docs/ACCEPTANCE.md) evidence, main Actions 실행 정보 ci.json, 복원본 restored와 restore.log, 실측 기록 field/measurement.json 및 field.json을 사용한다. 보관본의 고정값은 다음과 같다.

~~~sh
python3 tools/build.py --readiness private/live49 --revision 28c93b90e7e826f754a98333459b03c2810e0699fd779262b9f22ba0f29adbdd --release-sha256 15c55516641f85f1252c03a09f64f8fe8e45b884661d008a0f81c15893268029
~~~

ci.json에는 headSha, headBranch, event, databaseId, conclusion과 각 작업의 name·conclusion을 담은 jobs가 필요하다. field.json은 작업자가 실행 시 고정한 commit, kitSha256, measurementSha256을 담는다. 배포 명세 해시는 신뢰한 체크아웃의 재빌드로 먼저 확인한다. 복원 시험은 새 폴더에 보관본을 복사하고 ZIP을 다시 추출해 A10을 실행한다. 로그 내용이 같을 수 있어 실행 경위도 별도로 보관한다.

종료 2는 증거 오류, 3은 정식 공개 보류다. 도구는 기존 평가를 다시 계산하고 파일 일치 여부를 확인한다. 제출자의 신원과 기록의 진위는 담당자가 독립 보관한 원본과 대조한다. 현 실측기는 PARTIAL만 지원하고 전문가·중대 결함·공개 승인 관문은 수동 검토 대기로 고정한다. 임의의 완료 표시로 승격할 수 없다. 공개 판정표에는 개별 사건과 비공개 실측 수치를 싣지 않는다.

#### 배포 대조와 장애 대응

배포 담당자는 신뢰한 저장소에서 배포 커밋을 체크아웃하고 새 폴더에 공개 파일만 저장한다. 같은 빌드 환경에서 아래 명령으로 대조한다. ZIP 압축 환경이 다르면 바이트가 달라질 수 있으므로 불일치 시 환경과 내부 해시를 함께 확인한다.

~~~sh
mkdir -p private/site-check
for file in index.html CHATGPT.md LOGICA.txt LOGICA-kit.zip release.json; do
  curl -fsSL "https://logica.moip.ai.kr/$file" -o "private/site-check/$file" || exit 1
done
python3 tools/build.py --verify-site private/site-check
~~~

검증 실패 시 새 배포본 사용을 중단하고 이전에 검증한 커밋의 키트와 release.json을 함께 보존한다. 변경을 되돌리는 별도 PR에서 전체 시험과 A10을 다시 실행한다. 승인 후 병합해 Pages를 다시 배포하고 새 커밋으로 다섯 파일을 대조한다. 장애 원인과 복구 커밋, 확인한 해시를 개발 기록에 남긴다. 빌드 성공만으로 정식판으로 전환하지 않는다.
