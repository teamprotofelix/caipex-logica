# P24 · 규칙 동시 발동 검사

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
