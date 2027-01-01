# EGL 규칙의 법적 근거 검토

번역 폴더의 해석 하나를 선택하고 [가상 근거 목록](../examples/authorities.json)을 참고해 별도 JSON을 작성한다. 외부 사이트 조회 없이 등록한 자료만 대조한다. 공식 원문과 해당 시점의 판본을 확인한 자료만 사용하고 미확인 인용은 보류한다.

```sh
python3 tools/authorities.py examples/translation examples/authorities.json > authority-review.json
```

예제는 종료값 3을 예상한다. A1의 등록 의무와 L1의 금지가 충돌 후보로 표시된다. A2가 인용한 1판 제2조는 목록의 2판과 다르며 제4조로 이동했다. A3의 근거는 삭제됐고 A4는 판결 출처가 빠졌다. A5부터 A8까지는 인용이 없다.

## 입력 작성

- sourceId는 progress.json, edition은 EGL 판본, model은 models 아래 확장자를 뺀 경로다. mapSha256과 modelSha256에는 source-map.jsonl과 해당 EGL 파일의 원본 바이트 SHA-256을 각각 적는다. 변경 시 기존 전문가 의견의 적용 여부부터 다시 검토한다.
- authorities에는 조항별 고유 id, kind(법령·판례·지침), title, 대조 기준 edition, article(조문 또는 판결 위치), source(공식 출처와 위치)를 적는다. 출처가 없으면 source 키를 생략한다. status는 active, deleted, moved 중 하나다. moved에는 같은 유형의 유효한 최종 대상 ID를 movedTo로 넣는다. 이전 인용은 자동 교체하지 않는다.
- 효력 범위 scope, 주체 actor, 행위 action은 EGL과 동일한 표기로 적는다. mode는 EGL 0.1 양태 또는 미정이다. facts에는 적용 요건과 판례의 구체적 사실관계를 적고 규칙의 when과 unless를 대조한다. [개념 사전](CONCEPTS.md)의 동의어 후보를 임의로 치환하지 않는다.
- links는 ruleId와 authorityId별로 한 건씩 작성한다. edition과 article에는 실제 인용값을 유지한다. expert는 pending으로 시작한다. 전문가 확인 후 checked와 reviewer, note를 함께 기록한다. 위법성 검토 사유가 있으면 concern에 적는다. 검토자 신원과 의견의 진위는 별도로 확인한다.

## 결과 해석

results의 codes를 규칙별로 확인한다. missingCitations는 인용 자체가 없는 규칙이다. UNKNOWN_AUTHORITY는 미등록 근거, MISSING_SOURCE는 출처 누락이다. MOVED와 DELETED는 등록 상태를 반영한다. EDITION_MISMATCH와 ARTICLE_MISMATCH는 대조 기준과 인용의 차이다. 판본 변경에 따른 실제 적용 시점과 경과규정은 별도로 검토한다.

출처·조항·판본·유효 상태·범위·주체·행위가 일치해야 양태를 비교한다. 금지와 의무·허용·재량 조합은 CONFLICT_CANDIDATE, 나머지 차이는 MODE_DIFFERENCE다. 미정은 UNRESOLVED_MODE로 보류한다. LEGALITY_CANDIDATE는 입력한 concern의 검토 표시다. 전문가 확인 뒤에도 기계 진단은 후보로 유지한다. 법적 우열, 사실관계 일치, 예외 적용, 위법 여부는 자동 판단하지 않는다.

종료값 0은 선택한 모델에서 등록 인용의 대조와 확인 기록이 갖춰졌다는 뜻이다. 3은 누락·보류·진단이 있는 경우, 2는 입력 오류다. 진단보고서에 모델, 규칙 ID, anchors 원문 위치, 인용과 대조 판본, 사실관계, 후보 사유와 전문가 의견을 구분해 옮긴다. 기존 review ZIP과 판정은 유지한다. 원문과 의견이 담긴 결과는 비공개로 보관한다.
