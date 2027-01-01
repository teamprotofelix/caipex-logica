# LOGICA 0.2 · 구간별 작업과 이어하기

한 원문과 한 해석에 진행표 하나를 사용한다. 실행기는 원본 바이트의 SHA-256을 확인하고 작성자가 제출한 구간별 원문 단위와 EGL을 합친다. PDF 판독과 문장 분할, 표 이미지 확인은 [작성 절차](TRANSLATION.md)에 따라 별도로 수행한다. 원문·인용·진행표는 private 아래에 보관한다.

## 중단과 재개 실습

Python 3.10 이상에서 실행한다. 오프라인 키트에서는 pip 설치를 건너뛴다. 저장소 또는 키트 루트에서 [가상 발췌문](../tests/fixtures/resume/source.txt)을 사용한다. 각 명령의 출력 경로는 새 이름이어야 한다.

~~~sh
python3 -m pip install -r schema/requirements-test.txt
d=tests/fixtures/resume
python3 tools/batches.py --source "$d/source.txt" --plan "$d/plan.json" \
  --batch "$d/B001.json" --batch "$d/B002.json" --out private/step1.json
python3 tools/batches.py --source "$d/source.txt" --plan "$d/plan.json" \
  --resume private/step1.json --batch "$d/B003.json" --out private/step2.json
python3 tools/batches.py --source "$d/source.txt" --plan "$d/plan.json" \
  --batch "$d/B001.json" --batch "$d/B002.json" --batch "$d/B003.json" --out private/once.json
cmp private/step2.json private/once.json
~~~

세 실행은 표 1의 본문을 읽지 못했으므로 종료값 3을 반환한다. 진행표는 저장된다. cmp의 종료값은 0이다.
가상 발췌본 1~4쪽은 원래 11·12·35·36쪽이다. 1쪽에서 시작해 2쪽에서 끝나는 S01을 B001에 귀속하고 B002는 context로만 참조한다.
B001과 B003이 공유하는 접수 사실을 한 번 선언한다. 접수와 철회가 모두 참인 사건에서 R1의 의무와 R2의 금지가 충돌하고 금지만 예상한 S04와도 어긋난다.
누락된 표에 단서가 있을 수 있으므로 이 두 결과는 현재 입력 범위에서만 유효하다.

## 원문과 구간 계획

[KR7 자료 카드](SOURCE.md)에 기재된 물리 PDF 3쪽의 예규 제7호 개정 이력(2026-03-12), 834쪽 부칙(2026-03-13 시행), 총 854쪽을 확인한다.
SHA-256이 `95cadbbd55022b7245355b5400f20c012aaafefa9433bba39f2c03619a8d50f4`인 파일에만 [112개 구간](batches.csv)을 자동 적용한다.
초기화는 다음 명령을 사용한다. 계획 파일 자체는 변경하지 않는다.

~~~sh
python3 tools/batches.py --source private/KR7.pdf --dictionary-version 1 --interpretation A --out private/KR7-00.json
~~~

해시가 다르면 판본·목차·실제 쪽수를 확인하고 [계획 예제](../tests/fixtures/resume/plan.json)를 참고해 --plan을 지정한다.
sourceSha256은 현재 원문 바이트에서 구한다. edition, pageCount, dictionaryVersion, interpretationId를 명시하고 batches에는 1쪽부터 마지막까지 빈틈이나 중복 없이 구간을 나열한다.
발췌본에는 originalPages 배열에 발췌 순서대로 원래 물리 쪽을 한 번씩 적는다. 실행기는 계획의 내부 일관성을 검사한다. 실제 목차와 쪽수, 발췌 대응의 정확성은 작성자가 확인한다.

## 구간 제출과 재개

[진행표 스키마](../schema/progress.schema.json)의 $defs.batch와 [규칙 예제](../tests/fixtures/resume/B003.json)를 사용한다.
P06 진행표는 구간별 작업을 보관한다. [P05 분석 묶음](REVIEW.md)의 progress.json과 형식이 다르다.

- --batch마다 계획의 원문 해시·사전 버전·해석 ID, 구간 id, 상태와 원문 단위를 제출한다. 미제출은 pending, 일부 검토는 partial, 진행 불가능은 blocked, 내용 검토를 끝낸 구간은 done이다. partial과 blocked는 reason이 필수다. 표나 각주를 판독하지 못하면 읽은 위치와 최소 인용만 보존하고 막힌 이유를 적는다.
- units의 unitId는 전권에서 유일한 S번호다. 문장이 시작하는 구간이 해당 문장을 소유한다. 다른 구간에서 인용할 때는 context와 문장별 refs에 S번호를 넣는다. contextStart와 contextEnd는 앞뒤 한 쪽 및 연결 문장 끝을 포함한 권장 판독 범위다. 필요하면 더 넓게 읽는다.
- facts에는 사실명과 정의, aliases에는 별칭과 정규 명칭, constraints에는 전역 EGL 식, rules에는 한 줄씩 완전한 규칙 선언을 넣는다. 근거 S번호에 대응하는 규칙이 없는 단위는 excludedReason을 쓴다. examples는 원문에서 독립적으로 작성한 완전 입력과 전체 기대 출력 키 목록이다.
- 재개 시 같은 원문·계획과 --resume으로 이전 진행표를 지정한다. 새 구간을 제출하지 않아도 진행표와 통합 결과를 다시 계산한다. next가 가리키는 구간과 reason을 확인한다. [표 보류 예제](../tests/fixtures/resume/B002.json)를 보완하면 해당 ID의 전체 파일을 다시 제출한다. 이전 내용은 옛 진행표에 남고 새 진행표에는 구간당 한 벌만 남는다.
- 출처, 구간 계획, 사전 버전, 해석 또는 도구 버전이 달라지면 reopened에 변경 필드를 기록한다. 전역 제약과 교차 참조의 영향 범위를 한정할 수 없어 기존 구간 전체를 다시 연다. 사전이 바뀌면 작성자가 dictionaryVersion을 올린다. 변경 전 규칙과 ID는 이전 파일에서 대조하고 검토한 구간만 다시 입력한다.
- 파일은 현재 작업 폴더 아래의 상대 경로로 지정한다. 기존 파일에는 덮어쓰지 않는다. integrity는 손상 여부를 확인하기 위한 값이다. 신뢰할 수 있는 진행표를 사용한다.

## 진행률과 통합 결과

| 항목 | 계산 기준 |
|---|---|
| reviewedPages | 내용 검토 done인 구간의 쪽수 / 계획 전체 쪽수 |
| formalizedUnits | 제출된 규칙의 근거로 연결된 단위 / 현재 등록된 단위 |
| checkedUnits | 통합 열거를 수행한 규칙의 연결 단위 / 현재 등록된 단위 |
| integration.scope | 모든 구간 내용 검토가 끝났으면 all, 미완료 구간이 있으면 partial |
| integration.wholeDocument | 미완료 구간이 있으면 NOT_RUN, 그 외에는 통합 검사 상태 |

형식화와 열거 수치는 아직 등록하지 않은 문장을 포함하지 않는다. 분모가 0이면 비율을 산출하지 않는다.
integration.egl은 조합 가능한 경우의 통합 코드다. 공통 사실과 제약을 합친 한 모델로 검사하며 14개 한도를 피해 구간별 결과를 더하지 않는다.
명칭 충돌, 같은 정의의 동의어 후보, 별칭 충돌과 미해결 참조를 problems에서 확인한다. 표현이 다른 동의어의 의미 판정은 별도 검토가 필요하다.
crossBatchConflicts는 서로 다른 구간에서 상반된 규칙 쌍이 발동하는 첫 입력을 기록하고 exampleMismatches는 예시의 예상과 실제 출력을 비교한다.
remaining은 현재 등록한 사실의 미열거 이진 조합 수다. 아직 받지 않은 구간은 pendingBatches로 구분한다. 미등록 사실까지 포함한 전권 조합 수는 알 수 없다.
배경 제약 모순은 남은 조합이 0이어도 UNKNOWN이다.

종료값 0은 전 구간 검토와 통합 열거가 끝난 경우다. 충돌이나 예시 차이는 별도로 검토한다.
2는 잘못된 입력이나 경로 오류이며 3은 미완료 또는 검증 한계다. 실제 원문 전체를 검토하기 전에는 전권 변환 완료로 기록하지 않는다.

## P12 장 사이 참조와 변경 영향

`--audit`를 붙이면 같은 진행표를 저장하고 표준 출력에 복구 기록 한 건을 JSON으로 보낸다. 매 실행마다 새 파일에 보관한다. 아래 명령은 제2장부터 입력하고 누락된 제1장과 부표를 나중에 보충한다. 두 실행 모두 종료값 3이 예상된다.

~~~sh
d=tests/fixtures/resume
mkdir -p private
python3 tools/batches.py --source "$d/source.txt" --plan "$d/plan.json" --audit \
  --batch "$d/B003.json" --out private/cut.json > private/cut-audit.json
python3 tools/batches.py --source "$d/source.txt" --plan "$d/plan.json" --audit \
  --resume private/cut.json --batch "$d/B001.json" --batch "$d/B002.json" \
  --out private/after.json > private/after-audit.json
cmp private/after.json private/once.json
~~~

마지막 명령은 위 실습의 일괄 결과와 비교한다. 복구 기록의 previousIntegrity와 integrity가 전후 진행표의 integrity에 각각 일치하는지 확인한다. resumedFrom은 직전 진행표가 권한 시작점이고 next는 새 시작점이다. previousOnly는 새 진행표에 남지 않은 구간이다.

- sections에서 구간별 장을 찾고 references에서 다른 구간의 문장 또는 미해결 문장을 확인한다. batch가 참조하는 unitId의 소유 구간은 owner이며 누락 시 null이다. kind는 참조한 문장 번호 또는 context, rule, example이다.
- changedBatches는 추가 또는 교체된 입력이다. changedTerms는 전후 제출본에서 사실 정의나 별칭의 집합이 달라진 이름이다. 첫 제출과 판본 초기화에 따른 차이도 포함한다. termUsers에는 선언, 별칭 연결, 조건·예외·필요 요건, 제약, 예시 입력에 나타난 이름을 모은다. 자연어 인용에서 암묵적인 동의어를 추론하지 않는다.
- reviewTargets는 사람이 다시 확인할 후보 구간이다. 변경 구간과 용어 사용처에서 출발해 변경 전후의 역참조와 같은 주체·범위·행위의 규칙을 따라간다. 전체 출력을 보는 예시도 포함한다. 전역 제약이나 그 용어의 변경, 계획 초기화는 전체를 대상으로 한다. 초안 교체도 비교하며 정식 사전 개정 시에는 버전을 올리고 다시 제출한다.
- 매 실행마다 등록된 모델 전체를 다시 검사한다. enumeratedBatches는 실제 열거한 근거 문장이 하나 이상 있는 구간이다. withoutEnumeration은 후보 중 그런 근거가 없는 구간이다. 기계 열거와 사람의 검토는 구분한다. pendingBatches와 problems, 장 간 충돌과 예시 불일치를 함께 확인한다.

예제에서는 B001·B003에 연결된 규칙이 열거되어 충돌 한 건을 찾는다. B002는 표 판독이 막혀 미검사로 남고 전권은 NOT_RUN이다. 별도 [112구간 회귀시험](../tests/test_corpus.py)은 가상 112쪽을 사용한다. KR7 854쪽은 구간 배정만 확인했다.

## P32 원문 목록으로 전권 검사 범위 확인

변환 전에 원문에서 [문장 목록](../tests/fixtures/resume/inventory.json)을 별도로 작성한다. sourceSha256은 원본 바이트에서 구한다. batches에는 계획의 모든 구간 ID와 각 구간에 귀속되는 S번호별 [시작 쪽, 끝 쪽]을 넣는다. 표·그림·판독 불가 위치와 명시적으로 제외할 부분도 등록한다. 모든 쪽을 덮고 문장의 시작 구간에 한 번만 배정한다. 목록 자체의 완전성은 독립적으로 확인한다.

~~~sh
d=tests/fixtures/resume
mkdir -p private
python3 tools/batches.py --source "$d/source.txt" --plan "$d/plan.json" \
  --inventory "$d/inventory.json" --batch "$d/B003.json" --out private/cut32.json
python3 tools/batches.py --source "$d/source.txt" --plan "$d/plan.json" \
  --inventory "$d/inventory.json" --resume private/cut32.json \
  --batch "$d/B001.json" --batch "$d/B002.json" --out private/resumed32.json > private/coverage32.json
python3 tools/batches.py --source "$d/source.txt" --plan "$d/plan.json" \
  --inventory "$d/inventory.json" --batch "$d/B001.json" --batch "$d/B002.json" \
  --batch "$d/B003.json" --out private/once32.json > private/full32.json
cmp private/resumed32.json private/once32.json
cmp private/coverage32.json private/full32.json
~~~

세 실행 모두 표 판독 보류로 종료값 3, 두 비교는 0이다. --audit을 함께 쓰면 이력별 차이가 있는 복구 보고서의 coverage만 비교한다. 목록을 사용한 진행표는 같은 목록으로만 재개한다. inventorySha256은 키를 정렬한 JSON에 대한 체크섬이다. 목록 변경 시 새 진행표를 만들고 보관한 구간을 다시 제출한다. 체크섬은 원본 보관이나 검토자 인증을 대신하지 않는다.

- missing은 목록에 있으나 미제출된 S번호다. done으로 제출했어도 누락이 있으면 status를 partial로 낮춘다. blocked 구간은 unreadable에 판독 보류 S번호를 적고 해당 문장에 excludedReason을 둔다. 일부만 못 읽었으면 partial과 unreadable을 사용한다. 판독을 마치면 목록은 유지하고 구간 파일을 다시 제출한다.
- checked는 통합 모델이 열거한 규칙의 연결 문장, excluded는 판독 보류를 제외한 명시적 제외다. notRun은 두 집합에 속하지 않는 전체 문장이다. missing, unreadable, limited는 notRun의 세부 사유로 중복 합산하지 않는다. limited는 통합 사실 수가 14개를 초과해 열거하지 못한 규칙 연결 문장이다. 다른 미실행 사유는 problems를 확인한다. 입력 문장별 집계이므로 별도 예시 대조와 번역 정확성은 포함하지 않는다.
- PUBLIC_SYNTHETIC은 공개 가상 발췌본의 해시, PRIVATE_KR7은 자료 카드의 원본 해시, PRIVATE_UNVERIFIED는 그 외 원문에 해당한다. 구간 계획과 원문 동일성만으로 실제 판독이나 검증을 선언하지 않는다. 원문과 제출 자료, 결과를 비공개로 관리한다. 목록 없는 기존 실행은 제출된 범위만 집계한다.
