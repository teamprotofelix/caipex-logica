# LOGICA 분석 산출물 0.2

[가상 사건 묶음의 보고서](../tests/fixtures/contract/LOGICA_SYNTHETIC_CONFLICT_all/report.md)와
[JSON Schema 2020-12](../schema/bundle.schema.json)가 기준이다. P01은 이 예제의 계약과 회귀시험을 제공한다.
[P05 통합 실행 절차](REVIEW.md)는 준비된 번역 파일에서 진단보고서와 검증 묶음을 만든다.

## 저장과 버전

비공개 작업 폴더에 `LOGICA_<edition>_<scope>/`를 만들고 부분 처리 시 이름에
`_PARTIAL`을 붙인다. ZIP은 폴더와 같은 이름을 사용하고 report.md와 대표 EGL도 따로 제공한다.
UTF-8과 NFC를 사용하되 인용문은 원문 그대로 둔다. 해시는 파일 바이트의 SHA-256 소문자 64자리다.
원본이 없으면 sha256은 null이고 hashReason에 이유를 쓴다. 날짜는 YYYY-MM-DD이며 알 수 없으면 null이다.
commit은 실행한 도구의 Git 객체 ID(40 또는 64자리)다. 실행 도구를 확인할 수 없을 때는
commit을 null로 두고 사유를 commitReason에 기록한다.

formatVersion 0.2는 묶음 버전이다. EGL과 [IR](../schema/ir.schema.json)은 0.1을 유지한다.
필수 필드나 의미가 바뀌면 묶음 버전을 올리고 읽기 방식과 이전 예제의 이행 시험을 함께 제공한다.
sourceId는 원본, runId는 실행을 식별한다. 문장 S번호는 같은 원본 안에서, 나머지 ID는
묶음 내 종류별로 유일하다. 동일 규칙은 개정 간 안정 ID를 보존하고 내용이 달라지면
새 개정 ID를 발급한다(예를 들어 R1의 두 번째 판은 R1_v2). 해석별로 다른 규칙에는 별도 ID를 쓴다.

## 파일 간 연결

스키마 루트는 아래 JSON 파일에서 확장자를 뺀 키를 사용한다. source-map은 sourceMap으로 읽는다.
JSONL은 한 줄에 객체 하나를 넣고 순서대로 배열로 읽는다. 빈 JSONL은 0바이트, 빈 배열은 []로 유지한다.
EGL, IR, 보고서는 별도로 검사한다. 개별 레코드 구조는 스키마의 $defs를 참조한다.

| 경로 | 기록과 대조 방법 |
|---|---|
| manifest.json | 요청 물리 쪽 양끝을 포함한다. files에는 자신을 제외한 모든 상대 경로와 해시를 넣고 누락 경로별 사유는 missing에 쓴다. irOrigin은 parser, draft, unavailable 중 하나다. |
| source-map.jsonl | 실제 PDF 쪽은 1부터 pageCount까지다. 인쇄 쪽, 항목, 위치와 최소 인용을 남긴다. 각 단위에 규칙 목록 또는 제외 이유 하나를 둔다. |
| facts.json | factId와 EGL 이름을 연결하고 정의, 주체, 대상, 단위, 사건, 시점과 근거 단위를 보존한다. 미상은 그대로 유지한다. |
| models/&lt;해석&gt;/&lt;모듈&gt;.egl | 실행 기준이다. source의 S번호 집합과 대응표의 역참조가 일치해야 한다. |
| ir/&lt;해석&gt;/&lt;모듈&gt;.json | EGL에서 다시 만든 IR과 구조적으로 대조한다. 초안 차이는 보고서에 적는다. |
| checks.json | model은 해석/모듈이다. requiredWhen은 판단 의무 조건식이며 null은 미지정이다. 식이 있으면 allowedModes가 필수다. observe마다 범위/주체/행위를 지정한다. 제약 출처와 구별한다. compare는 두 모델 또는 null이다. [검사 의미](EGL.md)를 참조한다. |
| diagnostics.json | 질문, 해석, 원문, 규칙과 증거를 연결한다. 원문·번역·모델 중 어느 층의 주장인지 밝힌다. |
| witnesses.jsonl | 입력, 제약, 발동·제외 규칙, 전후 출력, 사건 설명과 재현 명령을 기록한다. 비교하지 않은 after는 null이다. 명령은 자료로 읽고 자동 실행하지 않는다. |
| report.md | 범위, 형식화 비율, 질문과 발견 수, 근거 위치 및 ID, 반례, 개선 가설과 재검사, 미검증 사항을 쓴다. |
| progress.json | done, partial, blocked, pending 구간과 문장 상태, 연결 문맥, 미해결 참조, 다음 작업 및 사전 버전을 기록한다. 새 변환은 [원문 목록](TRANSLATION.md)을 inventory에 넣는다. |
| translation-audit.json | progress.json에 translationChecks가 있으면 필수다. 독립 해석, 실제 규칙, 허용 사건 수, 첫 차이와 가상 변이, 미지정 목록을 기록한다. [번역 검토](TRANSLATION.md)를 참조한다. |
| run.json | 질문마다 실행 상태와 명령, 종료값, 시도·허용·제외 수, 한계와 중단 이유, 수작업 여부, 발견 수를 기록한다. |

complete는 요청 범위 처리가 끝났다는 뜻이다. 일부만 처리했으면 partial, 진행할 수 없으면 blocked다.
검사별 NOT_RUN은 실행하지 않아 명령·종료값·발견 수가 null이고 중단 이유가 있다.
ENUMERATED는 허용 사건을 열거한 경우이며 성공한 검사에서 발견이 없으면 findingCount는 0이다.
FAILED와 UNKNOWN은 이유를 쓰고 발견 수는 null로 둔다. MANUAL은 수작업이다.
검증 주장은 PROVEN(전제와 증명 필요), COUNTEREXAMPLE(반례 ID 필수), UNKNOWN, NOT_FORMALIZED로 구분한다.
해석 상태는 UNASSESSED, SUSPECTED, AMBIGUOUS다. 전문가 확인은 UNCONFIRMED로 시작하며
실제 확인 근거가 있을 때만 EXPERT_CONFIRMED로 바꾼다.

### 독립 탐색의 실행 기록

선택 필드 strategy가 independent인 질문은 compare가 null이어야 한다. run.json의 해당 질문에서 attempted·allowed·excluded는 전체 모델로 환산한 조합·허용·제외 수다. 전체 수를 결정할 수 없으면 0으로 두고 stopReason을 확인한다. 큰 수는 임의 정밀도 정수로 읽는다.

domain의 totalFacts, questionFacts, questionRules는 전체 사실 수와 질문 범위다. visited는 제약 탈락을 포함해 실제 순회한 부분 할당 수다. components에는 질문 밖 제약 집합과 허용 수가 담긴다. localAllowed에 배경 배수 multiplier를 곱하면 전체 허용 수가 된다. replayed는 전체 모델에서 확인한 공백·충돌 첫 반례 수다. 독립 탐색은 전체 출력 열을 만들지 않으므로 activationSha256을 사용하지 않는다. 대신 domain.traceSha256으로 모델·질문 조건과 검사한 범위별 허용 입력·출력 기록을 대조한다. 중단 지점에 따라 미계산 필드는 생략한다.

## 재현

Python 3.10 이상에서 시험용 jsonschema(MIT)가 없으면 가상환경에 설치한다.
기존 EGL CLI와 정적 빌드는 이 패키지 없이도 실행된다.

```sh
python3 -m pip install -r schema/requirements-test.txt
python3 -m unittest discover -s tests -p test_contract.py -v
```

[거부 입력](../tests/fixtures/contract/invalid.json)은 이름, 메모리 내 경로, 대체값(null이면 필드 삭제),
기대 오류 순서다. 파일 해시를 제외한 사례는 디코딩된 값만 바꿔 해당 오류 자체를 확인한다.
단일 가상 모듈에서 위치·역참조·해시·실행 결과를 대조한다. 자연어 해석 정확성은 별도 검토 대상이다.

## P23 추가 형식

[이관 절차](MIGRATION.md)를 따른다. 기존 formatVersion 0.2 묶음의 입력과 재생 계약은 유지한다.

- formatVersion 0.3은 EGL 0.2 논리 모델과 IR v2를 사용한다. 기존 번역 묶음의 필수 파일에 locations.json을 더한다. 모델 경로별 sourceSha256, irSha256, entries에서 진단의 규칙 ID를 선언·근거 위치와 연결한다. 도구 판본은 LOGICA 0.2 P23이다.
- egl-analysis-1은 단일 EGL 0.2 모델용이다. 필수 파일은 model.egl, ir.json, run.json, diagnostics.json, witnesses.jsonl, report.md, manifest.json이다. 지정 입력이 있으면 case.json을 포함한다. run.json의 locations에 위치와 해시를 둔다. manifest.json에는 도구·언어·IR 판본과 처리 상태, 파일 해시, 정규 파일 해시 목록의 SHA-256인 runId를 기록한다. validate와 replay 모두 전체 산출물을 재생성해 비교한다.

- IR 2.7의 egl-analysis-1 묶음에는 [절차 입력](PROCEDURE.md) case.json이 필수다. run.json에 전이 이력·상태·별도 규칙 판정, diagnostics.json에 진행 중단·충돌 후보·도달 불가 등 관찰 결과를 담는다. 자동 반례 탐색을 하지 않아 witnesses.jsonl은 비어 있다.

- P27의 [경로 탐색](TEMPORAL.md)은 IR 2.7과 egl-analysis-1을 사용한다. case.json의 temporal에 검사 범위를 지정하며 witnesses.jsonl의 input은 P26 사건 기록으로 재생할 수 있다.

- review --evidence는 [P28 근거 파일](EVIDENCE.md) evidence.json과 manifest.json의 evidenceVersion을 추가한다. 원본 반례의 입력과 기존 묶음의 기본 형식을 유지한다.
