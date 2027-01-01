# P26 · EGL 0.2 유한 절차와 IR 2.7

[가상 통지 절차](../examples/compiler/procedure.egl)에 [정상](../examples/compiler/procedure.case.json), [통지 생략](../examples/compiler/procedure-skip.case.json), [중지](../examples/compiler/procedure-stop.case.json) 기록을 각각 입력한다. 각 명령은 저장소나 키트 루트에서 실행한다. 묶음 출력은 새 경로를 쓴다.

~~~sh
python3 tools/egl.py examples/compiler/procedure.egl --ir
python3 tools/egl.py examples/compiler/procedure.egl --trace examples/compiler/procedure.case.json
python3 tools/egl.py examples/compiler/procedure.egl --trace examples/compiler/procedure-skip.case.json
python3 tools/egl.py examples/compiler/procedure.egl --trace examples/compiler/procedure-stop.case.json
python3 tools/logica.py review --input examples/compiler/procedure.egl --case examples/compiler/procedure.case.json --out private/trace
python3 tools/logica.py validate --bundle private/trace
python3 tools/logica.py replay --bundle private/trace
python3 tools/logica.py pack --bundle private/trace --out private/trace.zip
~~~

## 작성법

~~~text
EGL 0.2 가상_완료
사실 확인 확인이 끝났다
상태 대기 | S01
상태 완료 | S02
사건 처리 | S02
초기 대기 | S01
종료 완료 | S02
전이 T1 대기 처리 완료 | 확인 | S02
~~~

- 상태와 사건은 종류별로 이름을 한 번만 선언한다. 초기 상태 하나와 하나 이상의 종료 상태를 선언한다. 종료 상태에서는 나갈 수 없다. 규칙 없이 절차만 작성할 수도 있다.
- 전이 행에 ID, 출발 상태, 사건, 도착 상태, 조건과 원문 근거를 적는다. ID는 규칙·도출 ID와 중복될 수 없다. 조건은 기존 EGL 조건식이며 무조건 전이는 하이픈 하나로 표시한다. 모든 절차 선언의 근거에 S번호를 포함한다.
- IR의 procedure는 states, events, initial, finals, transitions를 보존한다. 전이의 when은 조건 노드 인덱스이며 무조건이면 null이다. 각 선언에 행·열과 근거 위치가 있다. modal은 확장 양태 사용 여부다.
- 위 예제의 입력은 `{"facts":{"확인":true},"events":["처리"]}`이다. facts는 경로 전체에서 고정한다. 날짜 비교에는 기존 기한 계산을 적용한다. 사건은 순서대로 하나씩 소비한다. 사건이 사실값이나 행위 기록을 자동으로 변경하지 않는다.
- ruleResult는 같은 사실에서 계산한 규칙 판정이다. 발동한 의무는 사건이 실제로 발생했다는 증거가 아니다. 사건이 입력돼도 조건과 해당 전이가 맞아야 이동한다.

## 실행 판독

steps에는 시작 상태, 사건, 후보 전이와 조건값, 실제로 선택된 전이와 도착 상태가 기록된다. 같은 상태·사건에서 참이 하나이고 다른 후보가 모두 거짓일 때만 이동한다. 실패 시 해당 사건을 소비하지 않고 중단한다.

| 상태 | 의미 |
|---|---|
| COMPLETED | 모든 사건을 소비하고 종료 상태에 도착 |
| OPEN | 비종료 상태에서 다음 사건을 기다림 |
| REJECTED | 주어진 사건을 받을 수 없음. 종료 뒤 추가 사건 포함 |
| BLOCKED | 비종료 상태에서 가능한 다음 전이가 없음 |
| AMBIGUOUS | 같은 사건에 참인 전이가 복수 |
| UNKNOWN | 필요한 조건 또는 배경 제약이 미확정 |
| OUTSIDE | 배경 제약 위반 |

예제에서 흠결이 있고 철회하지 않은 경우 통지 후 결정하면 종결된다. 바로 결정하면 T3의 조건이 거짓이어서 접수에 머문다. 흠결이 없으면 바로 결정할 수 있다. 철회 후 중지하면 보류 상태에서 막힌다.

structurallyUnreachable은 조건을 무시해도 갈 수 없는 상태다. caseUnreachable은 거짓 전이만 제거해도 갈 수 없는 상태다. blockedStates는 이 그래프에서 도달 후보인 비종료 상태 중 가능한 출구가 없는 목록이다. 미상이나 복수 전이가 있으면 실제 경로는 더 제한될 수 있다. 실제로 방문한 경로는 steps에서 확인한다.

--trace는 실행 결과를 JSON으로 반환한다. 입력 오류는 종료값 2다. 묶음은 비종결이나 규칙 판정·기한 미확정 시 partial과 종료값 3을 사용한다. 이 경우에도 검증과 포장·재생이 가능하다. complete는 지정 경로의 처리 범위이며 충돌 부재를 보증하지 않는다. 필수 선행 절차의 자동 추론, 반복 경로 탐색, 시간 경과에 따른 위반 검사는 포함하지 않는다.

고정된 사실에서 가능한 경로를 자동으로 찾을 때는 [P27 검사 질문](TEMPORAL.md)을 사용한다.
