# CAIPEX LOGICA

한국어 심사기준을 EGL로 변환하고 같은 사건에서 조건·예외를 바꾸어 판단과 근거의 변화를 검토합니다. **도구 0.2 후보판 · EGL 0.1 지원 · EGL 0.2 실험판**

[호환표와 공개 판정](docs/CANDIDATE.md) · [언어 명세](docs/EGL_02.md) · [진단 카탈로그](docs/DIAGNOSTICS.md) · [이관 절차](docs/MIGRATION.md)

독립 인수시험 39건은 미실시입니다. 실제 심사기준에 대한 판단은 원문과 대조하고 전문가 검토를 거치세요.

[명령문 편집·복사](https://logica.moip.ai.kr/) · [ChatGPT 지침](CHATGPT.md) · [단일 지침](https://logica.moip.ai.kr/LOGICA.txt) · [실행 키트](https://logica.moip.ai.kr/LOGICA-kit.zip) · [배포 해시](https://logica.moip.ai.kr/release.json)

## ChatGPT에 붙여넣기

> https://github.com/teamprotofelix/caipex-logica 의 README.md와 CHATGPT.md를 읽고, 안내된 동일 버전의 규격을 적용해 첨부 심사기준을 분석해 줘. 별도 범위가 없으면 전권을 순차 처리해 줘. 원문 대응표와 실행 가능한 .egl, JSON IR, 코드에서 도출한 오류·문제점 보고서, 반례와 검증 기록을 파일로 제공해 줘. 번역 오류와 심사기준 자체의 문제를 나누고, 실행 여부와 미처리 범위를 밝혀 줘. 한 번에 끝낼 수 없으면 완료한 결과 파일과 다음 시작점을 먼저 줘.

1. ChatGPT에서 심사기준 PDF를 첨부합니다. 비교에는 두 판 또는 삭제 대상이 필요하고, 이어하기에는 원문과 이전 결과가 필요합니다.
2. 저장소에 접근할 수 없으면 같은 대화에 LOGICA.txt 또는 LOGICA-kit.zip을 추가하고 첨부 지침을 사용하도록 요청합니다. 키트가 열리지 않으면 단일 지침을 사용합니다.
3. 위 문장을 보내고 실제 판독 범위와 도구 실행 기록을 확인합니다. 분석은 ChatGPT 또는 로컬 Python에서 수행합니다. 이 사이트로 PDF를 보내지 않습니다. 결과는 전문가 검토용입니다.

## 오프라인 키트

Python 3.10 이상에서 ZIP을 새 폴더에 풀고 그 폴더에서 실행합니다. KIT.json에는 버전·커밋·다운로드 주소와 자기 자신을 제외한 파일의 SHA-256이 있습니다.
공개 배포본은 release.json의 ZIP 해시와 대조합니다. 파일 무결성은 출처의 진위를 보증하지 않습니다.

~~~sh
python3 -S tests/offline.py
~~~

추가 다운로드 없이 표준 라이브러리로 가상 입력의 EGL → IR → 진단보고서 → 재생 → ZIP을 검사합니다. jsonschema가 없으면 tools/schema_support.py가 동봉된 스키마에 사용된 키워드만 검사합니다. 일반 JSON Schema 구현은 아닙니다. 개발용 전체 시험은 저장소에서 jsonschema(MIT)를 설치해 실행합니다. 키트에서는 문서에 나오는 개발용 pip 설치를 건너뜁니다.

## 원문 누락과 규칙 근거 확인

[원문 목록 대조](docs/TRANSLATION.md)를 따라 `python3 tools/source_map.py examples/translation --audit`를 실행합니다. 가상 원문 14개 중 9개가 규칙에 연결되고 4개가 제외됩니다. 나머지 1개는 참조 자료가 없어 보류되므로 종료값은 3입니다.

## 해석과 EGL 비교

`python3 tools/source_map.py examples/translation --translation`을 실행하면 같은 문장을 다르게 해석한 규칙 A8과 B8을 [독립 해석 가정](docs/TRANSLATION.md)과 비교합니다. B8은 허용 사건 1,024개 중 256개에서 가정과 결과가 다릅니다. 이 차이는 결합 순서를 확인할 후보입니다. 예제에는 미해결 참조도 있어 종료값은 3입니다.

## 사실이 많은 모델의 질문 검사

~~~sh
python3 tools/egl.py examples/scaling/independent.egl --checks examples/scaling/independent.checks.json
~~~

[독립 탐색](docs/EGL.md) 예제는 이진 사실 20개 중 질문과 연결된 사실 4개를 찾습니다. 제약과 다른 규칙의 도달성까지 포함해 부분 할당 52건을 검사합니다. 전체 허용 사건은 589,824건이며 충돌·공백의 첫 반례를 전체 모델에서 재생합니다. 함께 검사해야 하는 사실이 14개를 넘으면 UNKNOWN으로 남깁니다.

## 처음 실행하는 예제

Python 3.10 이상으로 저장소 루트에서 실행합니다. 기존 EGL 명령은 표준 라이브러리만 사용합니다. 아래 네 번째 명령은 개발 시험용 jsonschema를 설치합니다. 가상환경 사용을 권장합니다.

~~~sh
python tools/egl.py examples/notice.egl --ir
python tools/egl.py examples/notice.egl --compare examples/notice-mutant.egl
python tools/egl.py examples/amend.egl --target 출원/출원인/명세서등보정
python -m pip install -r schema/requirements-test.txt
python tools/egl.py examples/amend.egl --checks examples/amend.checks.json
python -m unittest discover -s tests -v
python tools/build.py
~~~

두 번째 명령은 의도적으로 N3를 제거한 변이와 원모델을 비교합니다. 독립 사실 9개, 512개 이진 조합에서 effect와 basisOnly 양쪽 증거가 나옵니다. 이는 특정 해석에서의 모델 차이입니다. 세 번째는 출력이 없는 사건을 탐색합니다. 다섯 번째는 [보정 검증 가정](examples/amend.checks.json)에 따라 32개 사건 중 불가 판단을 요구한 8개에서만 공백을 검사합니다.

## 번역 결과를 진단보고서로 만들기

[통합 실행 안내](docs/REVIEW.md)의 가상 예제로 시작할 수 있습니다. ChatGPT가 준비한 원문 대응표, 사실 사전, EGL, 질문, 진행표를 입력합니다. PDF 판독과 자연어 해석은 실행기 밖에서 수행합니다.

~~~sh
python3 tools/logica.py review --input tests/fixtures/review/basic --out private/run01
python3 tools/logica.py validate --bundle private/run01
python3 tools/logica.py replay --bundle private/run01
python3 tools/logica.py pack --bundle private/run01 --out private/run01.zip
~~~

## 자료 지도

[진단 59종](docs/DIAGNOSTICS.md) · [변환](docs/TRANSLATION.md) · [비교](docs/VERIFICATION.md) · [이어하기](docs/BATCHING.md) · [연구보고서](docs/LITERATURE_REVIEW.md) · [Actions](https://github.com/teamprotofelix/caipex-logica/actions)


| 작업 | 자료 |
|---|---|
| 판본 확인과 배치 분할 | [자료 설명](docs/SOURCE.md) · [854쪽 색인](docs/batches.csv) |
| DSL 작성과 변환 | [문법과 의미론](docs/EGL.md) · [IR 스키마](schema/ir.schema.json) · [IR 예시](examples/notice.ir.json) |
| 사례 학습 | [청구항](examples/claims.egl) · [보정](examples/amend.egl) · [재통지](examples/notice.egl) · [의도적 변이](examples/notice-mutant.egl) |
| 검증 | [진단 59종](docs/DIAGNOSTICS.md) · [검사기](tools/egl.py) · [회귀시험](tests/test_egl.py) |
| 연구와 운영 | [설계 및 배포](docs/ARCHITECTURE.md) · [선행자료 37건](docs/LITERATURE_REVIEW.md) |

원본 PDF, 개인 사건 문서와 비밀키는 커밋하지 마세요. 기여 시 가상 사건과 재현 가능한 최소 규칙, 기대 결과를 함께 제시해 주세요.

### 장문 검토를 이어갈 때

[구간별 실습](docs/BATCHING.md)에서 `python3 tools/batches.py`에 `--audit`를 붙이면 장 간 참조, 용어 변경에 따른 재검토 후보와 실제로 검사한 구간을 JSON으로 받습니다. 진행표와 복구 기록은 비공개로 보관하세요.

[진단보고서 첫 장과 재생 안내](docs/REVIEW.md)에서 같은 사건의 원안과 수정 가설을 비교할 수 있습니다. [가상 비상 통보 예제](tests/fixtures/review/alert/source-map.jsonl)는 허용과 의무의 차이를 보여 줍니다.

[표본별 EGL 실행 결과 측정](docs/EGL_BASELINE.md)에서 기존 모델과 변이, 번역 대조 및 구간 재개 결과를 한 표로 확인할 수 있습니다. 원문 미제공 항목은 미실시로 남습니다.

[표현 한계 검토](docs/EGL_GAP_MAP.md)는 표본별 실행 결과를 원문 단위의 검토 근거와 연결합니다. 수동 전개가 가능한 경우와 번역 오류, 추가 문법이 필요한 경우를 구분합니다.

### EGL 0.2 이관과 진단보고서

[이관·재생·ZIP 작성 절차](docs/MIGRATION.md)에서 기존 번역 폴더와 확장 단일 모델의 실행 예제를 확인하세요.

### EGL 0.2 실험판 · 논리·정수·열거형, 청구항 집합, 기한 계산, 추론, 예외 처리와 양태 검사

[컴파일러 실행과 IR v2 검증](docs/EGL_02.md)을 참고하세요. 기존 EGL 0.1 입력과 분석 묶음은 그대로 사용할 수 있습니다.

~~~sh
python3 tools/egl.py examples/compiler/modalities.egl --facts "$(cat examples/compiler/modalities.case.json)" --bundle
python3 tools/egl.py examples/compiler/exceptions.egl --facts "$(cat examples/compiler/exceptions.case.json)" --bundle
python3 tools/egl.py examples/compiler/derived.egl --facts "$(cat examples/compiler/derived.case.json)" --bundle
python3 tools/egl.py examples/compiler/deadlines.egl --facts "$(cat examples/compiler/deadlines.case.json)" --bundle
python3 tools/egl.py examples/compiler/sets.egl --facts "$(cat examples/compiler/sets.case.json)"
python3 tools/egl.py examples/compiler/claims.egl --facts "$(cat examples/compiler/claims.case.json)"
python3 tools/egl.py examples/compiler/receipt.egl --ir
python3 tools/egl.py examples/compiler/receipt.egl --facts '{"접수":true,"철회":false}'
~~~

[선택형 Z3 검사](docs/SOLVER.md)로 논리·유한 정수 모델에서 지정한 규칙들의 동시 발동 가능성을 검사하고 반례를 재생할 수 있다.

[개정 영향 검사](docs/IMPACT.md)로 두 판의 구간별 의존관계와 재검사 결과를 비교할 수 있다.

[절차 실행](docs/PROCEDURE.md)으로 실제 사건 순서와 전이 조건을 대조하고 막힌 상태와 도달 불가 상태를 확인한다.

[심사 경로 자동 탐색](docs/TEMPORAL.md)은 선행 절차 누락·기한 초과·교착·반복 가능 경로와 탐색 한도를 기록한다.

[반례 축소와 근거 추적](docs/EVIDENCE.md)은 review --evidence로 실행한다. 원본과 축소본, 미검사 범위를 함께 기록한다.
