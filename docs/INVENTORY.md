# P51 · 번역 전 원문 목록 고정과 누락 대조

원문을 먼저 읽고 한 줄에 한 단위씩 JSONL로 전사한다. 대응표를 복제해 분모로 쓰지 않는다. 이 목록은 progress.json의 발췌 목록과 별도로 관리한다. 실제 PDF·인용·검토자·결과는 private 아래에 둔다.

## 합성 예제

저장소 또는 키트 루트에서 새 출력 경로로 실행한다.

~~~sh
d=examples/inventory
python3 tools/inventory.py freeze --plan "$d/plan.json" --ledger "$d/ledger.json" \
  --units "$d/units.jsonl" --review "$d/review.json" --out private/lock51
PIN=$(sha256sum private/lock51/lock.json | cut -d' ' -f1)
python3 tools/inventory.py check --inventory private/lock51 --sha256 "$PIN" \
  --map "$d/source-map.jsonl" --out private/pass51
python3 tools/inventory.py check --inventory private/lock51 --sha256 "$PIN" \
  --map "$d/missing.jsonl" --out private/gap51
~~~

첫 대조는 S01·S02 연결과 S03 제외로 0이다. 다음 대조는 두 구간과 두 해석에 걸친 S01 누락 한 건으로 3이다. 실제 작업에서는 freeze 직후 sha256을 독립된 기록에 보관한다. 검사 시점에 다시 계산해 기준으로 삼으면 변경을 탐지할 수 없다.

## 작성 순서

1. KR7은 --plan을 생략한다. tools/intake.py의 전권 pages.json을 --ledger로 준다. 원본 해시·판본·쪽수와 docs/batches.csv의 배정을 대조한다. 다른 문서는 별도 구간 계획이 필요하다. 원본 파일과 대장 사이의 신뢰는 intake 단계에서 확인한다.
2. schema/inventory.schema.json에 맞춰 unitId, kind, quote, locations, previousIds, holdReason, excludedReason을 쓴다. 이전 목록에서 나눈 단위에는 원래 ID를, 합친 단위에는 여러 ID를 남긴다. 새 단위는 빈 배열이다. 위치는 물리 쪽 page, 대장의 printed 또는 null, 행·셀·도식 좌표를 담은 location이다. 쪽을 넘으면 연속 위치를 순서대로 쓰고 첫 쪽에 귀속한다. 빈 쪽·판독 불가 부분은 [빈 쪽]·[판독 불가]처럼 표시하고 제외 또는 보류 근거를 적는다. 두 사유를 함께 쓰지 않는다.
3. --review를 빼고 초안을 생성한다. 별도 검토자가 원문과 **목록의 모든 위치와 해당 쪽의 완전성**을 확인한 뒤 reviewer, edition, sourceSha256, ledgerSha256, unitsSha256, pages를 JSON에 기록한다. 파일 해시는 줄바꿈을 포함한 바이트 SHA-256이다. pages는 목록에 등장하는 쪽의 오름차순 배열이다. 일부만 확인했다면 해당 범위로 입력을 분리하고 다시 검토한다. 서명이나 검토자의 독립성은 프로그램이 인증하지 않는다.
4. 새 경로에 --review로 다시 고정한다. lock.json에는 버전, 구간, 범위, 최소 인용의 UTF-8 SHA-256과 원문이 들어 있다. 모든 쪽이 확인되고 모든 구간에 시작 단위가 있으며 보류가 없을 때에만 P32·P45용 inventory.json을 내보낸다. 이 파일은 lock에서 별도로 생성한 사본이다. check는 이 파일도 잠금에서 다시 만들어 바이트 단위로 비교한다. 이후 사용 시에도 별도 해시를 확인한다.
5. check에는 같은 범위의 source-map.jsonl을 준다. pages는 시작·끝, printed와 location은 첫 위치(null은 미표기), kind·quote·excludedReason은 목록과 일치해야 한다. 여러 해석은 한 행에 모은다. 규칙이나 사실 ID를 연결하고 제외·보류에는 연결하지 않는다. 나머지 위치는 잠금에서 확인한다. 실제 모델과 ID 대응은 tools/source_map.py --audit로 따로 검증한다.

## report.json

0은 제출 범위 통과다. outsidePages는 분모 밖이며 전권 완료를 뜻하지 않는다. 2는 입력·경로 오류다. 3은 초안, 보류, 누락 또는 미연결이다. missing은 대응표에 없는 ID, unlinked는 행만 있는 ID, held는 재판독 사유다. followup에 해당 위치와 조치를 남긴다. 초안이나 판독 보류 시 missingCount는 null이다. freeze 단계에서도 대응표를 검사하지 않아 null이다. 독립 목록 자체의 누락은 별도 원문 검토가 필요하다.
