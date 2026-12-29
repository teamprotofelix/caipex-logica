# 설계 결정과 운영

2026.12.29 · v0.1. 연구보고서의 DSL 도입 보류 의견은 당시의 제안이다. 이후 결정에 따라 한국어 EGL을 채택했다. 원문 해석과 기계 검증의 역할을 분리한다.

1. 현재 ChatGPT가 PDF 구간을 읽고 문장·규칙 대응표와 해석별 EGL을 작성한다. 원문은 별도 보관하고 판본·쪽·항목으로 연결한다.
2. Python 참조 파서가 EGL을 JSON IR로 변환한다. 스키마는 구조를 검사하고 파서는 이름과 참조를 확인한다. 허용된 AST만 해석한다.
3. 완전 열거로 도달성, 충돌 후보, 지정한 효과의 부재, 모델 변화를 검사한다. 반례를 원문으로 돌려보내 진단관이 판정한다. 예측과 실제 실행 결과를 분리한다.
4. 다음 단계에서 Node.js/TypeScript에 parser, checker, source-map, Studio를 분리한다. 동일 예제 IR과 변이 증거로 호환성을 검사하고 시간·산술·예외 우선순위는 의미론 승인 뒤 확장한다. 저장소의 현재 코드에 API 키는 필요 없다.

## 배포

python3 tools/build.py로 _site를 만들고 python3 -m http.server 8080 --directory _site로 확인한다. main push 또는 Actions의 수동 실행에서 테스트 후 Pages에 게시한다. PR은 검증만 한다.

[Pages 설정](https://github.com/teamprotofelix/caipex-logica/settings/pages)에서 Source는 GitHub Actions, Custom domain은 logica.moip.ai.kr로 설정한다. DNS의 logica 호스트가 teamprotofelix.github.io를 CNAME으로 가리키는지 확인하고 인증서 준비 후 HTTPS를 적용한다. 사용자 지정 워크플로에서는 CNAME 파일만으로 도메인이 설정되지 않는다. [GitHub 안내](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)
