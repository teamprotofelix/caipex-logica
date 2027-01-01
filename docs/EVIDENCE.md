# P28 · 반례 축소와 근거 확인

review에 --evidence를 지정한다. 원본은 witnesses.jsonl에 그대로 두고 evidence.json과 report.md의 **반례 축소 및 원인 추적**에서 같은 W번호를 찾는다. 기존 묶음은 그대로 재생한다. 출력에는 원문과 사실값이 포함되므로 공개 전 개인정보를 확인한다.

~~~sh
python3 tools/logica.py review --evidence --input tests/fixtures/review/basic --out private/basic28
python3 tools/logica.py validate --bundle private/basic28
python3 tools/logica.py replay --bundle private/basic28
python3 tools/logica.py review --evidence --input examples/compiler/temporal.egl --case examples/compiler/temporal.case.json --out private/paths28
python3 tools/logica.py pack --bundle private/paths28 --out private/paths28.zip
python3 tools/logica.py replay --bundle private/paths28
~~~

[경로 예제](TEMPORAL.md)는 깊이 한도에 도달하므로 마지막 세 명령은 partial과 종료값 3을 반환한다. 압축을 새 폴더에 풀고 그 폴더를 --bundle에 주면 원본 EGL과 질문에서 보고서·반례·근거를 다시 만들어 대조한다. validate와 replay 모두 저장된 근거만 바꾼 뒤 파일 해시를 다시 계산한 경우도 거부한다. 입력 전체를 교체하는 공격을 검출하려면 원본을 별도로 신뢰할 수 있게 보관해야 한다.

## 번역 폴더의 이진 사실

- 논리 사실 14개 이하에서 제약을 만족하는 모든 완전 입력을 검사한다. LOG-001은 같은 충돌과 원인 규칙의 발동, COM-001은 같은 의무 영역의 출력 공백, 전후 비교는 동일한 효과 또는 근거 차이를 유지한다. 어느 조건을 삭제해도 되는지는 이 기준에 따라 달라진다.
- SUBSET_MINIMAL은 남긴 조건을 하나라도 더 빼면 기준을 보장할 수 없다는 뜻이다. 조건 수가 가장 적다는 증명은 하지 않는다. 줄인 입력에 부합하는 허용 사건을 모두 재생하며 replayed는 그 수다. 삭제된 값이 제약에 따라 고정될 수도 있다.
- 지정 예상표의 TRN-006과 한도 초과는 NOT_RUN으로 표시한다. 발동 불가 등 반례 없는 진단은 withoutWitness에 기록한다. 원문 대응표의 S번호와 PDF 쪽수, 규칙 ID, 배경 제약의 근거를 대조한다.

## 단일 모델과 절차

- 논리 충돌은 같은 진단과 관련 규칙·도출 근거의 발동을 확인한다. 미확정 진단은 축소하지 않는다. 원문 행과 구간 표식, 조건에 쓰인 사실과 도출, 연결된 예외, 배경 제약은 확인 범위다. 모든 관련 행이 위반의 필요조건임을 뜻하지 않는다.
- P27에서 찾은 사건열은 반복 구간, 개별 사건, 사실값 순으로 삭제를 시도한다. 사건을 지운 뒤에도 전이가 실행돼야 한다. 선행 누락·기한 초과는 같은 질문과 마지막 전이, 교착은 같은 막힌 상태, 순환은 같은 복귀 상태와 마지막 전이를 확인한다. 기한 초과는 날짜와 계산된 기한도 같아야 한다. P26 지정 경로만 있는 묶음에서는 자동 탐색 반례를 만들지 않는다.
- 한 반례에 최대 128회 삭제를 시험한다. 제거한 사실은 null로 표시한다. REDUCED는 같은 위반을 재생한 축소 결과다. UNCHANGED는 원본 유지다. 두 경우 모두 최소성을 주장하지 않는다. untried는 한도 때문에 시도하지 못한 개별 사건·사실 수다. 모든 조합의 삭제나 미상값에 대한 전수검사는 하지 않는다.
- 탐색이 중단된 사유와 도달하지 않은 질문은 unchecked에 남긴다. 축소해도 원래 탐색의 미완료 상태는 유지한다. 원본과 축소본의 사건 경로를 대조할 때 각각 original과 reduced 객체를 별도 JSON으로 저장하고 같은 EGL에 --trace로 실행한다. 선행·기한 위반 판정까지 재검증하려면 묶음 전체를 replay한다.
