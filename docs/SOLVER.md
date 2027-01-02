# P24·P44 · 규칙 동시 발동 검사

EGL에서 지정한 모든 규칙이 같은 사건에서 발동할 수 있는지 묻는다. 기존 전수검사와 독립적으로 선택해서 실행한다. 규칙 하나를 주면 도달 가능성 질문이 된다.

## 실행

Linux와 Python 3.10 이상에서 별도 가상 환경을 준비한다. 선택 의존성은 [Z3](https://github.com/Z3Prover/z3) 4.13.4, PyPI z3-solver 4.13.4.0, MIT 라이선스다. 공개 키트에 검증기 바이너리는 포함하지 않는다. 설치 후에는 네트워크가 필요 없다.

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: z3-solver==4.13.4.0
.venv/bin/python tools/solve.py examples/compiler/exists.egl --exists R1 R2 --bounds '{"일수":[0,30]}'
.venv/bin/python tools/solve.py examples/compiler/receipt.egl --exists R1 R2
~~~

[가상 통지 기준](../examples/compiler/exists.egl)은 접수 후 7일째에 철회하지 않은 신청에서 통지 의무와 금지가 겹친다. 범위를 8~30일로 바꾸면 동시에 발동할 수 없다. 접수 예제의 두 규칙도 철회 예외 때문에 함께 발동할 수 없다. 다음과 같이 첫 예제의 witness를 표준 실행기로 다시 확인할 수 있다.

~~~sh
python3 tools/egl.py examples/compiler/exists.egl --facts '{"접수":true,"철회":false,"일수":7}'
~~~

## 질문과 결과의 범위

- IR 2, 2.1, 2.3 중 논리, 정수, 상수 비교, ALL·ANY·NOT, 제약, 규칙별 예외 조건을 지원한다. 목록, 날짜, 열거, 전문가 판단, 도출, 연결된 예외와 양태 확장은 보류한다.
- 모든 논리값은 참과 거짓을 모두 허용한다. 정수별 양 끝 포함 범위는 반드시 지정하며 근거를 보고서에 쓴다. 미상 값을 임의의 실제 사실로 확정하지 않는다.
- 배경은 범위와 제약의 논리곱이다. 배경이 성립할 때 각 지정 규칙의 조건과 예외 부정을 모두 추가한다. SAT이면 한 사건을 원래 IR에서 재생하여 제약 적합성과 요청한 모든 발동을 확인한다. replay.conflicts와 발동 규칙의 evidence를 대조한다. 동시 발동만으로 모순을 확정할 수 없다.
- 결과 JSON은 원본·정규 IR·질문 SHA-256, 규칙 ID, 범위, 시드 0과 제한을 담는다. --timeout-ms 기본 5000(1~60000)은 프로세스 시작을 포함한 자식 실행 시간이다. --memory-mib 기본 512(128~2048)는 Linux 자식 프로세스의 주소 공간 한도다. 부모의 컴파일과 재생은 이 한도에서 제외한다.

| 상태 | 해석 | 종료값 |
|---|---|---|
| SAT | 재생한 사건 한 건. 전체 건수와 발생률은 미산출 | 0 |
| UNSAT | 지정 범위에 허용 사건은 있으나 질문을 만족하는 사건 없음 | 0 |
| OUTSIDE | 범위 내 배경 제약 모순으로 허용 사건 없음 | 3 |
| UNKNOWN | 시간·메모리 한도 또는 검증기 오류로 판단 보류 | 3 |
| NOT_RUN | 미설치, 버전·환경 불일치 또는 지원 밖 모델 | 3 |

입력 오류와 반례 불일치는 종료값 2다. 미실행과 판단 보류를 무충돌로 보고하지 않는다. 일반 키트는 Python 표준 라이브러리만으로 기존 검사를 계속 실행한다. 저장소에서 확장 시험은 가상 환경의 python -m unittest discover -s tests/extended -p solver_cases.py -v 로 실행한다.

## P44 · 질문별 검증 범위

기존 명령의 기본값은 z3다. 키트에서 선택 검증기 없이도 유한 영역을 검사하려면 auto를 지정한다. 이 경로는 지정한 규칙들의 동시 발동 여부를 묻는다. 모델 전체에 대한 진단 목록과 발생 빈도는 산출하지 않는다.

~~~sh
python3 -S tools/solve.py examples/compiler/exists.egl --exists R1 R2 --strategy auto --bounds '{"일수":[0,30]}'
python3 -S tools/solve.py examples/compiler/exceptions.egl --exists R1 R3 --strategy partition
python3 -S tools/solve.py examples/compiler/derived.egl --exists R2 --strategy full
~~~

| --strategy | 실행 조건 |
|---|---|
| full | 모든 사실의 대표값 조합을 대상으로 탐색한다. |
| partition | 조건·자체 예외·도출 절·예외 관계를 따라 관련 사실을 묶고, 제약을 공유하면 전이적으로 합친다. 질문과 분리된 제약도 따로 만족해야 한다. |
| auto | 대표값 조합 수와 분할한 그룹별 조합 수 합계를 비교해 작은 쪽을 사용한다. 같으면 full이다. 두 값 모두 한도를 넘거나 사실이 256개를 넘으면 지원되는 질문을 Z3에 맡긴다. |
| z3 | 기존의 선택 검증기 전용 실행이다. 지원 범위는 위 P24 설명을 따른다. |

표준 열거 경로는 사실 256개, 대표 조합 16,384개까지다. IR 2·2.1·2.3과 2.4~2.6의 논리·유한 정수 입력에서 도출·예외·양태를 반영한다. 날짜·달력·집합·열거형·전문가 판단·절차는 보류한다. 정수는 하한과 각 비교 상수, 그 다음 정수 중 범위 안의 값을 사용한다. 상수 비교의 참거짓이 바뀔 수 있는 모든 구간을 포함한다.

- scope.ruleDependencies는 규칙별 입력, questionFacts는 공통 제약으로 연결된 입력까지 담는다. components의 constraints는 IR 노드 번호다. 질문과 제약에서 모두 분리된 freeFacts는 재생을 위해 거짓 또는 하한으로 채운다. 그 값은 실제 사건의 관측값이 아니다.
- scope.fullCases와 partitionCases는 탐색 상한이다. visited는 실제 검사한 대표 조합 수다. SAT를 찾으면 조기 종료하고 합친 사건을 원본 IR의 모든 제약 및 지정 규칙에서 재생한다.
- OUTSIDE는 독립된 배경 제약 하나라도 만족할 수 없는 경우다. UNSAT은 배경이 성립해도 동시 발동이 불가능한 경우다. 미확정 도출이나 열거 한도·시간 초과는 UNKNOWN, 검증기 부재나 지원 밖 모델은 NOT_RUN이다. route와 reason을 함께 확인한다.
- --timeout-ms는 표준 열거에서 조합 사이에 확인하는 시간 한도이며 컴파일·범위 계획·최종 재생을 제외한다. --memory-mib는 Z3 자식에만 적용한다. 한도를 넘긴 결과를 무충돌로 해석하지 않는다.
