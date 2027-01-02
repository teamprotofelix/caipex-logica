"""Build diagnostic cards only from regenerated typed artifacts."""
from difflib import unified_diff

if __package__:
    from . import model_bundle
    from .report import literal
    from .validate_bundle import decode, encode, require
else:
    import model_bundle
    from report import literal
    from validate_bundle import decode, encode, require


def replay(ir, case, witness=None):
    if ir["irVersion"] == "2.7":
        run = model_bundle.trace_run(ir, case)
        if witness is not None:
            require(run["steps"] == witness["steps"] and run["status"] == witness["status"],
                    "절차 반례 재생 불일치")
        result = run["ruleResult"]
        observed = dict(procedure=run["status"], current=run["current"], consumed=run["consumed"])
    else:
        result = model_bundle.execute(ir, case)
        require(witness is None or result == witness["result"], "반례 재생 불일치")
        observed = {}
    for key in ("status", "outputs", "conflicts", "pendingConflicts", "modalStatus", "deadlines"):
        if key in result:
            observed[key] = result[key]
    return observed


def references(index, finding, wid):
    entries = index["declarations"]
    if "procedure" in index:
        path = next(p for p in index["procedure"]["paths"] if p["id"] == wid)
        pointers = set(path["pointers"])
        refs = set(path["unitIds"])
        if wid == "case":
            # Include alternatives outside the recorded path (e.g. unreachable states).
            pointers.update(p for p in entries if p.startswith(("/procedure/", "/rules/")))
        if finding.get("kind") == "LATE":
            pointers.update(p for p, e in entries.items() if p.startswith("/deadlines/")
                            and e["name"] == finding["check"]["deadline"])
    else:
        rules = finding["rules"]
        pointers = {p for p, e in entries.items() if any(
            e["name"] == r["id"] and e["at"] == r["at"] for r in rules)}
        require(len(pointers) == len(rules), "규칙 위치 불일치")
        refs = set()
    require(pointers, "진단 원문 연결 누락")
    links = []
    for p in sorted(pointers):
        e = entries[p]
        refs.update(e["unitIds"])
        links.append(dict(pointer=p, name=e["name"], line=e["at"]["line"], unitIds=e["unitIds"]))
    require(refs, "인용 누락")
    return links, sorted(refs)


def explain(item):
    tag = item.get("kind", item.get("state"))
    if tag == "MISSING_PREDECESSOR":
        check = item["check"]
        return f"{check['before']} 없이 {check['event']}에 도달하는 경로가 있다."
    if tag == "LATE":
        return f"사건일 {item['actual']}이 계산 기한 {item['due']}을 넘는다."
    return {
        "DEADLOCK": "현재 사실에서 더 진행할 수 없는 경로가 있다.",
        "CYCLE": "이미 방문한 상태로 돌아가는 유한 경로가 있다.",
        "REJECTED": "현재 상태에서 입력한 사건 순서를 처리할 수 없다.",
        "UNKNOWN": "조건이나 판단이 미확정이므로 결론을 보류한다.",
        "CASE": "지정 사건에서 서로 양립하기 어려운 결론이 함께 나왔다.",
        "CANDIDATE": "탐색한 사건에서 서로 양립하기 어려운 결론이 함께 나왔다.",
        "structurallyUnreachable": "초기 상태에서 연결되지 않은 상태가 있다.",
        "caseUnreachable": "지정 사실에서 도달하지 못한 상태가 있다.",
        "blockedStates": "진행이 막히는 상태가 있다.",
    }.get(tag, "지정 사건의 처리 상태와 전이 조건을 검토한다.")


def attach(data, units, ir, index, manifest, alternate):
    require(all(u["quote"].strip() for u in units.values() if not u["excludedReason"]), "인용 누락")
    findings = decode(data, "diagnostics.json")
    witnesses = {w["witnessId"]: w for w in decode(data, "witnesses.jsonl")}
    context = decode(data, "context-review.json")["status"] if "context.json" in data else "미제공"
    cards = []
    summary = dict(edition=ir["edition"], status=manifest["status"], context=context,
                   count=len(findings), diagnostics=cards)
    if alternate:
        other, trace, status, count = alternate

        def anchors(t):
            return {p: (e["name"], e["unitIds"]) for p, e in t["declarations"].items()}

        require(anchors(index) == anchors(trace), "수정안 선언 또는 인용 변경")
        diff = list(unified_diff(*(data[k].decode("utf-8-sig").splitlines()
                                   for k in ("model.egl", "candidate.egl")), n=0, lineterm=""))
        summary["candidate"] = dict(status=status, count=count, irSha256=trace["irSha256"],
                                    context="미실시", changes=diff[2:])
    for n, item in enumerate(findings, 1):
        wid = item.get("witnessId", "case")
        witness = witnesses.get(wid)
        require(witness is not None or wid == "case", "반례 누락")
        case = witness["input"] if witness else decode(data, "case.json")
        before = replay(ir, case, witness)
        links, refs = references(index, item, wid)
        card = dict(id=item.get("findingId", f"D{n}"), finding=item, witnessId=wid,
                    input=case, observation=explain(item), before=before, declarations=links, unitIds=refs,
                    translation="발동 조건과 예외, 사건 순서가 인용문과 일치하는가?",
                    source="번역을 확인한 뒤에도 같은 대상과 시점에 판단 차이가 남는가?")
        if alternate:
            card["after"] = replay(other, case)
        cards.append(card)
    data["delivery.json"] = encode(summary)
    appendix = data["report.md"].replace(b"\n## D", "\n## 상세 근거 D".encode())
    data["report.md"] = render(summary, units) + appendix


def render(summary, units):
    lines = ["# 통합 진단보고서", "",
             f"{literal(summary['edition'])} · 진단 {summary['count']}건 · 실행 {summary['status']} · "
             f"개념·인용 검토 {summary['context']}",
             "진단 건수는 diagnostics.json의 기록 수다. 같은 쟁점이 여러 사건에 나타날 수 있다.",
             "재생 결과는 모델 관찰이다. 번역 오류와 원문 문제는 각각 검토가 필요하다. "
             "partial은 보류가 남은 결과이며 0건도 무결성을 보장하지 않는다."]
    if "candidate" in summary:
        check = summary["candidate"]
        lines.append(f"가상 수정안 candidate.egl · 모델 재검사 {check['count']}건 · {check['status']} · "
                     "보조 검토 미실시 · 수정의 타당성은 미확정이다.")
        lines.extend("- " + literal(change) for change in check["changes"])
    else:
        lines.append("수정안 미제공 · 재검사 미실시")
    for card in summary["diagnostics"]:
        item = card["finding"]
        label = item.get("claim") or item.get("kind") or item["state"]
        lines += ["", f"## {card['id']} · {literal(label)} · {card['witnessId']}", "",
                  literal(card["observation"]), "",
                  f"- 재현 입력 {literal(card['input'])}", f"- 모델 재생 {literal(card['before'])}"]
        detail = {k: v for k, v in item.items() if k not in ("rules", "irSha256", "findingId", "witnessId")}
        lines.append("- 검사 항목 " + literal(detail))
        if "after" in card:
            lines.append(f"- 수정 후 {literal(card['after'])}")
        for uid in card["unitIds"]:
            u = units[uid]
            lines.append(f"- {uid} · PDF {u['pages']['start']}~{u['pages']['end']}쪽 · "
                         f"{literal(u['location'])} · {literal(u['quote'])}")
        for d in card["declarations"]:
            lines.append(f"- {literal(d['name'])} · model.egl {d['line']}행 · ir.json "
                         f"{literal(d['pointer'])} · {' '.join(d['unitIds'])}")
        lines += ["- 번역 검토 · " + card["translation"], "- 원문 검토 후보 · " + card["source"]]
    return ("\n".join(lines)+"\n\n---\n\n").encode()
