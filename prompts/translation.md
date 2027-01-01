# 사용자 요청 예시

[CHATGPT.md](../CHATGPT.md)와 같은 버전의 규격을 읽고 첨부 원문에 적용해 주세요.
공통으로 원문 대응표, 사실 사전, 해석별 EGL, 미변환 목록, 진행표를 제공하고
실행한 검사와 수동 검토를 구분한 진단보고서를 주세요. 아래에서 원하는 작업 하나를 선택합니다.

- 전권을 실제 목차 순서로 처리하고 완료한 파일과 첫 미완료 위치를 주세요.
- 물리 3쪽 표 1만 처리하고 앞뒤 쪽에서 가져온 제목·각주·주체를 표시해 주세요.
- 제2항 단서를 삭제한 사본과 원본을 비교하고 같은 입력에서 결론이나 근거가 달라지는 사례를 주세요.
- 원문과 첨부한 이전 결과의 판본과 사전을 대조하고 진행표의 미완료 위치부터 계속해 주세요.

## P38 예상 사건 고정과 번역 대조

[판독 작업표](../templates/translation.md)와 판본을 먼저 확인한다. 실제 원문, 사건 입력, 모델과 고정본은 비공개로 관리한다. 외부 도구를 실행할 수 없다면 예상표와 미실행 사실을 전달한다.

1. EGL을 작성하거나 실행 결과를 보기 전에 source-map.jsonl과 table.json을 만든다. [합성 원문](../tests/fixtures/cases/source-map.jsonl)과 [예상표](../tests/fixtures/cases/table.json)의 필드를 따른다. 원문 대응표의 S번호와 인용을 보존한다.
2. edition과 해석별 models를 기록한다. reading의 condition, actor, action, mode, exception, time마다 text와 unitIds를 쓴다. 근거가 없으면 unitIds를 빈 배열로 둔다. 결과에 ASSUMPTION으로 표시된다. 한 항목 안에서도 원문에 없는 보완은 assumptions에 따로 적는다. SOURCE는 인용 연결을 뜻한다. 해석의 정당성은 사람이 확인한다.
3. 해석마다 정상(normal), 반대(opposite), 경계(boundary) 사건을 작성한다. 수량 기준은 직전·기준값·직후를 포함한다. 각 사건의 id, kind, input, expected, reason을 쓴다. expected는 모델 전체의 예상 출력 목록이다. 각 출력은 범위/주체/행위/양태 형식이다. 발동 없음은 빈 배열, 정답 미확정은 null이다. 미확정 이유도 적는다.
4. 아래 첫 명령을 실행하고 출력된 고정본 SHA-256을 독립적으로 보존한다. 그 후 해석마다 A.egl, B.egl처럼 ID와 같은 이름의 파일을 작성한다. IR 2~2.3의 개별 사건을 지원한다. 두 가설은 동일 사건으로 비교하고 가정과 출력을 분리한다. 검토에 사용한 초기 파일을 덮어쓰지 않는다.
5. 두 번째 명령의 SHA256을 앞서 보존한 값으로 교체한다. 같은 고정본으로 수정 전후를 각각 새 경로에 실행한다. 해시는 이후 변경을 탐지한다. 최초 작성 순서나 독립된 정답의 존재를 보증하지 않는다.

~~~sh
python3 tools/translation_cases.py freeze --source tests/fixtures/cases/source-map.jsonl --table tests/fixtures/cases/table.json --out private/lock38.json
python3 tools/translation_cases.py check --lock private/lock38.json --sha256 SHA256 --models tests/fixtures/cases/models --out private/check38.json
~~~

출력의 models별 cases에서 입력·예상·실제·발동 규칙·출처를 확인한다. MISMATCH 사건은 missing과 unexpected를 S번호 및 규칙 위치로 추적한다. 해석별 불일치율은 MISMATCH 건수를 MATCH와 MISMATCH의 합으로 나눈 값이다. 분모가 0이면 null이다. UNCONFIRMED는 정답 미확정, UNKNOWN은 계산 미확정, OUTSIDE는 제약 밖이다. 정답이 미확정일 때도 evaluation에서 계산 상태를 확인한다.

종료값 0은 고정 또는 전건 채점 완료, 3은 미채점 포함, 2는 입력·해시·컴파일 오류다. 불일치는 종료값과 별도로 보고한다. 합성 예제는 5건 일치, 정답 미확정 1건으로 종료값 3이다. 원문 오류, 번역 오류, 가정 차이와 기대값 오류를 구분하려면 사람이 원문을 다시 확인해야 한다.
