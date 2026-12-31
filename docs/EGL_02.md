# EGL 0.2 실험판 · P17 타입과 객체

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

- 사실 선언은 `사실 이름 : 논리 정의` 또는 `사실 이름 정의`다. 타입 표시는 공백으로 분리하며 0.2에서는 정의 첫 문자가 콜론이면 타입 선언으로 읽는다. 기본 타입은 논리다. 논리 입력은 JSON true·false·null이며 생략한 전역 사실도 미상이다. 정수와 열거형은 아래 규칙을 따른다.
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

참조 실행기는 --facts에서 IR 노드를 순서대로 평가한다. 제약이 미상이면 가능한 완전 입력의 존재를 확인하되 미상 사실을 채워 발동을 확정하지 않는다. 14개 사실 한도를 넘어 추가 탐색이 필요하면 UNKNOWN이다. 출력 키의 값은 규칙 ID이고 evidence에 발동 근거와 위치를 기록한다. 논리 전용 IR v2의 전체 검사와 비교·질문은 의미 IR을 기존 논리식 구조로 변환해 LOGICA 검증기로 보낸다. 실행 오류는 종료값 2이며 정상 실행과 판단 상태는 구분한다.

## IR 계약과 호환성

[IR v2 스키마](../schema/ir-v2.schema.json)는 irVersion과 languageVersion을 분리한다. AST의 식별자는 facts의 0 기반 인덱스로 해석한다. nodes에는 피연산자를 먼저 넣고 연산자는 이전 노드만 참조한다. constraints와 when·unless는 루트 노드 인덱스다. 규칙 at은 규칙 ID, sourceAt은 근거의 시작 위치다. unitIds는 등장 순서대로 중복을 제거한다.

스키마는 구조를 검사한다. 인덱스 유효성과 원본 일치는 소스에서 다시 컴파일해 확인한다. --verify-ir은 JSON 객체 키 순서를 무시하고 전체 구조를 비교하며 외부 IR을 직접 실행하지 않는다. 0.1에서 --v2로 저장했다면 검증에도 --v2를 붙인다. MATCH는 컴파일 결과가 같다는 뜻이다. 원본 바이트의 동일성이나 해석의 타당성은 별도 확인한다.

P17의 0.2 지원 범위는 tools/egl.py CLI다. 기존 logica.py 분석 묶음, 구간 통합과 번역 대조는 계속 0.1을 사용한다. 새 IR을 기존 묶음에 덮어쓰지 않는다. P23에서 묶음 이관을 검토한다.

## 청구항별 판단과 IR 2.1

[가상 청구항 규칙](../examples/compiler/claims.egl)과 [입력](../examples/compiler/claims.case.json)을 실행한다.

~~~sh
demo=examples/compiler/claims.egl
python3 tools/egl.py "$demo" --ir > claims.ir.json
python3 tools/egl.py "$demo" --verify-ir claims.ir.json
python3 tools/egl.py "$demo" --facts "$(cat examples/compiler/claims.case.json)"
python3 tools/egl.py "$demo"
~~~

접수된 출원에서 1항은 신규성 부정, 2항은 인정으로 주어졌다. 이 예제의 R1만 발동하며 출력은 항1/심사관/검토/의무다. 1항 판단만 null로 바꾸면 R1은 미상이고 R2는 여전히 거짓이다. 이 규칙은 실행 예시이며 법적 판단을 제공하지 않는다.

- `객체 출원A 출원 | S01`을 먼저 선언하고 `객체 항1 청구항 출원A | S02`로 연결한다. 객체 ID는 모델 전체에서 고유하다. 청구항 번호와 객체 ID는 별개다. 번호의 유일성은 검사하지 않는다.
- `필드 항1.번호 : 정수 번호 | S02`처럼 경로·타입·정의·근거를 쓴다. 규칙의 범위 자리에 객체 ID를 쓰면 조건·예외·필요 요건에서 자신과 소속 출원 필드만 읽을 수 있다. 전역 사실은 공유하며 제약은 모델 전체에 적용된다. 청구항별 판단을 전역 사실에 넣지 않는다.
- `판단 항1.신규성 : 열거(인정,부정) 전문가 판단 | S02`는 전문가 입력이다. 일반 필드는 값만, 판단은 `{"value":"부정","evidence":"가상 검토서 1"}`처럼 값과 비어 있지 않은 근거를 함께 준다. 판단 근거는 expertEvidence에 경로별로 보존한다. 근거의 타당성은 사람이 확인한다.
- 모든 객체 필드의 키가 필요하다. 판단을 포함해 미상이면 값 전체를 null로 둔다. 키 누락, 타입 오류, 열거 범위 오류, 근거 누락은 실행 오류다. 정수는 JSON 정수만 받으며 true나 1.0은 거부한다. 열거값은 서로 다른 식별자 둘 이상을 공백 없이 나열하고 입력에는 해당 문자열을 쓴다.
- 전역 사실에도 `사실 수 : 정수 개수`처럼 타입을 붙일 수 있다. 정수와 열거형은 `수=-1`, `항1.신규성=부정`처럼 상수와의 동등 비교만 지원한다. 미상과의 비교는 미상이다. 논리값은 직접 사용한다.

객체 또는 논리 외 타입이 있으면 IR 2.1을 생성한다. objects에 ID·종류·소속 출원, facts에 타입과 필드별 objectId·field·expert를 기록한다. 객체와 필드는 규칙과 같은 방식으로 S번호와 선언·근거 위치를 보존한다. EQ 노드는 사실 인덱스와 비교 상수를 갖는다.

기본 검사는 논리 두 값, 열거의 모든 값, 정수별 비교 상수와 그 밖의 대표값 하나를 조합한다. 동등 비교만 있어 같은 그룹의 입력은 모든 조건에서 같은 결과를 낸다. 예제의 32개 조합은 실제 사례 수가 아니다. 제약을 만족하는 조합에서 발동하지 못하는 규칙과 같은 범위·주체·행위의 금지와 의무·허용·재량 충돌을 검사한다. firstWitness의 가상 입력을 --facts에 넘겨 충돌을 재현한다. 제약을 만족하는 조합이 없으면 OUTSIDE다. 전체 검사 또는 미상 제약의 보완 탐색이 16,384조합을 넘으면 UNKNOWN이다. IR 2.1에서는 --checks, --compare, --target을 지원하지 않는다.
