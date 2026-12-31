# EGL 0.2 실험판 · P16 논리값 컴파일러

[기존 0.1 문법](EGL.md)의 논리식, 10개 양태와 줄 단위 선언을 사용한다. 파일 첫 선언을 `EGL 0.2 판본명`으로 쓰면 새 경로가 선택된다. [실행 예제](../examples/compiler/receipt.egl)와 [저장한 IR](../examples/compiler/receipt.ir.json)을 함께 확인한다.

~~~text
EGL 0.2 가상_접수
사실 접수 : 논리 신청이 접수되었다
사실 철회 : 논리 같은 신청이 철회되었다
제약 ANY(접수,NOT(철회))
규칙 R1 사건 담당자 | 접수 | 철회 | 의무 기록 | S01 S02 가상 원칙과 단서
규칙 R2 사건 담당자 | ALL(접수,철회) | - | 금지 기록 | S02 가상 단서
~~~

## 지원 범위

- 사실 선언은 `사실 이름 : 논리 정의` 또는 `사실 이름 정의`다. 타입 표시는 공백으로 분리하며 0.2에서는 정의 첫 문자가 콜론이면 타입 선언으로 읽는다. 허용 타입은 논리 하나다. 입력은 JSON true·false·null이며 생략한 값도 미상이다. 정수, 객체, 날짜 연산과 자동 추론은 지원하지 않는다.
- 규칙 근거에는 S번호가 하나 이상 필요하다. 이 검사는 번호 형식만 확인한다. 실제 원문과의 연결은 별도 검토한다. 0.1의 비어 있지 않은 자유 근거도 0.1 입력에서는 그대로 보존한다.
- 사실은 먼저 선언한다. 중복 식별자, 미선언 사실, 미선언 필요 요건, 잘못된 연산자 인수와 근거 누락은 거부한다. 선언 오류에는 1부터 세는 물리 행과 문자 열이 표시된다. 탭은 한 문자다.
- CLI에서 0.1은 기존 동작을 유지한다. 0.1에 --v2를 붙이면 새 경로를 시험하고 기존 파서 결과와 다시 비교한다. 0.1의 정의 문자열은 임의로 타입 선언으로 재해석하지 않는다.

## 실행과 재생

저장소 또는 키트 루트에서 실행한다.

~~~sh
python3 tools/egl.py examples/compiler/receipt.egl --ir
python3 tools/egl.py examples/compiler/receipt.egl --verify-ir examples/compiler/receipt.ir.json
python3 tools/egl.py examples/compiler/receipt.egl --facts '{"접수":true,"철회":false}'
python3 tools/egl.py examples/compiler/receipt.egl --facts '{"접수":true}'
python3 tools/egl.py examples/compiler/receipt.egl
python3 tools/egl.py examples/notice.egl --v2 --compare examples/notice-mutant.egl
~~~

| 접수 | 철회 | 결과 |
|---|---|---|
| 참 | 거짓 | R1의 기록 의무, 근거 S01·S02 |
| 참 | 참 | R2의 기록 금지, 근거 S02 |
| 참 | 미상 | R1과 R2 모두 발동 미상 |
| 거짓 | 참 | 접수 없이 철회할 수 없다는 예제 제약에 따라 OUTSIDE |

참조 실행기는 --facts에서 IR 노드를 순서대로 평가한다. 제약이 미상이면 가능한 완전 입력의 존재를 확인하되 미상 사실을 채워 발동을 확정하지 않는다. 14개 사실 한도를 넘어 추가 탐색이 필요하면 UNKNOWN이다. 출력 키의 값은 규칙 ID이고 evidence에 발동 근거와 위치를 기록한다. 전체 검사와 비교·질문은 의미 IR을 기존 논리식 구조로 변환해 LOGICA 검증기로 보낸다. 실행 오류는 종료값 2이며 정상 실행과 판단 상태는 구분한다.

## IR 계약과 호환성

[IR v2 스키마](../schema/ir-v2.schema.json)는 irVersion과 languageVersion을 분리한다. AST의 식별자는 facts의 0 기반 인덱스로 해석한다. nodes에는 피연산자를 먼저 넣고 연산자는 이전 노드만 참조한다. constraints와 when·unless는 루트 노드 인덱스다. 규칙 at은 규칙 ID, sourceAt은 근거의 시작 위치다. unitIds는 등장 순서대로 중복을 제거한다.

스키마는 구조를 검사한다. 인덱스 유효성과 원본 일치는 소스에서 다시 컴파일해 확인한다. --verify-ir은 JSON 객체 키 순서를 무시하고 전체 구조를 비교하며 외부 IR을 직접 실행하지 않는다. 0.1에서 --v2로 저장했다면 검증에도 --v2를 붙인다. MATCH는 컴파일 결과가 같다는 뜻이다. 원본 바이트의 동일성이나 해석의 타당성은 별도 확인한다.

P16의 0.2 지원 범위는 tools/egl.py CLI다. 기존 logica.py 분석 묶음, 구간 통합과 번역 대조는 계속 0.1을 사용한다. 새 IR을 기존 묶음에 덮어쓰지 않는다. P23에서 묶음 이관을 검토한다.
