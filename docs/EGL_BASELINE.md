# EGL 0.1 표현 범위 측정 · P14

저장소 또는 압축을 푼 키트 루트에서 Python 3.10 이상으로 실행한다. [표본 목록](../tests/fixtures/egl-baseline/samples.json)은 가상 입력과 기존 예제, 아직 제공되지 않은 원문 위치를 담는다. PDF 판독과 원문의 법률 판단은 별도 작업이다.

~~~sh
python3 tools/egl_baseline.py --samples tests/fixtures/egl-baseline --out private/p14-baseline
~~~

기본 목록에는 미처리 표본이 있어 종료값 3이 정상이다. 새 출력 폴더에 baseline.json과 baseline.md를 만든다. 0은 모든 표본 PASS, 2는 입력·경로·재생 검증 오류, 3은 부분 처리·기대 불일치·검증 보류·미실시가 남은 경우다. 입력 오류 시 목록을 바로잡아 다시 실행한다. 기존 출력은 덮어쓰지 않는다.

| ID | 검사 | 읽는 방법 |
|---|---|---|
| B01 | 접수와 철회 | 원안과 수정 가설의 LOG-001 기록 수 1→0, 4건 중 판단 변화 1건 |
| B02 | 비상 통보 | 허용에서 의무로 변한 사건 1건, 결함 진단 0건 |
| A04 | notice와 변이 | 저장 IR 일치, 512건에서 효과 변화 15건과 근거만 변화 1건 |
| B03 | 원문 목록·번역 대조 | 14단위 중 연결 9, 제외 4, 보류 1. TRN-003 후보 1건. 차이는 질문별 합계 |
| A09 | 구간 통합 | 일괄과 재개 진행표 일치, 장 간 충돌 1건과 보류 구간 1개 |
| A01·A02·A03·A05 | 실제 판본 위치 | 자료가 없어 NOT_RUN. A04 코드 예제의 성공을 A03 원문 검증에 옮기지 않는다 |

## 비공개 표본 추가

1. 목록을 private 아래에 복사한다. [스키마](../schema/egl-baseline.schema.json)의 sample에 맞춰 행을 작성한다. id는 대문자 한 글자와 숫자 2~5자리의 익명 코드다. edition은 EGL 판본, location은 요청 쪽 start·end, 항목 item, 선택적 표 cell, 근거 unitIds다. 인용은 공개 파일에 넣지 않는다.
2. 읽지 못한 자료는 reading을 missing 또는 held로 두고 input·expected·compare·firstEffect는 생략한다. 자료가 있으면 [분석 입력](REVIEW.md)을 작성한 뒤 kind를 review, reading을 prepared로 둔다. input은 현재 작업 루트 기준 상대 폴더다. 판본·요청 쪽과 등록한 S번호를 검사한다. 항목과 셀의 실제 귀속은 원문과 대조한다.
3. expected에 독립적으로 정한 측정값을 한 개 이상 넣는다. findings는 질문별 진단 기록 합계, units·mapped·excluded는 대응표 기준 수다. 비교를 검사하면 compare에 checks.json의 모델 쌍을 적고 cases·effect·basisOnly를 사용할 수 있다. 첫 효과 변화 사건의 입력과 전후 전체 출력 키를 firstEffect에 두고 effectMatch를 1로 지정한다. 예시의 B01·B02를 참고한다.
4. review는 임시 폴더에서 분석과 전체 재생을 수행하고 정리한다. notice·translation·resume은 각 저장소 예제 전용이다. 임의 명령 필드는 거부한다. 출력은 익명 코드, 고정된 검사·근거 이름, 상태 및 숫자만 남긴다. 세부 근거는 같은 ID의 비공개 입력에서 review 등을 다시 실행해 확인한다. 출력의 evidence는 해당 검사의 근거 파일명 또는 진행표의 integration 항목이다.

PARTIAL은 자료 일부 또는 검사 범위가 남은 상태다. UNKNOWN은 열거 한계 등으로 판단이 보류된 경우이며 결과를 0건으로 취급하지 않는다. matches는 지정한 수치와의 일치 여부다. 기대 불일치는 MISMATCH로 분리한다. replayed는 분석 묶음 재생 또는 일괄·재개 진행표 일치를 확인했을 때만 참이다. PASS는 등록된 검사의 성공이며 원문 해석의 정확성은 별도 평가한다.
