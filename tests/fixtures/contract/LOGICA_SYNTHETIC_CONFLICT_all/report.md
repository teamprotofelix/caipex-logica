# 가상 사건 기록 규정 · SYNTHETIC_CONFLICT

가상 1쪽 전체를 처리했다. 시행일은 없으며 두 문장 모두 형식화했다.
해석 A는 같은 사건과 판단 시점에 우선순위가 없다고 가정한다.

| 위치 | 원문 단위 | models/A/main.egl | ir/A/main.json |
|---|---|---|---|
| 1쪽 1행 | S01 | R1 접수 시 기록 의무 | 4행 규칙 |
| 1쪽 2행 | S02 | R2 접수 및 철회 시 기록 금지 | 5행 규칙 |

## D1 · LOG-001 · Q1

두 사실의 이진 조합 4개를 모두 검사했다. 동시 발동이 없다는 주장에 반례 1건이 있다.
witnesses.jsonl의 W1에서 접수=true, 철회=true이면 R1과 R2가 함께 발동한다.
사본에서 R1의 제외조건을 철회로 바꾸면 이 사건에는 R2의 금지만 남는다.
수정 후 4개 조합에서 충돌은 0건이다. 원문에 이 예외를 도입할지는 전문가 미확인이다.
실제 법령, 시간 경로, 다른 진단 코드는 검토하지 않았다.

저장소 루트에서 원본과 수정 가설을 재현할 수 있다.

```sh
python3 tools/egl.py tests/fixtures/contract/LOGICA_SYNTHETIC_CONFLICT_all/models/A/main.egl
python3 -m unittest discover -s tests -p test_contract.py -v
```

manifest.json의 목록에서 대응표, 사실 사전, 검사 질문, 진단, 실행 및 진행 기록을 확인할 수 있다.
