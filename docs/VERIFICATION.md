# EGL 변경 전후 비교와 반례 재생

## 재통지 규칙 N3을 삭제하면 어떻게 달라지는가

[원본](../examples/notice.egl)과 [삭제본](../examples/notice-mutant.egl)은 같은 출원·재심사 시점의 이진 사실 9개를 사용한다.
이 예제에는 전역 제약이 없다. Python 3.10 이상에서 저장소 루트로 이동한 뒤 실행한다. private은 Git에서 제외된다.

~~~sh
mkdir -p private
python3 tools/compare.py examples/notice.egl examples/notice-mutant.egl --at 재심사 > private/notice-diff.json
python3 tools/compare.py examples/notice.egl examples/notice-mutant.egl --at 재심사 --replay private/notice-diff.json
~~~

| 512개 허용 사건의 구분 | 사건 수 | 변경 전 → 변경 후 |
|---|---:|---|
| effect | 15 | N3으로 재통지 재량 발동 → 해당 출력 없음 |
| basisOnly | 1 | N1과 N3으로 재량 발동 → N1으로만 발동 |
| 두 차이 모두 없음 | 496 | 관찰한 출력과 근거 유지 |

첫 effect 반례에서 동일사유·명시·무대리·방법미숙·필요인정은 참이고 누락·해소가능·기타해소·신규없음은 거짓이다.
신규없음이 거짓인 채로 앞의 세 거짓값을 생략해도 8개 보완 모두에서 N1은 발동하지 않는다.
반면 아홉 사실이 모두 참이면 N1도 발동하므로 근거만 줄어든다.
출력 부재로부터 재통지 금지를 추론할 수 없다. 이 결과는 고정한 모델의 차이다.

## 무엇을 비교하는가

--at에는 양쪽에 공통인 판단 시점을 적는다. 대상과 시점의 의미, 삭제할 규칙과 배경 제약의 독립성은 작성자가 원문에서 확인한다.
검사기는 같은 사실명과 정의, [정규화한 공통 제약](EGL.md)을 요구한다. 사실 순서는 달라도 된다.
다른 이름은 의미 대응을 확인한 후 사본에서 정렬한다. 대응할 수 없는 영역을 제거했다면 생략한 사실·규칙과 독립성 근거를 별도로 기록한다.
사실·제약 불일치, 허용 사건 부재 또는 사실 15개 이상이면 UNKNOWN과 사유를 반환하고 차이 건수를 제시하지 않는다.

| 관찰 항목 | 한 사건에서 대조할 집합 |
|---|---|
| O1 적용·결론 | 발동한 범위와 행위의 쌍. 같은 행위의 주체·양태 변경은 O2에서 확인한다. |
| O2 주체·양태 | 범위/주체/행위/양태 전체 출력 키. 양태만 바뀌어도 차이가 난다. |
| O3 절차·기한 | NOT_FORMALIZED. EGL 0.1은 실제 날짜 계산이나 사건의 상태 전이를 실행하지 않는다. |
| O4 독립 근거 | 범위·행위별 근거 집합과 전후 공통 출력 키별 근거 귀속. 같은 근거가 중복 발동해도 한 번 센다. |

counts는 각 항목에 차이가 있는 사건 수다. 항목은 겹칠 수 있다. effect는 O2 변화, basisOnly는 O2 변화 없이 O4만 바뀐 경우다.
기존 tools/egl.py --compare는 그대로 규칙 ID를 사용한다. 새 도구는 기본적으로 동일한 source 문자열을 같은 근거로 본다.
규칙 번호만 변경하면 차이가 없다. 인용 위치·문구 변경, 복수 인용과 근거 독립성은 사람이 확인한다.
원문 번호도 바뀌면 양쪽의 모든 규칙 ID에 안정적인 근거 ID를 부여한 JSON 파일을 --basis로 전달한다.
다음은 R1이 X로 바뀌고 같은 원문 근거가 유지되는 예다.

~~~json
{"before":{"R1":"원칙","R2":"추가근거"},"after":{"X":"원칙","R2":"추가근거"}}
~~~

## 원본을 보존하는 변이 실험

두 번째 EGL 파일 대신 --mutate로 JSON 변경 배열을 전달하면 파싱한 사본에 순서대로 적용한다.
원문 위치는 원래 규칙의 출처로 보존한다. 이동한 단서는 edits에서 추적한다. 새 근거가 생기면 별도 비교본과 대응표를 작성한다.

~~~sh
d=tests/fixtures/mutations
python3 tools/compare.py "$d/base.egl" --mutate "$d/mode.json" --at 결정일
python3 tools/compare.py "$d/duplicate.egl" --mutate "$d/delete_both.json" --at 결정일
python3 -m unittest discover -s tests -p test_compare.py -v
~~~

[가상 입력](../tests/fixtures/mutations/base.egl)은 미접수 사건의 철회가 불가능하다는 독립 제약을 둔다.
8개 중 6개가 허용된다. [중복 근거 입력](../tests/fixtures/mutations/duplicate.egl)은 독립 출처 두 개와 사실 하나를 사용한다.

| 변경 파일 | 작업 | 기대 결과 |
|---|---|---|
| drop.json | dropCondition으로 최상위 ALL/ANY의 직접 사실 하나 삭제 | 1건의 출력 변화 |
| toggle.json | toggle로 최상위 ALL과 ANY 교체 | 2건의 출력 변화 |
| move.json | moveException으로 R1의 예외를 예외 없는 R2로 이동 | 2건의 출력 변화 |
| mode.json | mode로 의무를 재량으로 변경 | O1 0건, O2 1건 |
| delete1.json 또는 delete2.json | delete로 중복 근거 하나 삭제 | 결론 유지, 근거만 1건 변화 |
| delete_both.json | 두 규칙을 모두 삭제 | 1건의 결론 변화 |

마지막 규칙까지 삭제한 경우 비교용 메모리 안에서 빈 출력으로 평가한다. 파서의 최소 규칙 수는 유지한다.
중첩 조건 일부를 수정할 때는 별도 EGL 사본을 사용한다.

## 증거를 읽고 검증하기

- firstWitness는 사실 선언 순서로 거짓부터 열거한 최초 완전 입력, 규칙 ID를 포함한 전후 출력과 변화량(delta)을 담는다.
- explanations는 해당 항목의 같은 추가·삭제 내역이 모든 허용 보완에서 유지될 때만 사실을 하나씩 지운다. 다른 항목의 결과까지 보장하지 않는다.
  allowedCompletions는 남은 조건에 맞는 허용 사건 수다. SUBSET_MINIMAL은 남은 어느 한 사실도 더 뺄 수 없다는 뜻이다. 가능한 모든 설명 중 최소 개수는 보장하지 않는다.
- --full은 축약을 생략하고 완전 입력을 유지한다. 재생 시에도 같은 옵션을 쓴다.
- --replay는 명령에서 지정한 모델과 옵션으로 전체 열거를 다시 실행해 저장된 JSON과 대조한다. context에 파싱된 모델의 SHA-256, 판본, 시점, 사실, 제약과 근거 대응을 남긴다.
  저장된 명령이나 파일 경로는 실행하지 않는다. 일치하면 REPLAYED, 입력 오류·재생 불일치는 FAILED와 종료값 2다. UNKNOWN은 정상 출력이지만 재생 성공으로 처리하지 않는다.
