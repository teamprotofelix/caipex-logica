# 설계 결정과 운영

v0.2 · P07. 연구보고서의 DSL 도입 보류 의견은 당시의 제안이다. 이후 결정에 따라 한국어 EGL을 채택했다. 원문 해석과 기계 검증의 역할을 분리한다.

1. 현재 ChatGPT가 PDF 구간을 읽고 문장·규칙 대응표와 해석별 EGL을 작성한다. 원문은 별도 보관하고 판본·쪽·항목으로 연결한다.
2. Python 참조 파서가 EGL을 JSON IR로 변환한다. 스키마는 구조를 검사하고 파서는 이름과 참조를 확인한다. 허용된 AST만 해석한다.
3. 완전 열거로 도달성, 충돌 후보, 지정한 효과의 부재, 모델 변화를 검사한다. 반례를 원문으로 돌려보내 진단관이 판정한다. 예측과 실제 실행 결과를 분리한다.
4. Node.js/TypeScript 이식은 향후 검토 사항이다. 동일 예제 IR과 변이 증거로 호환성을 검사하고 시간·산술·예외 우선순위는 의미론 승인 뒤 확장한다. 저장소의 현재 코드에 API 키는 필요 없다.

## 배포

저장소 루트에서 `python3 tools/build.py`로 _site를 만들고 python3 -m http.server 8080 --directory _site로 확인한다. main push 또는 Actions의 수동 실행에서 테스트 후 Pages에 게시한다. PR은 검증만 한다.

[Pages 설정](https://github.com/teamprotofelix/caipex-logica/settings/pages)에서 Source는 GitHub Actions, Custom domain은 logica.moip.ai.kr로 설정한다. DNS의 logica 호스트가 teamprotofelix.github.io를 CNAME으로 가리키는지 확인하고 인증서 준비 후 HTTPS를 적용한다. 사용자 지정 워크플로에서는 CNAME 파일만으로 도메인이 설정되지 않는다. [GitHub 안내](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)


배포 빌드는 GitHub의 GITHUB_SHA 또는 로컬 HEAD를 기록한다. 로컬 변경 내용은 커밋 ID에 반영되지 않으므로 배포 대조는 깨끗한 체크아웃에서 한다. PR에서는 병합 시험 커밋을 사용한다. Pages 게시 전에 임시 디렉터리에서 ZIP을 풀고 `python3 -S tests/offline.py`로 가상 분석을 재생한다.

공개 키트에 추가할 경로는 tools/kit-files.json에서 검토한다. 예제와 시험 입력은 가상 자료인지 직접 확인한 뒤 SHA-256을 등록한다. 자동 검사는 민감한 문장을 모두 식별할 수 없다. 배포 목록 밖의 파일을 _site에 넣지 않는다. release.json은 공개 파일의 해시를, KIT.json은 압축 내부 파일의 해시를 기록한다. 각 목록은 자기 자신을 제외한다. 해시는 전송 오류를 검출하며 작성자를 인증하지 않는다.
