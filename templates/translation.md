# 한국어 변환 작업표

지침 파일과 버전, 판본, 개정일·시행일, 원본 식별값, 요청 범위, 실제 판독 범위와 문맥 쪽을 먼저 기록한다.

| S번호와 위치 | 최소 인용·유형 | 주체·대상·시점 | 조건·예외·효과 | 상속 근거·가정 | 사실·규칙·해석 ID | 제외 이유 |
|---|---|---|---|---|---|---|

| 사건 입력 | 원문상 기대 결과 | EGL 역서술 | 실행 결과·상태 | 불일치와 수정 이유 | 재검사 |
|---|---|---|---|---|---|

| 처리 구간 | 미변환·보류 단위 | 미해결 참조 | 사전 버전 | 앞뒤 문맥 | 다음 위치 |
|---|---|---|---|---|---|

[최소 파일 예제](../docs/TRANSLATION.md)에 따라 대응표, 사전, 모델, 진행표를 저장한다.

## P37 판독 구조 대조

먼저 [원본 대장](../docs/SOURCE.md)을 재검증하고 필요한 근거를 PDF 이미지에서 판독한다. 판독 전용 폴더는 progress.json과 source-map.jsonl만으로 검사할 수 있다. progress.sourceId에 대장의 sourceSha256을 넣고, 물리 쪽과 인쇄 번호를 대조한다. 판독 전용 대응표에는 ruleIds를 빈 배열로 두고 제외 이유에 번역 전임을 밝힌다.

~~~sh
python3 tools/source_map.py private/layout37 --layout private/ledger37.json
~~~

1. 원문 목록인 progress.inventory의 각 S번호에 layout을 기록하고 원본과 함께 보존한다. 원문 대응표도 독립적으로 판독해 같은 형식으로 작성한다. 양쪽 사본이 함께 잘못된 경우 구조 검사가 놓칠 수 있으므로 이미지와 재대조한다.
2. layout에 type, method(판독 방법), reviewer(실제 확인자), quote(최소 인용), refs(연결 S번호 배열)를 쓴다. 대응표의 method, quote와 맞춘다. 같은 쪽의 location은 각각 달라야 한다. 확인자에 자동 도구를 기록해도 사람의 독립 확인으로 집계하지 않는다.
3. 보류 항목은 inventory에 holdReason을 적고 units에 blocked로 표시한다. 읽지 못한 내용을 추정하지 않는다. 쪽의 일부만 다뤘다면 partial과 next에 나머지 작업을 명시한다.

|type|위치와 연결 방식|
|---|---|
|header, cell|layout.cell에 table, row, column, rowSpan, colSpan을 둔다. 1부터 세며 시작 좌표 3개는 inventory의 기존 cell에도 쓴다. header의 refs는 비우고 cell은 해당 열 위의 모든 머리글 S번호를 연결한다. 표의 구획이 바뀌면 table ID를 나눈다.|
|note|refs의 한 항목이 inventory.parentId와 같아야 한다. 각주·괄호가 적용되는 본문이나 셀을 지정한다.|
|body, continuation|한 쪽마다 S번호를 따로 부여한다. 첫 부분의 refs는 비우고 다음 쪽은 직전 부분 한 곳을 가리킨다. 직전 인용 전체를 다시 쓰거나 한 부분을 두 번 잇지 않는다.|
|node, arrow|단계는 refs를 비운다. 화살표는 같은 쪽의 출발·도착 S번호 순으로 기록한다. 인쇄 번호가 같은 단계도 위치가 다르면 별도 S번호를 쓴다. 선 모양과 분기 조건을 location과 quote에 남긴다.|

가상 병합 셀의 layout 예시

~~~json
{
  "type": "cell", "method": "이미지 판독", "reviewer": "가상 A",
  "quote": "접수 기록", "refs": ["S01", "S02"],
  "cell": {"table": "T1", "row": 2, "column": 1, "rowSpan": 1, "colSpan": 2}
}
~~~

종료값 0은 등록한 판독 구조 일치, 3은 부분 결과, 2는 입력 또는 연결 오류다. 누락된 쪽은 uncoveredPages, 보류 단위는 held에서 확인한다. PDF에서 자동으로 표나 화살표를 추출하지 않는다. 그림의 모든 경로가 기록됐는지, 인용문의 해석이 맞는지는 별도 검토한다. 번역 후에는 같은 layout을 보존하고 [검토 절차](../docs/REVIEW.md)를 실행한다. 기존 layout 없는 묶음은 판독 근거 대조 실적으로 집계하지 않는다.

## P52 · 행 머리글과 독립 판독본 대조

1. 원본 이미지를 보고 번역 전에 별도 폴더에 layout.json을 작성한다. progress.json과 같은 스키마로 판본, 진행 범위와 상태, inventory, units를 기록한다. 모든 항목에 layout을 둔다. 범위 안에서 확인하지 못한 부분은 partial, next 또는 holdReason에 남긴다. 작업 중인 대응표를 복제해 기준으로 삼지 않는다.
2. 판독본을 확정한 시점의 SHA-256을 작업 폴더 밖 검토 기록에 보관한다. 대조할 때에는 원래 기록한 값을 사용한다. 판독을 정정하면 이전 파일과 해시를 보존하고 변경 이유와 새 해시를 기록한다.
3. 별도로 작성한 progress.json과 source-map.jsonl을 대조한다. 출처·상태·범위·단위·위치·인용과 연결이 일치해야 한다. 아래는 합성 예제다.

~~~sh
python3 tools/source_map.py examples/layout --layout examples/layout/ledger.json \
  --reference examples/layout/layout.json \
  --sha256 b210db61c8b324c26cc5d9597fc2314839bc28c8dafcb3d73db6b2b55987a1ce
~~~

| 구조 | 기록 방법 |
|---|---|
| 행 머리글 | rowHeader의 cell에 병합 범위를 적고 refs에 위쪽 열 머리글과 왼쪽 상위 행 머리글을 넣는다. |
| 데이터 셀 | cell의 refs에 가로 범위에 겹치는 위쪽 header와 세로 범위에 겹치는 왼쪽 rowHeader를 모두 기록한다. 행 머리글이 있는 표에서는 데이터 셀의 모든 행을 덮어야 한다. 합성 S04는 S02와 S03을 참조한다. |
| 화살표 | arrow의 refs는 출발 노드와 도착 노드 순서다. 같은 글자의 노드도 위치가 다르면 다른 ID를 쓴다. 점선과 방향을 판독하지 못하면 보류한다. |
| 각주와 이어지는 단서 | note는 parentId와 refs 하나로 귀속시킨다. continuation은 직전 쪽의 body 또는 continuation을 참조한다. 한 문장의 여러 위치를 가진 P51 목록과 위치별 판독 ID의 관계는 별도 기록한다. |

held는 직접 보류한 ID, blockedRuleUnits는 연결된 근거까지 포함해 규칙을 연결할 수 없는 ID다. 예를 들어 S06 주석이 보류되면 S04 본문도 차단된다. 원문과 이어지는 단서는 양방향으로 보류가 전달되며 미확인 머리글은 해당 셀에, 미확인 노드는 연결 화살표에 영향을 준다. 번역 입력에 이러한 규칙 연결이 있으면 검증에서 거부한다.

번역 후에도 tools/source_map.py 작업폴더에 같은 --reference와 --sha256을 함께 지정한다. --audit 및 --translation과도 사용할 수 있다. 결과의 referenceSha256을 보존한다. 이 두 옵션을 생략하면 기존 검사만 실행되며 두 사본이 함께 바뀐 경우를 보장하지 않는다. 해시는 기준 파일의 변경을 검사한다. 원문 판독자의 독립성, 기준 파일 자체의 누락, 법적 해석은 별도 검토한다. 실제 PDF와 판독본은 private 아래 보관한다.
