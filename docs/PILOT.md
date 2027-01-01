# 한 절의 EGL 검토와 재생

[번역 폴더](REVIEW.md)를 준비한다. PDF만 있으면 먼저 원문을 판독하고 S번호를 부여한다. 변환 전에 기록한 원문 대장은 progress.json의 inventory에 둔다. source-map.jsonl과 facts.json, models 아래 해석별 EGL, checks.json의 질문과 예상 사건(expectedCases)을 구분한다. 모호하면 해석별로 모델과 질문을 나눈다. 실제 자료와 출력, 로그는 비공개로 관리한다.

저장소 또는 키트 루트에서 새 상대 경로로 실행한다.

~~~sh
python3 tools/pilot.py --input tests/fixtures/pilot/conflict --out private/pilot35
python3 tools/pilot.py --input tests/fixtures/pilot/conflict --bundle private/pilot35/bundle --out private/recheck35
~~~

첫 명령은 원문 연결·목록을 대조하고 컴파일한 모델로 근거 포함 검토, 구조 검증, 재생, ZIP 작성을 수행한다. 두 번째는 보관 폴더(또는 검토 ZIP을 별도로 푼 폴더)를 읽기만 한다. 신뢰한 최초 번역 폴더를 따로 보존해야 한다. 실행 ID와 당시 커밋 정보를 재사용해 산출물 전체를 다시 계산하고 바이트까지 비교한다. 이 절차는 해당 커밋의 진위나 원 PDF와 번역의 일치 여부를 보증하지 않는다.

|종료값|해석과 다음 조치|
|---|---|
|0|검사 완료. review.zip과 bundle/report.md에서 진단과 근거를 검토한다.|
|3|부분 결과. inventory.json과 pilot.json의 held, unresolved, next를 보고 대장·누락·검사 범위를 보완한다. 완성 ZIP은 생성하지 않는다.|
|2|입력·경로·검증 실패. 실패 단계의 reason을 확인한다. 기존 출력과 입력 내부 경로는 실행 전에 거부한다.|

pilot.json은 ZIP 밖에 둔다. toolCommit은 키트 또는 체크아웃의 커밋이며 확인할 수 없으면 null이다. originalSha256은 source.json의 신고값이며 미제공 시 hashReason을 적는다. stages의 inputs와 outputs는 파일별 SHA-256이다. source 입력은 번역 폴더 기준, inventory.json과 review.zip은 출력 루트 기준, 나머지 검토 파일은 bundle 기준이다. 보관본 대조에서 review 출력은 메모리에서 재계산한 값이다. ran이 false면 미실행이다.

## 합성 예제 해석

접수만 참이면 S01의 R1에 따라 기록 의무가 발동한다. 접수와 철회가 모두 참인 W1에서 S02의 R2도 발동해 LOG-001이 나온다. bundle/models/A/main.egl, ir/A/main.json, source-map.jsonl, witnesses.jsonl, evidence.json을 보고서와 함께 읽는다. 충돌은 이 모델의 결과이며 실제 법적 모순은 전문가 확인이 필요하다.

시험에서는 철회를 R1 예외로 두거나 R2의 주체만 변경하거나 R2의 적용 범위를 다음날로 따로 두고 양쪽 출력을 확인한다. 마지막은 EGL 0.1의 고정 맥락 구분이다. 시간 경과를 계산하지 않는다. 각각 별도 가설이며 원문 수정으로 확정하지 않는다.
