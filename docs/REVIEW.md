# LOGICA 0.2 · 분석 묶음 실행

[ChatGPT 작성 절차](TRANSLATION.md)로 만든 파일을 검토한다. PDF 판독, 자연어 해석, 원문 진위 확인, 법률 판단은 수행하지 않는다.
EGL 0.2는 [P23 이관과 단일 모델 검토](MIGRATION.md)를 확인한다.
Python 3.10 이상에서 저장소 루트로 이동한다. 개발 환경에서는 jsonschema(MIT)를 설치한다. 오프라인 키트에서는 설치 명령을 생략한다. 동봉한 전용 검증기로 같은 예제를 실행할 수 있다.

~~~sh
python3 -m pip install -r schema/requirements-test.txt
python3 tools/logica.py review --input tests/fixtures/review/basic --out private/run01
python3 tools/logica.py validate --bundle private/run01
python3 tools/logica.py replay --bundle private/run01
python3 tools/logica.py pack --bundle private/run01 --out private/run01.zip
~~~

예제의 report.md에서 Q1 원안은 4개 사건 중 접수·철회가 모두 참인 사건에 기록 의무와 금지가 함께 발동한다.
Q2는 철회를 의무의 예외로 두는 가정이다. 같은 4개 사건에서 충돌은 0건이다. Q3은 두 모델을 비교해 출력 변화 1건을 보여 준다.
두 규칙 모두 같은 가상 원문에 근거하며 실제 적용할 해석은 전문가 미확인이다. 원본과 수정본은 각각 A와 B 모델로 보존한다.

## 입력 폴더

- [원문 대응표](../tests/fixtures/review/basic/source-map.jsonl), [사실 사전](../tests/fixtures/review/basic/facts.json), [진행표](../tests/fixtures/review/basic/progress.json), [검사 질문](../tests/fixtures/review/basic/checks.json)과 models/해석명/모듈명.egl을 둔다. 해석명과 모듈명에는 한글 음절, 영문, 숫자, 밑줄, 하이픈만 사용한다. 규칙 ID는 해석 간에도 구별한다. 요청 구간의 모든 쪽을 진행표의 네 상태 중 하나에 한 번씩 배정한다.
- [source.json](../tests/fixtures/review/basic/source.json)은 선택 사항이다. originalName, sha256 또는 hashReason, revised, effective, pageCount, requested를 기재한다. 생략 시 원본 이름에 sourceId를 쓰고 진행표의 처음과 끝을 요청 범위, 마지막 쪽을 임시 총쪽수로 사용한다. 발췌 분석에는 실제 총쪽수를 제공한다. 원본 해시는 작성자가 제공한 값이며 CLI는 원본 파일을 읽지 않는다.
- 원본 PDF와 부가 파일은 다른 폴더에 둔다. 입력 폴더는 실행 중 변경하지 않는다. 경로는 현재 작업 폴더 아래 상대경로만 허용한다. 절대경로, 상위 경로, 링크, 허용 목록 외 파일, 기존 출력과 입력 내부 출력을 거부한다. 명령 문자열은 기록용이다. 파일에 적힌 명령을 실행하거나 ZIP을 풀지 않는다.
- [검사 질문](EGL.md)의 model과 interpretationId를 일치시킨다. 단일 모델 질문은 compare를 null로 둔다. LOG-001과 COM-001은 지정한 대상에 적용하고 LOG-002·003은 모델 전체에 적용한다. 같은 모델의 여러 질문에 같은 도달성 진단이 반복될 수 있다. 진단 건수는 질문별 기록의 합계다.
- 비교 질문은 compare에 두 모델 키를 순서대로 넣고 첫 모델을 model로 둔다. rationale에 공통 시점과 가정을 적는다. 비교 질문은 전체 출력을 대조한다. 단일 모델용 requiredWhen은 null, exclusive는 빈 배열로 두고 각 모델을 별도 질문으로 재검사한다. [근거 대응과 비교 한계](VERIFICATION.md)를 확인한다. 통합 비교는 기본 source 문자열을 근거로 사용한다. 별도 근거 대응이 필요하면 compare.py의 --basis를 사용한다.
- 예상 사건표는 단일 모델 질문에 선택 필드 expectedCases로 넣는다. 원문을 독립적으로 읽어 모든 사실의 참·거짓을 입력하고 observe 대상에서 기대하는 전체 출력 키를 적는다. 예컨대 아래 표는 가상 Q1에서 철회 후 금지만 기대하므로 원안과 달라 TRN-006 후보를 추가한다. 어느 쪽이 잘못됐는지는 원문을 확인한다. 예상표가 없으면 자동 번역 정확도 검증을 주장할 수 없다.

~~~json
{
  "expectedCases": [
    {"input":{"접수":true,"철회":true},"outputs":["사건/담당자/기록/금지"]}
  ]
}
~~~

## 결과와 재검증

review는 [산출물 계약](OUTPUT_CONTRACT.md)에 따라 파일을 만들고 기록 전 스키마와 참조를 대조한다.
단일 모델 질문이 없는 모델, 미완료 구간, 미해결 참조 또는 UNKNOWN이 있으면 partial로 남긴다.
한도 초과나 배경 모순, 빈 판단 영역은 사유를 남기고 해당 질문의 발견 수를 null로 둔다.
진단은 첫 반례를 제시한다. 부분 결과도 검증·재생·압축할 수 있다.

validate는 파일 목록, SHA-256, 스키마, 원문·규칙·증거 참조, EGL 재파싱 결과와 IR을 검사한다.
replay는 P05에서 생성한 묶음의 질문을 다시 실행해 실행 기록, 진단, 증거와 보고서를 대조한다.
activationSha256은 허용 입력과 발동 규칙을 포함하는 출력 열의 요약값이다. 비교에서는 전후 출력을 모두 포함한다.
재생은 원래 runId와 기록된 커밋을 사용한다. 같은 버전의 코드와 템플릿을 사용해야 한다.
pack은 재생을 통과한 파일만 ZIP 루트에 쓴다. 해시는 자체 일관성 검사이며 발행자 인증을 제공하지 않는다.

| 종료값 | 의미 |
|---|---|
| 0 | 요청 처리 완료. 진단 발견도 가능하다. |
| 1 | 내부 오류 |
| 2 | 파일·구문·참조 오류 또는 재생 불일치 |
| 3 | 부분 처리 또는 검증 한계. 생성 파일과 사유를 확인한다. |

깨진 입력과 파일 누락은 표준 오류의 JSON reason에 기록한다. 명령행 인수 형식 오류는 사용법과 함께 표시된다.
필요하면 표준 오류를 비공개 로그에 보관한다. 재실행할 때는 새 출력 경로를 쓴다.

## P09 원문 대조

새 입력은 [원문 목록](TRANSLATION.md)을 먼저 작성한다. review 전에 `python3 tools/source_map.py 입력폴더 --audit`로 누락·중복·고아 규칙 목록을 확인한다. 원문 항목이 사라져도 남은 연결이 유효하면 review는 partial과 종료값 3을 반환한다. EGL·사전·질문의 참조가 끊긴 입력은 기존대로 거부하므로 먼저 복구한다.

목록이 있으면 report.md에 목록 기준 형식화율·제외율, 위치와 귀속, 규칙별 근거가 표시된다. validate는 완료 상태를 재계산하고 replay는 보고서를 다시 만든다. 목록 없는 기존 P05 묶음의 재생 형식은 유지한다.

## P10 번역 검토 결과

[번역 검토](TRANSLATION.md) 가정을 포함한 입력은 `python3 tools/source_map.py 입력폴더 --translation`으로 먼저 점검한다. 종료값 0은 지정한 대조 완료, 3은 부분 처리, 2는 형식·참조 오류다. 원문 연결 오류는 가능한 후보와 함께 linkError로 표시될 수 있다. 끊어진 참조는 review 전에 복구한다.

progress.json에 translationChecks가 있으면 review 실행 시 translation-audit.json에 규칙별 가정과 실제 출력 차이를 저장한다. report.md는 번역 후보를 checks.json의 진단 수와 분리한다. validate는 대조 결과를 다시 계산하고 replay는 보고서까지 재생한다. pack은 검증된 번역 대조 결과도 포함한다. 원문 미확인이나 열거 불가가 남으면 partial이다. 지정된 비교에 후보가 있다는 사실만으로 처리가 중단되지는 않는다. 기존 입력에는 새 파일이 필요 없다.

## P11 질문별 독립 탐색

[독립 탐색](EGL.md)을 켜도 review, validate, replay, pack 명령은 동일하다. 해당 질문은 run.json의 domain에 판단에 필요한 사실·규칙, 배경 집합별 허용 수, 실제 검사한 부분 할당 수와 재생한 첫 반례 수를 기록한다. 보고서에서 전체 사건으로 환산한 수와 실제 검사량을 구분한다.

반례의 모든 사실과 발동 내역은 전체 모델 기준이다. validate는 독립 탐색의 범위·계수·상태를 다시 계산하고, replay는 반례·진단·보고서까지 대조한다. 한도 초과로 결론을 얻지 못한 질문은 UNKNOWN이며 발견 수가 null이고 묶음은 partial이다. 질문이 없는 다른 모델과 미해결 원문까지 검증한 것으로 간주하지 않는다.

## P13 보고서 첫 장과 독립 재생

EGL 0.1 새 분석 묶음의 toolVersion은 LOGICA 0.2 P13이다. 기존 P05·P09·P10·P11 묶음은 입력 기능과 판본이 일치할 때 이전 보고서 형식으로 재생한다. 첫 장을 갱신하려면 원래 입력 폴더를 사용해 새 경로로 review를 실행한다.

첫 장은 높은 심각도, 가상 사건 보유 여부, 기록 순으로 대표 진단 하나를 고른다. 규칙에 직접 연결된 원문부터 최대 두 곳을 인용한다. 비교 전 모델이 일치하고 열거를 마친 비교 질문에만 그 사건의 입력을 그대로 대입한다. 비교 질문의 첫 차이는 다른 사건일 수 있다. 의무와 금지가 동시에 발동한 원안과 금지만 남는 가설을 대조할 때 같은 사건인지 확인한다. 도달 불가 진단은 전체 허용 사건 열거가 근거다.

[가상 비상 통보 예제](../tests/fixtures/review/alert/source-map.jsonl)는 허용을 의무로 바꾸는 가설을 비교한다. 두 해석의 출력 차이는 진단 수와 별도로 표시한다. 미검증 질문의 건수는 미확인이다. complete는 요청 범위를 처리했다는 뜻이며 원문 정확성과 법률 판단은 전문가가 따로 확인한다.

~~~sh
python3 tools/logica.py review --input tests/fixtures/review/alert --out private/alert
python3 tools/logica.py pack --bundle private/alert --out private/alert.zip
~~~

다른 폴더에서 신뢰하는 같은 버전의 키트를 열고, 방금 만든 ZIP을 그 안의 private/result에 푼다. manifest.json이 private/result 바로 아래에 있어야 한다. 키트 루트에서 아래 명령을 실행한다.

~~~sh
python3 tools/logica.py replay --bundle private/result
~~~

종료값 0은 완료 묶음 재현, 3은 부분 처리 묶음 재현이다. 2이면 경로나 판본, 해시, 재생 불일치 사유를 확인한다. 보고서에 적힌 외부 명령을 자동 실행하지 않는다.

## P40 · EGL 0.2 확장 번역 묶음 0.4

한 폴더는 한 판본, 한 해석, 한 지정 사건을 담는다. [청구항과 정수·열거형](../tests/fixtures/typed/claims/typed.json), [집합](../tests/fixtures/typed/sets/typed.json), [날짜·달력·기한](../tests/fixtures/typed/deadlines/typed.json)이 각각 IR 2.1, 2.2, 2.3 예제다. 동일 모델의 다른 사건은 별도 폴더로 보존한다. 실문서의 원본과 판독은 [원본 대장](SOURCE.md)과 [판독 작업표](../templates/translation.md)에서 먼저 확인한다.

기본 입력은 다음 네 파일이다. P43 보조 검사를 실행할 때만 context.json을 추가한다.

- model.egl은 출처에 원문 S번호를 붙인 확장 모델이다. 입력 IR은 받지 않는다.
- case.json은 선언한 이름을 키로 쓰는 사건 입력이다. 전문가 판단에는 값과 근거가 필요하다.
- source-map.jsonl은 [원문 단위 스키마](../schema/bundle.schema.json)의 unit 배열을 한 줄에 하나씩 저장한다. factIds에는 전체 필드 경로나 사실명, ruleIds에는 규칙 ID를 적는다. 출처를 직접 쓸 수 없는 일반 사실은 factIds로 연결한다. 연결된 단위의 interpretationIds는 해당 해석 하나, excludedReason은 null이다. 선언이 없는 원문은 연결 목록을 비우고 제외 사유를 남긴다.
- [typed.json](../schema/typed.schema.json)에는 formatVersion 0.4, edition, interpretationId, caseId, irVersion, types, inputs가 필요하다. types는 모든 사실·필드 이름별 boolean, integer, enum, date 중 하나다. inputs는 위 세 파일의 저장 바이트별 SHA-256이다. 줄바꿈도 해시에 반영된다. 신뢰한 입력을 검토 결과와 따로 보존한다.

~~~sh
python3 tools/logica.py review --input tests/fixtures/typed/claims --out private/claims40
python3 tools/logica.py validate --bundle private/claims40 --trusted tests/fixtures/typed/claims
python3 tools/logica.py replay --bundle private/claims40 --trusted tests/fixtures/typed/claims
python3 tools/logica.py pack --bundle private/claims40 --trusted tests/fixtures/typed/claims --out private/claims40.zip
~~~

review에 --evidence를 추가하면 반례 근거도 포함한다. 예제에서 claims를 sets 또는 deadlines로 바꾸어 실행할 수 있다. deadlines의 지정 사건은 마감일을 2024-03-04로 계산하지만 전체 날짜 탐색은 지원하지 않아 partial(종료 3)을 유지한다. 종료 2는 입력·검증 실패다.

**역추적**　trace.json의 byUnit에서 S번호를 찾으면 ir.json의 JSON 포인터 목록이 나온다. declarations의 같은 포인터에서 model.egl 행·열과 원문 S번호, 지정 사건 관측값을 확인한다. 예를 들어 claims의 S02는 /facts/2를 통해 항1.신규성의 열거형 판단 및 근거와 연결된다. /rules/0은 같은 사건에서 R1의 발동과 출력을 보여준다. 집합은 수량 평가 내역, 달력은 관련 기한, 기한은 계산 결과를 보존한다. 제약 밖 사건과 미확정 결과는 run.json의 caseResult와 함께 읽는다. byUnit은 선언 연결이며 모든 연결이 최종 판단의 원인이라는 의미는 아니다.

검증·재생·포장 시 소스로부터 IR과 사건 결과, 추적표, 보고서 및 해시를 다시 생성해 비교한다. --trusted를 생략하면 묶음 내부의 일관성만 확인한다. 원문과 해시를 함께 바꾸고 모든 결과를 다시 생성한 경우에는 별도 보관한 최초 입력이 필요하다. 이 절차는 PDF 자체의 진위나 인용문의 의미를 판정하지 않는다.

기존 0.2·0.3 번역 폴더와 egl-analysis-1 단일 모델에는 기존 실행 경로를 사용한다. IR 2.4 이상의 단일 모델은 기존 review --input 모델.egl 경로에서 검토한다.

## P41 · 지정 사건의 도출·예외·양태

위 명령의 claims를 [derived](../tests/fixtures/typed/derived/model.egl), [exceptions](../tests/fixtures/typed/exceptions/model.egl), [modalities](../tests/fixtures/typed/modalities/model.egl)로 바꿔 실행한다. IR 2.4~2.6에도 같은 입력 네 파일을 쓴다. 행위의 factIds는 행위 선언의 S번호와 일치시킨다. 도출 ID와 예외 관계는 선언의 S번호로 자동 연결하므로 ruleIds에는 규칙만 적는다.

1. trace.json의 effects에서 효과별 최종 규칙 포인터를 찾는다. declarations에서 원문 S번호와 선언 위치를 확인한다. 지정 사건의 경로이며 전체 탐색 반례는 witnesses.jsonl에서 별도로 확인한다.
2. observation.when과 unless가 가리키는 nodes의 inputs를 따라간다. 도출 노드는 각 절의 조건, 결론 방향과 발동을 보존한다. 상충 도출, 조건 미상, 발동 근거 없음은 모두 값이 null일 수 있다. derived에서는 실제 통지기록이 미상이어서 후속검토가 미확정이며 종료값은 3이다.
3. local은 자체 조건, eligible은 상위 조건을 반영한 적용 가능성, active는 우선관계를 적용한 결과다. relations에서 대체 규칙과 대상, 억제 여부를 확인한다. exceptions의 R3는 R2를 억제하고 R1과 같은 효과를 자신의 근거로 출력한다. 근거가 없는 관계(-)는 S번호를 부여하지 않고 별도 표시한다.
4. context에서 범위·주체·행위·대상·시점 및 방향과 양태를 확인한다. 서로 다른 대상이나 시점의 규칙은 동일 맥락의 충돌로 집계하지 않는다. 제약 밖이면 규칙 발동은 미평가다. 이 경로는 모델의 계산을 설명하며 최소 원인이나 법적 타당성을 증명하지 않는다.

IR 2.1~2.3은 P40의 출력 형식을 유지한다. 2.7 절차 모델은 아래 P42 경로도 지원한다.

## P42 · 절차 원문과 유한 경로

IR 2.7의 case.json에는 [절차 기록](PROCEDURE.md)의 facts와 events 또는 [유한 탐색](TEMPORAL.md)의 facts와 temporal을 넣는다. 상태·사건·초기·종료·전이는 model.egl의 S번호로 연결한다. 질문의 unitId도 원문 대응표에 있어야 한다. 질문만 뒷받침하는 단위에는 interpretationIds를 적고 excludedReason을 null로 둔다.

~~~sh
python3 tools/logica.py review --input tests/fixtures/typed/procedure --out private/record42 --evidence
python3 tools/logica.py replay --bundle private/record42 --trusted tests/fixtures/typed/procedure
python3 tools/logica.py review --input tests/fixtures/typed/temporal --out private/search42 --evidence
python3 tools/logica.py replay --bundle private/search42 --trusted tests/fixtures/typed/temporal
~~~

첫 두 명령의 정상 기록은 종료 0이다. 뒤 두 명령은 선행 누락과 교착을 발견하고도 순환 경로에서 깊이 한도에 이르므로 partial(종료 3)이다. 종료 2는 입력·검증 오류다.

trace.json의 caseStatus는 규칙의 제약 적합성이다. procedure.status는 기록 또는 탐색 결과다. RECORD에는 입력한 사건의 경로, SEARCH에는 재생한 반례와 최초 종결 예시가 들어간다. paths의 pointers를 순서대로 declarations에서 조회하면 원문 S번호와 행·열을 확인할 수 있다. 거부된 전이 후보와 교착 상태의 출구도 근거에 포함되므로 실제 통과한 전이는 run.json의 steps 또는 witnesses.jsonl에서 확인한다. checksByUnit은 질문 ID를 연결한다. 미도달 질문과 탐색 한도는 unexercised, reasons로 보고한다.

## P43 · 개념·인용·개정 검토

[합성 입력](../tests/fixtures/typed/context/context.json)의 자료 구조를 참고한다. 기본 0.4 입력에 context.json을 추가하면 review·validate·replay·pack에서 보조 검사를 재계산한다. 예제는 동명 용어, 미승인 동의어, 삭제·이동 조문이 있어 종료 3이다.

~~~sh
python3 tools/logica.py review --input tests/fixtures/typed/context --out private/demo43 --evidence
python3 tools/logica.py replay --bundle private/demo43 --trusted tests/fixtures/typed/context
python3 tools/logica.py pack --bundle private/demo43 --trusted tests/fixtures/typed/context --out private/demo43.zip
~~~

1. binding은 typed.json의 edition, interpretationId, caseId와 inputs를 복사한다. 이때 inputs에는 model.egl, source-map.jsonl, case.json의 SHA-256만 넣는다. context.json을 저장한 뒤 그 해시를 typed.json의 inputs에 추가한다.
2. 아래 세 항목 중 자료가 있는 것만 추가한다. 생략한 검사는 notRun에 남는다. 이전에 저장한 context-review.json 전체를 expected에 선택적으로 넣으면 재계산 결과와 다를 때 종료 2로 거부한다. 원자료는 항상 필요하다.
3. 신뢰한 입력 폴더와 결과 묶음을 따로 보관한다. --trusted를 생략하면 원문과 모델을 통째로 교체해 다시 생성한 결과를 원본과 구분할 수 없다.

| 항목 | 입력과 적용 범위 |
|---|---|
| concepts | [개념 사전](CONCEPTS.md)의 concepts와 relations를 넣는다. factId를 쓸 때는 EGL 사실명 또는 전체 필드 경로, 정의와 S번호가 일치해야 한다. 미승인 관계는 사실을 통합하지 않는다. |
| authorities | [인용 대장](AUTHORITIES.md)의 authorities와 links를 넣는다. 삭제·이동과 전문가 상태는 등록값이다. 작위·부작위, 대상, 시점을 대조할 정보가 없으면 CHECK_MODAL_CONTEXT로 보류한다. |
| revision | beforeModel에 구판 EGL 텍스트, policy에 [개정 계획](REVISION.md)에서 cases를 뺀 객체를 넣는다. 신판은 현재 model.egl이고 두 판의 해시와 판본을 확인한다. 지정 사건은 case.json에서 읽는다. 절차 모델의 전후 효과 비교는 지원하지 않는다. |

context-review.json의 diagnostics는 diagnostics.json의 0부터 시작하는 index와 witnessId로 연결한다. citations는 규칙 ID로 연결한 인용이다. sharedUnitCitations는 원문 단위를 공유하는 참고 자료다. 각 반례의 판본은 그 반례의 날짜로 선택한다. 구판이 선택되거나 적용판이 미정이면 신판 결과의 적용을 보류한다. 보조 검토가 남으면 묶음은 partial이다. CHECKED는 입력된 자료의 점검 상태이며 법적 효력이나 공식 출처의 진위를 보증하지 않는다.
