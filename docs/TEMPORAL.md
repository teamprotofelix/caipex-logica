# P27 · 심사 경로 자동 탐색

[가상 심사 절차](../examples/compiler/temporal.egl)에 [검사 질문](../examples/compiler/temporal.case.json)을 적용한다. [P26](PROCEDURE.md)의 고정 사실과 IR 2.7 전이를 사용한다. 실제 경로를 입력하는 대신 검사할 관계를 명시한다.

~~~sh
python3 tools/egl.py examples/compiler/temporal.egl --temporal examples/compiler/temporal.case.json
python3 tools/egl.py examples/compiler/temporal.egl --temporal examples/compiler/temporal-normal.case.json
python3 tools/egl.py examples/compiler/temporal.egl --temporal examples/compiler/temporal-limited.case.json
python3 tools/logica.py review --input examples/compiler/temporal.egl --case examples/compiler/temporal.case.json --out private/search
python3 tools/logica.py validate --bundle private/search
python3 tools/logica.py pack --bundle private/search --out private/search.zip
python3 tools/logica.py replay --bundle private/search
~~~

예제 첫 질문은 통지 없이 결정하는 T3, 결정기한 다음 날의 결정, 이송대기에서의 교착, 반려 후 반복 경로를 찾는다. 순환이 있어 깊이 6에서 탐색이 잘린다. 이 묶음의 review·validate·pack·replay는 partial과 종료값 3을 반환한다. [정상 예제](../examples/compiler/temporal-normal.case.json)는 기한 당일에 통지 후 결정한다. [깊이 1 예제](../examples/compiler/temporal-limited.case.json)는 결정까지 도달하지 못한다.

## 입력

- facts에 경로 전체의 가상 사실을 고정한다. temporal.checks에는 검사 ID인 id, 원문 근거 번호 unitId와 대상 사건 event를 넣는다. 원문과 근거의 실제 대응은 사람이 확인한다.
- before를 지정하면 대상 사건이 일어날 때마다 그보다 앞에 선행 사건이 한 번 이상 있었는지 확인한다. 바로 이전일 필요는 없다. 반복 때 선행 기록을 초기화하지 않는다.
- deadline은 EGL 기한 ID, dateFact는 대상 사건이 발생했다고 가정한 날짜 사실이다. 기존 달력 정책으로 계산한 기한을 넘긴 경우 LATE다. 날짜 미상, 기산 전 날짜, 기한 계산 실패는 보류한다. 사건이 발생하지 않은 상태에서 시간이 흘렀다고 추정하지 않는다.
- checks가 비어도 교착과 반복은 탐색한다. 교착은 종료 상태 밖에서 가능한 출구가 없는 경우다. 같은 경로에서 상태가 다시 나타나면 반복 가능성을 기록한다. 무한 반복의 필연성을 뜻하지 않는다.
- maxDepth는 사건 수 한도 1~256, maxPrefixes는 초기 상태를 포함한 경로 수 한도 1~50000이다. 너비 우선으로 탐색한다. 같은 상태에서도 이전 사건이 다른 경로를 남긴다. 동일 사건의 전이가 여러 개 참이거나 미확정이면 그 분기를 보류한다. 거짓 전이는 제외한다.

## 판정과 재생

| status | 의미 |
|---|---|
| NORMAL | 고정 사실에서 모든 분기를 소진하고 모든 질문을 적용했으며 위반 후보 없음 |
| VIOLATION | 선행 누락, 기한 초과 또는 교착 확인 |
| CYCLE | 반복 가능 경로만 발견 |
| NOT_FOUND_WITHIN_LIMIT | 탐색 한도 내 미발견 |
| NOT_EXERCISED | 경로를 소진했지만 적용할 사건이 없는 질문이 있음 |
| UNKNOWN / OUTSIDE | 미확정 또는 배경 제약 위반 |

complete는 해당 입력의 경로 탐색 완료 여부다. status와 함께 읽는다. 한도나 미확정이 있으면 발견한 후보를 보존하고 complete를 false로 둔다. 사건을 적용하지 못한 질문은 unexercised에 남긴다. 어떤 결과도 다른 사실이나 모든 시간에 대한 안전을 보장하지 않는다. 이 탐색은 외부 검증기를 사용하지 않는다.

run.json에서 depthReached, stateCount, prefixes, terminalPaths, reasons와 기한 계산을 확인한다. diagnostics.json은 유형과 검사 ID 또는 상태마다 처음 찾은 경로의 witnessId를 제공한다. 동일한 경로로 여러 진단이 가능하다. witnesses.jsonl의 각 input 객체를 JSON 파일로 저장하고 같은 EGL에 --trace로 전달하면 사건별 이동을 확인할 수 있다. 묶음 검증은 원본에서 탐색과 반례 재생을 다시 수행한다. 미완료 탐색 또는 미적용 질문이 있으면 partial이다. complete 묶음에도 위반 후보가 있을 수 있다.
