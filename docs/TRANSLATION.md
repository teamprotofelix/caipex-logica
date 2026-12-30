# 한국어 심사기준을 EGL로 옮기는 방법

[CHATGPT.md](../CHATGPT.md)에서 작업 모드를 고른 뒤 이 절차를 사용한다.
[요청 예시](../prompts/translation.md)와 [작성표](../templates/translation.md)는 복사해 비공개 작업 폴더에서 채운다.
문장 해석은 작성자가 담당한다. 검사는 작성한 파일 간의 연결과 가상 사건의 결과를 다룬다.

## 한 문장부터 시작하기

가상 원문 “신청이 접수되면 담당자는 일자를 기록해야 한다.”를 물리 1쪽에서 읽었다고 하자.
모델 작성 전에 접수 참이면 기록 의무가 생기고, 거짓이면 이 규칙은 발동하지 않으며, 미상이면 발동도 미상이라고 적는다.
신청인은 접수된 신청의 당사자를 가리키는 보완 가정이다. 접수 처리를 수행하는 주체는 원문에서 확인되지 않는다.
다음 네 파일을 private/first 아래에 저장하면 연결 검사를 실행할 수 있다.

**source-map.jsonl**

```jsonl
{"unitId":"S01","pages":{"start":1,"end":1},"printed":"1","section":"접수","item":"1","quote":"신청이 접수되면 담당자는 일자를 기록해야 한다.","location":"1행","kind":"규범","method":"가상 텍스트","factIds":["F1"],"ruleIds":["A1"],"interpretationIds":["A"],"role":"조건과 의무","excludedReason":null}
```

**facts.json**

```json
[{"factId":"F1","name":"접수","definition":"해당 신청이 접수됨","actor":"신청인","target":"동일 신청","unit":"건","event":"접수","time":"판단 시점","unitIds":["S01"],"aliases":[],"unknownPolicy":"preserve","expertInput":false}]
```

**models/A/main.egl**

```text
EGL 0.1 접수예제
사실 접수 해당 신청이 접수됨
규칙 A1 건 담당자 | 접수 | - | 의무 일자기록 | S01
```

**progress.json**

```json
{"sourceId":"접수예제","done":[{"start":1,"end":1}],"partial":[],"blocked":[],"pending":[],"units":{"S01":"done"},"previous":null,"following":null,"unresolved":[],"next":null,"dictionaryVersion":"1"}
```

저장소 루트에서 Python 3.10 이상을 사용한다. jsonschema 설치는 개발 환경용이며 키트에서는 생략한다.

```sh
python3 -m pip install -r schema/requirements-test.txt
python3 -m tools.source_map private/first
python3 tools/egl.py private/first/models/A/main.egl --ir
python3 tools/egl.py private/first/models/A/main.egl --facts '{"접수":true}'
```

위 예제의 마지막 출력에서 activation.A1은 true다. 실제 자료라면 원본 식별값과 판본, 요청 범위도 별도로 기록한다.
[산출물 계약](OUTPUT_CONTRACT.md)의 전체 파일 가운데 이 검사는 네 종류만 읽는다.

## 원문 대응표와 사전

1. PDF 물리 쪽은 1부터 센다. 인쇄 쪽과 구별하고 판본·개정일·시행일을 확인한다. 누락되면 임의로 보완하지 않는다.
   페이지를 넘는 문장은 시작 위치에 한 번만 귀속하고 pages.end에 마지막 쪽을 쓴다. 판독 실패 시 확인 가능한 위치를 진행표에 보류로 남기고 인용을 지어내지 않는다.
2. 표의 제목, 머리글, 각 행과 각주를 별개 단위로 둔다. 표 이미지를 확인하고 공통 요건과 주체를 각 행에 적용한다.
   참조문과 참조 대상의 근거를 구별한다. 직접 확인하지 못한 조문은 unresolved에 둔다. 정의·판례·교육 예시는 별도 근거가 있어야 일반 규칙으로 옮긴다.
3. 같은 대상과 시점에 같은 뜻이면 사실명을 재사용한다. 별칭은 aliases에 적는다.
   factIds와 unitIds는 서로의 근거를 가리킨다. 생략된 주체와 시점을 복원한 이유는 role이나 작성표에 명시한다.
   정성 판단은 expertInput을 true로 두고 외부 입력 전까지 미상으로 둔다.
4. 한 규칙이 여러 단위에 의존하면 S번호를 공백으로 구분한다. ruleIds와 interpretationIds에 해당 규칙과 해석 폴더 이름을 넣는다.
   미변환 단위는 두 배열을 비우고 excludedReason을 적는다. 정의처럼 검토를 끝낸 항목과 인용 미확인으로 보류한 항목은 진행표에서 구별한다.

## 의미 검토

- “A하려면 B가 필요하다”는 A를 조건으로 두고 효과에 필요 B를 쓴다. B만으로 A의 허용을 도출하지 않는다.
  “각각”은 대상별로 필요 규칙을 나눈다. 대상 수가 가변적이면 개별 인스턴스와 공집합 처리 근거를 기록한다.
- 단서가 수정하는 규칙을 먼저 고른다. 예외 E와 재예외 F의 제외식은 ALL(E,NOT(F))이다. 독립 허용은 별도 규칙으로 남긴다.
- 기준 사건, 날짜 포함 여부와 연장 사유를 사실 정의에 적고 경계 직전·당일·직후를 대조한다. 날짜 계산 결과는 외부 입력이다.
- 접속사 결합이나 “할 수 있다”의 강도가 불분명하면 한 해석으로 단정하지 않는다. 독립 모델마다 모든 사실을 선언하고 다른 규칙 ID를 쓴다.
  모델별로 원문을 보지 않고 규칙을 다시 풀어 쓴 다음 최초 판단표와 대조한다. 틀린 초안과 변경 이유는 별도 기록한다.
- [EGL 문법](EGL.md)에 따라 파싱한다. 입력 사실이 다른 사건에서 섞이지 않았는지 확인한다. 원문에 없는 가정을 제약으로 고정하지 않는다.

## 검사 결과 읽기

```sh
python3 -m tools.source_map examples/translation
python3 -m unittest discover -s tests -p test_translation.py -v
```

연결 검사 성공은 종료값 0, 파일·구문·참조 오류는 2다. excluded가 미변환 목록이다.
Attribution 시험은 위치, 인용, 정의와 양방향 근거를 대조한다. TranslationMeaning 시험은 [가상 판단표](../examples/translation/README.md)에 정한 의미를 별도로 평가한다.
CLI는 임의 원문의 인용 정확성이나 누락 문장, 법적 의미를 판정할 수 없어 semanticReview를 NOT_RUN으로 출력한다.
전체 페이지 배정과 재개 무결성은 후속 단계에서 다룬다.

## 원문 목록 대조

P09는 번역자가 PDF를 읽을 때 먼저 만든 **원문 목록**과 변환 후 대응표, 진행 상태, 실제 EGL을 대조한다. 기존 [가상 원문](../examples/translation/source.txt)과 [진행표](../examples/translation/progress.json)를 함께 연다. 다음 두 항목은 표와 각주의 연결 예다.

~~~json
[
  {"unitId":"S03","pages":{"start":1,"end":1},"printed":"가1","location":"3행","kind":"판단표","cell":{"table":"표 1","row":1,"column":2},"parentId":"S02"},
  {"unitId":"S05","pages":{"start":1,"end":1},"printed":"가1","location":"5행","kind":"각주","parentId":"S03"}
]
~~~

1. 변환 전에 요청 범위의 모든 단위를 progress.json의 inventory 배열에 입력한다. 원문을 보며 목록을 별도 보존하고, 판독이 끝난 뒤 다시 대조한다. 원문 단위마다 고유 S번호, 물리 쪽 범위, 인쇄 쪽, 세부 위치, 유형을 기록한다. 인쇄 쪽을 알 수 없으면 사유를 명시한다. 빈 쪽도 확인한 경우 제외 근거를 둔다.
2. 판단표·표행·표셀은 표 식별자와 1부터 시작하는 행·열을 cell에 기록한다. 같은 쪽·표·행·열은 한 번만 등록한다. 한 행 전체를 묶으면 기준 열을 정하고 location에 범위를 적는다. 표제나 상위 조항에 연결할 때 parentId를 사용한다. 단서·각주·예외·재예외의 귀속은 필수다. 일반 단위는 같은 쪽 안에서 location을 세분한다.
3. 판독하지 못한 표나 인용 자료도 목록에 유지한다. holdReason에 사유를 쓰고 units에 blocked, partial 또는 pending을 기록한다. 해결 후 근거를 확인하고 보류 사유를 해제한다. 미판독 내용을 인용문으로 만들어 넣지 않는다.
4. 아래 명령으로 검사한다. 종료값 0은 목록 대조 완료, 3은 부분 처리 또는 목록 없음(NOT_RUN), 2는 파일·형식 오류다. --audit 없이 실행하면 기존 연결 검사만 수행한다.

~~~sh
python3 tools/source_map.py examples/translation --audit
~~~

missing은 대응표에서 사라진 ID, unexpected는 목록 밖 ID, uncoveredPages는 목록이 덮지 않는 진행표 쪽 범위다. duplicates는 ID와 위치 중복, orphanRules는 원문과 양방향으로 연결되지 않은 규칙이다. rules에서 모델과 규칙별 단위 ID를 찾고 inventory에서 PDF 위치·귀속을 확인한다. problems 및 linkError도 해결한다.

형식화율과 제외율의 분모는 목록의 고유 단위 수다. 분자는 각각 검증 가능한 규칙 연결 단위와 제외 근거가 있는 단위다. 보류·누락·중복·위치 오류와 잘못된 상위 단위의 영향은 별도 처리한다. 예제는 9/14, 4/14이며 S14는 보류다. 전부 제외해도 완료되지 않는다.

목록 자체에 빠진 문장이나 잘못 적은 셀 위치, 원문 해석의 타당성은 PDF와 직접 대조해야 한다. 이 검사는 원문 PDF를 자동 판독하지 않는다. 구형 묶음은 목록이 없으므로 기존 처리 상태가 complete여도 목록 대조 결과는 미실시다.
