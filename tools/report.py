"""Render only the repository template. Untrusted strings are inert Markdown code spans."""
import json
from pathlib import Path
from string import Template

TEMPLATE = Path(__file__).resolve().parents[1] / "templates/report.md"


def literal(value):
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False)
    return "`" + " ".join(value.replace("`", "ˋ").splitlines()) + "`"


def render(manifest, source, data, details, files, coverage):
    progress = source["progress"]
    units = source["sourceMap"]
    runs = data["run"]["checks"]
    findings = data["diagnostics"]
    unknown = sum(r["status"] != "ENUMERATED" for r in runs)
    requested = manifest["requested"]
    summary = (f"**{manifest['status']}** · {literal(manifest['edition'])} · 시행일 {manifest['effective'] or '미확인'}"
               f" · 요청 {requested['start']}~{requested['end']}쪽\n\n"
               f"원문 {len(units)}개 중 규칙 연결 {sum(bool(u['ruleIds']) for u in units)}개. "
               f"질문 {len(runs)}개 중 열거 완료 {len(runs)-unknown}개, 미확인 {unknown}개. "
               f"기록한 진단 {len(findings)}건. 전문가 확인은 미실시.\n\n"
               f"완료 구간 {literal(progress['done'])} · 부분 {literal(progress['partial'])} · "
               f"보류 {literal(progress['blocked'])} · 미처리 {literal(progress['pending'])}")
    if coverage["status"] != "NOT_RUN":
        summary += (f"\n\n원문 목록 대조 {coverage['status']} · 전체 {coverage['total']}개 · "
                    f"형식화 {coverage['formalizedRate']:.1%} · 제외 {coverage['excludedRate']:.1%}")
        for key, label in (("uncoveredPages", "목록 없는 쪽"), ("missing", "누락"), ("unexpected", "목록 밖"), ("held", "보류"),
                           ("duplicates", "중복"), ("problems", "위치와 귀속"), ("orphanRules", "고아 규칙")):
            if coverage[key] and (key != "duplicates" or any(coverage[key].values())):
                summary += f"\n\n{label} {literal(coverage[key])}"
    translation = data.get("translation-audit")
    if translation:
        summary += (f"\n\n번역 대조 {translation['status']} · 가정 {len(progress['translationChecks'])}개 · "
                    f"별도 후보 {len(translation['candidates'])}건 · 미지정 규칙 {len(translation['unchecked'])}개")
    if findings:
        summary += "\n\n주요 발견 · " + " / ".join(dict.fromkeys(
            f"{d['code']} {d['impact']}" for d in findings))
    locations = {}
    rows = []
    for u in units:
        pages = u["pages"]
        uid = u["unitId"]
        locations[uid] = (f"{uid} PDF {pages['start']}~{pages['end']}쪽 / 인쇄 {literal(u['printed'])} "
                          f"{literal(u['section'])} {literal(u['item'])} {literal(u['location'])}")
        rows.append(f"- {locations[uid]} · {literal(u['quote'])} → {literal(u['ruleIds'] or u['excludedReason'])}")
    if coverage["status"] != "NOT_RUN":
        rows.append("\n### 원문 위치와 규칙 역추적")
        for row in coverage["inventory"]:
            span = row["pages"]
            line = (f"- {row['unitId']} · PDF {span['start']}~{span['end']}쪽 · 인쇄 {literal(row['printed'])} "
                    f"· {literal(row['kind'])} {literal(row['location'])}")
            if "cell" in row:
                cell = row["cell"]
                line += f" · {literal(cell['table'])} {cell['row']}행 {cell['column']}열"
            if "parentId" in row:
                line += f" · 귀속 {row['parentId']}"
            if "holdReason" in row:
                line += f" · 보류 {literal(row['holdReason'])}"
            rows.append(line)
        rows.append("\n### 규칙별 근거")
        for rid, trace in sorted(coverage["rules"].items()):
            rows.append(f"- {literal(trace['model'])} {literal(rid)} → {literal(trace['unitIds'])}")
    checks = []
    reviewed = set()
    questions = {q["questionId"]: q for q in source["checks"]}
    for run in runs:
        qid = run["questionId"]
        q, result = questions[qid], details[qid]
        count = run["findingCount"]
        text = (f"### {literal(qid)} · {literal(q['model'])} · {run['status']}\n\n"
                f"전제 {literal(q['rationale'])} · 대상 {literal(q['observe'])}\n\n")
        if q.get("strategy") == "independent":
            plan = run.get("domain")
            if plan:
                text += (f"독립 탐색 · 전체 사실 {plan['totalFacts']}개 · 질문 사실 {literal(plan['questionFacts'])} "
                         f"· 관련 규칙 {literal(plan['questionRules'])} · 실제 부분 할당 {plan['visited']}건 "
                         f"· 전체 모델 반례 재생 {plan['replayed']}건. ")
                if "cases" in result:
                    text += (f"전체 조합 환산 {run['attempted']}건, 허용 {run['allowed']}건, "
                             f"제약 제외 {run['excluded']}건. ")
        else:
            text += f"시도 {run['attempted']}건, 허용 {run['allowed']}건, 제약 제외 {run['excluded']}건. "
        if run["stopReason"]:
            text += f"판정 보류 {literal(run['stopReason'])}"
        elif q["compare"]:
            text += (f"전후 모델 {literal(q['compare'])} · 전체 출력 변화 {literal(result['counts'])}. "
                     "O3 절차·기한은 NOT_FORMALIZED. 변화 자체는 결함으로 집계하지 않았다.")
        else:
            reviewed.add(q["model"])
            text += f"LOG-001·002·003 검토. 진단 {count}건. "
            if q["requiredWhen"] is None:
                text += "판단 의무 미지정으로 COM-001 제외. "
            else:
                text += (f"COM-001 필수 영역 {literal(q['requiredWhen'])} {result['requiredCases']}건, "
                         f"적용 밖 {result['outsideCases']}건. ")
            text += f"TRN-006 예상 사건 {len(q.get('expectedCases', []))}건."
        checks.append(text)
    snippets = {}
    for path, content in files.items():
        if path.endswith(".egl"):
            for line in content.decode("utf-8-sig").splitlines():
                words = line.split()
                if words and words[0] == "규칙":
                    snippets[words[1]] = literal(line)
    items = []
    for d in findings:
        items.append(f"### {d['findingId']} · {d['code']} · {literal(d['questionId'])} · {d['layer']}\n\n"
                     f"{d['impact']} · {literal(d['claim'])} · {d['verification']}\n\n"
                     + " / ".join(locations[u] for u in d["unitIds"]) + "\n\n"
                     + "\n\n".join(snippets[r] for r in d["ruleIds"]) + "\n\n"
                     + f"근거 {literal(d['evidenceIds']) if d['evidenceIds'] else '전체 허용 사건 열거'} "
                     + f"· 권고 {d['improvement']}")
    if translation:
        checks.append("### 번역 가정과 규칙별 가상 변이\n\n"
                      "변이는 원문 결함으로 집계하지 않는다. 상세 근거는 translation-audit.json에 있다. "
                      f"대조 미지정 {literal(translation['unchecked'])}")
        for row in translation["checks"]:
            checks.append(f"{literal(row['model'])} {literal(row['ruleId'])} · {literal(row['unitIds'])} · "
                          f"{literal(row['rationale'])} · {row['status']}\n\n"
                          + (literal(row["reason"]) if row["status"] == "UNKNOWN" else
                             f"허용 {row['cases']}건 중 차이 {row['different']}건 · 변이 {literal(row['mutations'])}"))
        for candidate in translation["candidates"]:
            label = " / ".join(literal(candidate[k]) for k in ("model", "ruleId", "unitIds") if k in candidate)
            text = f"### {candidate['code']} · 번역 검토 후보 · 전문가 미확인\n\n{label}"
            if "witness" in candidate:
                hit = candidate["witness"]
                text += (f"\n\n입력 {literal(hit['input'])} · EGL {literal(hit['actual'] or '미발동')} "
                         f"· 해석 가정 {literal(hit['expected'] or '미발동')}")
            else:
                text += " · " + literal(candidate["reason"])
            items.append(text)
    evidence = []
    for w in data["witnesses"]:
        evidence.append(f"### {w['witnessId']} · {literal(w['questionId'])} · {literal(w['description'])}\n\n"
                        f"입력 {literal(w['input'])} · 제약 {literal(w['constraints'])}\n\n"
                        f"발동 {literal(w['active'])} · 미발동 {literal(w['excluded'])}\n\n"
                        f"출력 {literal(w['before'])} · 비교 후 {literal(w['after']) if w['after'] is not None else '해당 없음'}")
    all_models = {p[7:-4] for p in files if p.startswith("models/")}
    limits = (f"단일 모델 검사 미완료 {literal(sorted(all_models-reviewed))} · "
              f"미해결 참조 {literal(progress['unresolved'])} · 다음 작업 {literal(progress['next'] or '전문가 검토')}\n\n"
              "전후 비교는 지정된 모델 쌍에만 적용한다. 별도 수정본이 없으면 수정 후 재검사는 미실시다. "
              "첫 반례 수와 전체 사건 수는 다르다. 원문 판독과 법적 타당성은 별도 검토가 필요하다.\n\n"
              "판본의 시행 당시 조문·판례와 예외 귀속을 공식 원문에서 확인한다. "
              "이어가려면 원문과 progress.json, facts.json을 대조하고 미처리 구간을 반영해 새 폴더로 review를 실행한다.\n\n"
              "재생 명령은 `python3 tools/logica.py replay --bundle <묶음경로>`이다. 파일 목록은 manifest.json에 있다.")
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        summary=summary, sources="\n".join(rows), checks="\n\n".join(checks) or "질문 없음",
        findings="\n\n".join(items) or "기록된 발견 없음. 미확인 질문은 위 실행 결과를 참조한다.",
        evidence="\n\n".join(evidence) or "저장된 반례 없음.", limits=limits)
