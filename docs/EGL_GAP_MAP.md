# EGL 0.1 표현 한계 검토 · P15

심사기준을 읽은 작성자가 [P14 표본 목록](../tests/fixtures/egl-baseline/samples.json)의 대상 단위마다 [검토 근거](../tests/fixtures/egl-gap-map/gaps.json)를 작성한다. 도구는 표본과 근거의 대응을 검사하고 P14 검사를 다시 실행한다. 자연어 의미의 적절성과 번역 오류의 확정은 별도 검토가 필요하다.

~~~sh
python3 tools/egl_gap_map.py --samples tests/fixtures/egl-baseline/samples.json \
  --gaps tests/fixtures/egl-gap-map/gaps.json --out private/p15
~~~

새 폴더에 gap-map.json과 gap-map.md를 만든다. 기본 목록에는 보류가 있으므로 종료값 3이 정상이다. 0은 등록 검사 통과 및 1순위 조치 없음, 2는 입력·경로·재생·대조군 오류, 3은 원문 확인이나 추가 조치가 필요함을 뜻한다. P14의 실행 상태와 표현 가능성은 서로 다른 열에서 확인한다.

## 분류 근거

| 분류 | 근거 코드 | 결정 방법 |
|---|---|---|
| 직접 표현 | RULE, TRANSLATION | 현행 문법으로 표현한다. 오역이 확인된 경우 TRANSLATION으로 표시하고 번역을 고친다. |
| 수동 전개 | EXPAND | 유한 개수의 대상을 명시적으로 풀어 같은 판단을 얻는다. |
| 해석 경합 | READINGS, EXPECTED | 해석별 판단이 다르거나 예상 사건과 달라 원문 대조가 필요하다. |
| 미지원 | DATE, VARIABLE_SET, PROCEDURE | 날짜 계산, 가변 집합, 절차 전이를 현행 언어 안에서 직접 수행할 수 없다. |
| 판독 보류 | UNREAD, MISSING | 판독 또는 참조 확인이 남았거나 자료 자체가 없다. |

판단을 바꾸거나 누락을 가릴 수 있는 항목은 1순위, 수동 전개는 2순위, 직접 표현 유지는 3순위다. 표본의 대표 분류는 가장 높은 우선순위의 첫 단위에서 가져온다. 동순위는 P14 목록의 순서를 따른다. 대표 분류 아래의 모든 단위를 함께 확인한다.

## 비공개 자료 작성

1. [P14 절차](EGL_BASELINE.md)에 따라 별도 작업 폴더에서 samples.json을 만든다. location.unitIds에는 이번 검토 대상으로 정한 원문 S번호를 빠짐없이 열거한다. 이 목록 자체의 완전성은 변환 전 원문 목록과 별도로 대조한다.
2. [스키마](../schema/egl-gap-map.schema.json)에 맞춰 gaps.json을 작성한다. units에 표본 ID인 sample, S번호인 unit, 근거 코드 reason, 판단 근거와 재현 위치 note를 적는다. S번호가 없는 표본은 unit을 null로 한 번만 등록한다. missing은 MISSING, held는 UNREAD로 표시한다.
3. 표본 파일 전체 바이트의 SHA-256을 samplesSha256에 적는다. 예를 들어 `sha256sum private/samples.json`으로 확인한다. 원문이나 EGL, 기대표를 바꾸면 근거도 재검토한다. 이 해시는 목록 파일만 식별한다. 참조한 폴더의 내용은 P14 실행과 별도 이력으로 관리한다.
4. 샘플과 근거 파일의 경로를 위 명령에 대입한다. 공개용 결과에는 고정된 근거 이름과 익명 코드만 사용한다. 자유기술 note와 인용문은 비공개 파일에 보관한다. 출력에서 sampleCounts는 표본 수, unitCounts는 S번호가 있는 단위 수, unnumbered는 번호가 없는 표본 수다.

## 최소 가상 대조군

두 첨부가 모두 있어야 한다는 가정의 기대표는 거짓·거짓, 거짓·참, 참·거짓, 참·참 순서로 미발동·미발동·미발동·발동이다. ALL(갑,을)은 이 표를 재현한다. ANY(갑,을)은 가운데 두 사건을 뒤집으므로 번역 오류를 재현한다. different에는 0부터 시작하는 사건 번호를 적는다. 접수일 >= 20260401은 EGL 0.1 구문에서 거부된다. 외부에서 계산한 사실 기준일접수를 넣으면 적용 여부는 검사할 수 있지만 날짜 계산 자체는 검증되지 않는다. 대조군은 원문 표본 수에 더하지 않는다.
