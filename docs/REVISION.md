# 개정 전후 EGL 판본 선택과 사건 비교

같은 사건을 두 모델에서 각각 실행하고 판단 시점에 적용할 판본을 별도로 표시한다. [근거 대조](AUTHORITIES.md)로 공식 자료를 확인하고 부칙과 경과규정의 적용 범위를 확정한 뒤 사용한다.

```sh
python3 tools/revision.py examples/compiler/revision-before.egl examples/compiler/revision-after.egl examples/compiler/revision.json > revision-review.json
```

[구판](../examples/compiler/revision-before.egl)과 [신판](../examples/compiler/revision-after.egl)에 [가상 사건 6건](../examples/compiler/revision.json)을 넣으면 두 건이 보류되어 종료값 3이 나온다. 시행 전날은 구판, 시행일과 다음 날은 신판이다. 시행일 전 접수해 다음 날 판단하는 사건은 부칙에 따라 구판이 적용된다.

## 적용판을 고르는 절차

- before와 after에는 EGL 첫 줄의 판본명 edition과 원본 파일 바이트의 sha256을 지정한다. 모델을 바꿀 때는 원문과 규칙 ID 대응을 검토하고 해시를 갱신한다.
- amended는 개정일, effective는 시행일, source는 근거 위치다. dateFact는 두 EGL에 선언한 일반 날짜 사실명이다. 날짜는 YYYY-MM-DD로 적는다. cases에는 고유 id와 두 모델에 공통으로 넣을 facts를 지정한다.
- 개정일 전은 구판이다. 개정일부터 시행일 전까지도 구판을 유지한다. 시행일 당일부터 신판을 적용하되 transition이 있으면 filedFact의 접수일이 before 기준일보다 이른 사건은 구판을 적용한다. 경과규정의 source를 남긴다. 해당 조항이 없음을 확인한 경우에만 transition을 null로 둔다.
- 판단일이나 필요한 접수일, 시행일을 모르면 null로 두고 selected와 selectionReason을 확인한다. 접수일이 판단일보다 늦으면 비교도 보류한다. 소급 시행, 여러 단계의 개정, 복수 경과규정 및 절차 경로 비교는 지원하지 않는다.

## 판정과 근거 읽기

각 사건의 selected가 before 또는 after이면 같은 이름의 실행 결과를 참조한다. selected가 null이면 어느 결과도 적용판의 판단으로 제시하지 않는다. 두 모델에서 각각 계산한 가상 결과는 판본 선택과 독립적이다.

| comparison | 해석 |
|---|---|
| DECISION_CHANGED | 발동한 효과의 종류 또는 계산된 기한이 달라졌다. |
| BASIS_ONLY | 효과와 기한이 같고 근거 규칙 ID나 발동 규칙의 선언·인용이 바뀌었다. |
| UNCHANGED | 이 사건에서 위 두 차이가 관측되지 않았다. |
| NOT_COMPARABLE | 사실 정의 차이, 제약 위반, 미확정 판단 등으로 비교를 보류했다. reason을 확인한다. |

changes는 규칙 ID별 추가·삭제·수정과 공백을 정리한 전후 선언이다. ID가 바뀌면 삭제와 추가로 표시한다. affected는 각 변경 규칙의 발동 여부이며 없는 규칙은 null이다. 여러 변경의 개별 인과 기여도를 추론하지 않는다. 기한과 도출·예외 선언 자체는 규칙 목록에 포함하지 않는다. 간접 영향은 실행 결과와 [구간 의존 분석](IMPACT.md)을 함께 검토한다.

종료값 0은 입력 사건 비교 완료, 3은 pending 사건 존재, 2는 입력 오류다. 결과와 입력을 함께 비공개 보관한다. 사례별 비교를 전체 사건의 법적 결론으로 일반화하지 않는다.
