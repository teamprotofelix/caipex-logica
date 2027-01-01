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
