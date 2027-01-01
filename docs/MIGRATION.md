# EGL 0.2 이관과 진단 묶음 · P34

저장소 또는 공개 키트의 루트에서 Python 3.10 이상을 사용한다. 예제 경로는 모두 상대 경로다. 실행마다 새 출력 경로를 선택한다. 원문, 이전 묶음과 변환 결과를 따로 보관한다.

| 입력 | review 결과 | 검증 범위 |
|---|---|---|
| 기존 EGL 0.1 번역 폴더 | formatVersion 0.2 | 기존 질문·번역 대조와 구판 재생 |
| EGL 0.2 논리 모델 번역 폴더 | formatVersion 0.3 | 원문 대응표·사실 사전·진행표·질문, IR v2, 위치 색인 |
| EGL 0.2 비절차 파일과 선택적 사건 JSON | egl-analysis-1 | IR v2~2.6의 단일 모델 검사, 반례 재실행과 사건별 판정 |
| EGL 0.2 절차와 사건 기록 또는 탐색 질문 | egl-analysis-1 | IR 2.7 [사건 재생](PROCEDURE.md) 또는 [한도 내 경로 탐색](TEMPORAL.md) |

### 번역 폴더 이관

~~~sh
python3 tools/logica.py migrate --input tests/fixtures/review/basic --out private/input02
python3 tools/source_map.py private/input02
python3 tools/logica.py review --input private/input02 --out private/mapped
python3 tools/logica.py validate --bundle private/mapped
python3 tools/logica.py replay --bundle private/mapped
python3 tools/logica.py pack --bundle private/mapped --out private/mapped.zip
~~~

migrate에는 분석 결과 폴더 대신 검토 전 번역 입력 폴더를 준다. 원문 대응표와 사실 사전, 질문·진행표를 보존하고 모든 모델을 메모리에서 대조한 다음 새 폴더를 만든다. 모델 하나만 변환할 때는 다음처럼 쓴다.

~~~sh
python3 tools/logica.py migrate --input tests/fixtures/review/basic/models/A/main.egl --out private/main02.egl
python3 tools/egl.py private/main02.egl --verify-ir private/mapped/ir/A/main.json
~~~

- 입력은 EGL 0.1이다. 판본명, 규칙 ID, 물리 행, 사실 정의, 조건·예외·제약 구조, 효과와 근거를 비교한다. 정의가 콜론으로 시작하면 논리 타입을 명시해 기존 정의 문자를 보존한다. 출력은 UTF-8이며 BOM은 생략한다.
- 구판 파서와 새 컴파일러의 논리 구조를 대조하고 14개 이하 이진 사실의 모든 완전 입력을 비교한다. 허용·배제 여부와 제약, 발동, 출력별 규칙 ID, 원문 근거가 일치해야 MATCH다. attempted는 전체 입력 수, allowed는 허용 수다. 변환 기록 JSON은 표준 출력으로 제공한다.
- 차이, 한도 초과, 허용 사건 0건, 판본 혼합, S번호 누락은 종료값 2로 중단한다. 원문을 확인하고 별도 사본에 실제 S번호를 연결한 뒤 다시 실행한다. 자유 형식 근거만 있는 examples/notice.egl은 구판 회귀용으로 유지한다. 번역 정확성은 별도 검토한다.
- 0.3은 논리 IR을 기존 질문 검증기에 전달한다. 구간 통합은 0.1을 유지한다. 확장 타입을 구판의 이진 질문으로 축소하지 않는다.

### 확장 기능을 포함한 단일 모델

~~~sh
python3 tools/logica.py review --input examples/compiler/modalities.egl --case examples/compiler/modalities.case.json --out private/modal
python3 tools/logica.py validate --bundle private/modal
python3 tools/logica.py replay --bundle private/modal
python3 tools/logica.py pack --bundle private/modal --out private/modal.zip
~~~

[제출 예제](../examples/compiler/modalities.egl)의 전수 검사에서는 신청이 참, 기제출이 거짓, 제한이 참일 때 R1과 R3이 충돌한다. [별도 입력](../examples/compiler/modalities.case.json)은 기제출이 참이므로 같은 충돌이 없다. 두 결과를 구분한다.

- --case는 사실명 또는 객체 경로를 키로 갖는 JSON 파일이다. 생략하면 전체 검사만 수행한다. 지정 사건은 run.json의 caseResult에서 확인한다. 전체 검사의 첫 반례와 지정 사건에서 관측된 충돌은 별도 기록이다.
- CANDIDATE는 모델 반례, CASE는 지정 사건의 관측, UNKNOWN은 보류다. 진단 ID → 반례 ID → 실행 결과 → 규칙 ID와 행·열 → S번호를 따라간다. 발동 불가 규칙은 run.json의 unreachable에서 확인한다.
- 날짜 전수 탐색 미지원, 제약 모순, 조합 한도, 미확정 우선관계와 사건 미상 등은 partial로 보고한다. 종료값 3에서도 묶음을 검사하고 재생·포장할 수 있다. complete는 요청한 모델 검사 범위만 가리킨다. 원문 사전·PDF 연결과 법적 해석까지 확인한 것은 아니다.
- 파일 모드는 준비된 폴더의 checks.json, 번역 감사, 해석 간 비교를 실행하지 않는다. 원문 인용·물리 쪽수는 별도 대응표로 검토한다. 실제 자료가 없으면 가상 예제를 실사용 결과로 보고하지 않는다.

### 해시와 재현

원본 SHA-256은 파일의 바이트를 사용한다. IR은 UTF-8 JSON, 객체 키 정렬, 배열 순서 유지, 비ASCII 문자 보존, 불필요한 공백 제거와 마지막 LF 하나를 기준으로 해시한다. 행·열과 근거도 해시 대상이다. --verify-ir은 키 순서와 공백 차이를 허용하고 원본에서 재컴파일한 결과의 해시를 반환한다. 묶음에 저장되는 IR 파일은 정규 바이트까지 일치해야 한다. 해시는 서명이 아니므로 신뢰하는 입력도 별도로 보관한다.

압축을 푼 폴더에서 replay를 실행하면 저장 IR이나 묶음 내 명령을 실행하지 않고 EGL을 다시 컴파일한다. pack은 재생 성공 후에만 새 ZIP을 쓴다. 분석 묶음에는 원문과 사건 값이 포함될 수 있으므로 공개 저장소에 커밋하지 않는다.
