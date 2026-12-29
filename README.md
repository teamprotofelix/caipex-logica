# CAIPEX LOGICA

**심사기준에서 한 조건을 지우면 어떤 사건의 판단이 달라질까요?**

한국어 특허·실용신안 심사기준을 EGL(Examination Guidelines Language)로 옮겨 검토하는 공개 연구 프로젝트입니다. 원문에서 조건과 예외를 추출하고, 규칙을 바꾼 뒤 결론과 적용 근거가 달라지는 사건을 찾습니다.

[웹사이트](https://logica.moip.ai.kr/) · [ChatGPT 실행 지침](CHATGPT.md) · [예제](examples/notice.egl) · [연구보고서](docs/LITERATURE_REVIEW.md) · [Actions](https://github.com/teamprotofelix/caipex-logica/actions)

## 지금 사용하기

ChatGPT에 심사기준 PDF를 첨부하고 다음 문장을 붙여 넣으세요. 저장소 접근이 어려우면 [지침 원본](https://raw.githubusercontent.com/teamprotofelix/caipex-logica/main/CHATGPT.md)을 내려받아 함께 첨부하세요.

> https://github.com/teamprotofelix/caipex-logica 의 CHATGPT.md와 docs/EGL.md를 읽고 첨부한 심사기준을 EGL과 JSON IR로 변환해 줘. 원문과 대조하여 예외 누락, 모순, 판단 공백, 중복을 검토하고 구체적인 반례와 개선안을 제시해 줘. 처리 범위와 미검증 부분을 명시해 줘.

- **짧은 실습** · “PDF 801쪽 제8부 제3장 (1)과 (3)의 재통지 허용 경로를 비교해 줘. (3)을 빼면 어떤 사건이 달라져?”
- **전권 작업** · “docs/batches.csv에 따라 1쪽부터 순차 처리하고, 배치마다 원문 대응표·EGL·IR·진단표·이어하기 기록을 저장해 줘.”
- **개정 영향** · “개정 전후의 사건 범위와 사실을 정렬하고 결론·재량·절차·근거가 달라지는 사례를 구분해 줘.”

현재 v0.1에서는 ChatGPT가 원문을 해석하고 Python 참조 검사기가 작성한 EGL을 분석합니다. 웹사이트는 안내와 실습을 제공합니다. PDF 자동 업로드 분석 및 Node.js Studio는 향후 개발 대상입니다. 공공기관의 공식 유권해석이나 개별 출원 판단을 제공하지 않습니다.

## 처음 실행하는 예제

Python 3.10 이상으로 저장소 루트에서 실행합니다. 기존 EGL 명령은 표준 라이브러리만 사용합니다. 아래 네 번째 명령은 새 질문 검사와 시험용 jsonschema를 설치합니다. 가상환경 사용을 권장합니다.

~~~sh
python tools/egl.py examples/notice.egl --ir
python tools/egl.py examples/notice.egl --compare examples/notice-mutant.egl
python tools/egl.py examples/amend.egl --target 출원/출원인/명세서등보정
python -m pip install -r schema/requirements-test.txt
python tools/egl.py examples/amend.egl --checks examples/amend.checks.json
python -m unittest discover -s tests -v
python tools/build.py
~~~

두 번째 명령은 의도적으로 N3를 제거한 변이와 원모델을 비교합니다. 독립 사실 9개, 512개 이진 조합에서 effect와 basisOnly 양쪽 증거가 나옵니다. 이는 특정 해석에서의 모델 차이입니다. 세 번째는 출력이 없는 사건을 탐색합니다. 다섯 번째는 [보정 검증 가정](examples/amend.checks.json)에 따라 32개 사건 중 불가 판단을 요구한 8개에서만 공백을 검사합니다.

## 번역 결과를 진단보고서로 만들기

[통합 실행 안내](docs/REVIEW.md)의 가상 예제로 시작할 수 있습니다. ChatGPT가 준비한 원문 대응표, 사실 사전, EGL, 질문, 진행표를 입력합니다. PDF 판독과 자연어 해석은 실행기 밖에서 수행합니다.

~~~sh
python3 tools/logica.py review --input tests/fixtures/review/basic --out private/run01
python3 tools/logica.py validate --bundle private/run01
python3 tools/logica.py replay --bundle private/run01
python3 tools/logica.py pack --bundle private/run01 --out private/run01.zip
~~~

## 자료 지도

| 작업 | 자료 |
|---|---|
| 판본 확인과 배치 분할 | [자료 설명](docs/SOURCE.md) · [854쪽 색인](docs/batches.csv) |
| DSL 작성과 변환 | [문법과 의미론](docs/EGL.md) · [IR 스키마](schema/ir.schema.json) · [IR 예시](examples/notice.ir.json) |
| 사례 학습 | [청구항](examples/claims.egl) · [보정](examples/amend.egl) · [재통지](examples/notice.egl) · [의도적 변이](examples/notice-mutant.egl) |
| 검증 | [진단 59종](docs/DIAGNOSTICS.md) · [검사기](tools/egl.py) · [회귀시험](tests/test_egl.py) |
| 연구와 운영 | [설계 및 배포](docs/ARCHITECTURE.md) · [선행자료 37건](docs/LITERATURE_REVIEW.md) |

원본 PDF, 개인 사건 문서와 비밀키는 커밋하지 마세요. 기여 시 가상 사건과 재현 가능한 최소 규칙, 기대 결과를 함께 제시해 주세요.
