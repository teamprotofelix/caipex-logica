"""Rebuild optional review inputs from the verified 0.4 snapshot."""
if __package__:
    from . import authorities, concepts, revision
    from .compiler.migration import canonical
    from .report import literal
    from .validate_bundle import decode, require
else:
    import authorities, concepts, revision
    from compiler.migration import canonical
    from report import literal
    from validate_bundle import decode, require


def exact(value, keys, label):
    require(isinstance(value, dict) and value.keys() == set(keys), f"{label} 필드 오류")


def compare_revision(raw, model, facts, case_id):
    exact(raw, ("beforeModel", "policy"), "개정")
    require(isinstance(raw["beforeModel"], str) and isinstance(raw["policy"], dict)
            and "cases" not in raw["policy"], "구판 원문과 사건 없는 개정 정책 필요")
    plan = dict(raw["policy"], cases=[dict(id=case_id, facts=facts)])
    return revision.compare(raw["beforeModel"].encode(), model, plan)


def diagnostic_links(data, index, result, facts):
    rules = result.get("authorities", {}).get("results", [])
    terms = result.get("concepts", {}).get("concepts", {})
    paths = {p["id"]: p for p in index.get("procedure", {}).get("paths", [])}
    witnesses = {w["witnessId"]: w["input"] for w in decode(data, "witnesses.jsonl")}
    links = []
    for i, finding in enumerate(decode(data, "diagnostics.json")):
        wid = finding.get("witnessId", "case")
        ids = [r["id"] for r in finding.get("rules", [])]
        units = {u for r in finding.get("rules", []) for u in r["unitIds"]}
        if "states" in finding:
            for item in index["declarations"].values():
                if item.get("kind") == "states" and item["name"] in finding["states"]:
                    units.update(item["unitIds"])
        elif "current" in finding or "witnessId" in finding:
            units.update(paths.get(wid, {}).get("unitIds", []))
        related = {r["id"] for r in result.get("authorities", {}).get("rules", {}).values()
                   if units.intersection(r["unitIds"])} - set(ids)
        row = dict(index=i, witnessId=wid, ruleIds=ids, unitIds=sorted(units),
                   concepts=[k for k, t in terms.items() if t["unitId"] in units],
                   citations=[r for r in rules if r["link"]["ruleId"] in ids],
                   sharedUnitCitations=[r for r in rules if r["link"]["ruleId"] in related])
        if "revision" in result:
            policy = result["revision"]["policy"]
            sample = witnesses.get(wid, facts)
            if "procedure" in index and wid in witnesses:
                sample = sample["facts"]
            selected, reason = revision.select(policy, sample)
            row.update(selectionReason=reason, edition=policy[selected]["edition"] if selected else None)
        links.append(row)
    return links


def integrate(meta, units, ir, case, index, data):
    raw = decode(data, "context.json")
    options = {"concepts", "authorities", "revision"}
    require(isinstance(raw, dict) and raw.keys() & options and
            raw.keys() <= options | {"binding", "expected"}, "보조 검사 원자료 필요")
    binding = {k: meta[k] for k in ("edition", "interpretationId", "caseId")}
    binding["inputs"] = {k: v for k, v in meta["inputs"].items() if k != "context.json"}
    require(raw.get("binding") == binding, "보조 검사 판본·모델·원문·사건 불일치")
    base = dict(sourceId=meta["edition"], edition=meta["edition"],
                mapSha256=binding["inputs"]["source-map.jsonl"])
    result = dict(binding=binding, notRun=sorted(options - raw.keys()))
    pending = False
    if "concepts" in raw:
        part = raw["concepts"]
        exact(part, ("concepts", "relations"), "개념")
        dictionary = [dict(factId=f["name"], name=f["name"], definition=f.get("definition"),
                           unitIds=index["declarations"][f"/facts/{i}"]["unitIds"])
                      for i, f in enumerate(ir["facts"])]
        terms = concepts.inspect_terms(base | part, units.values(), dictionary)
        require(all(not units[a]["excludedReason"] for a in terms["anchors"]), "제외 단위 개념 연결")
        result["concepts"] = terms
        pending = terms["status"] == "REVIEW"
    if "authorities" in raw:
        part = raw["authorities"]
        exact(part, ("authorities", "links"), "근거")
        refs = dict(base, **part, model=meta["interpretationId"],
                    modelSha256=binding["inputs"]["model.egl"])
        audit = authorities.inspect_links(refs, units.values(), ir)
        result["authorities"] = audit
        pending |= audit["status"] == "REVIEW"
    facts = case["facts"] if ir["irVersion"] == "2.7" else case
    if "revision" in raw:
        diff = compare_revision(raw["revision"], data["model.egl"], facts, meta["caseId"])
        result["revision"] = diff
        pending |= bool(diff["pending"]) or diff["cases"][meta["caseId"]]["selected"] != "after"
    result["diagnostics"] = diagnostic_links(data, index, result, facts)
    pending |= any("edition" in d and d["edition"] != meta["edition"] for d in result["diagnostics"])
    result["status"] = "REVIEW" if pending else "CHECKED"
    if "expected" in raw:
        require(canonical(raw["expected"]) == canonical(result), "저장한 보조 검사 결과 재계산 불일치")
    return result, render(result)


def render(result):
    lines = ["", "## 개념·인용·개정 검토", "", "검토 상태 " + literal(result["status"]),
             "생략한 검사 " + literal(result["notRun"]),
             "등록한 자료를 대조했다. 법적 효력과 인용의 타당성은 별도 확인이 필요하다."]
    if "concepts" in result:
        terms = result["concepts"]
        for term in terms["concepts"].values():
            lines.append(f"- {literal(term['id'])} · {literal(term['name'])} ({literal(term['scope'])}) "
                         f"· {literal(term['definition'])} · {literal(term['unitId'])}")
        for key, title in (("homonyms", "동명 용어"), ("pending", "미승인 동의어"), ("findings", "개념 관계")):
            lines.append(f"- {title} {literal(terms[key])}")
        for key in terms["pending"]:
            rel = terms["relations"][key]
            lines.append(f"  - {literal(key)} · {literal(rel['from'])} ↔ {literal(rel['to'])} · {literal(rel['unitId'])}")
    if "authorities" in result:
        audit = result["authorities"]
        lines.append("- 인용 미등록 규칙 " + literal(audit["missingCitations"]))
        for item in audit["results"]:
            link = item["link"]
            entry = audit["authorities"].get(link["authorityId"], {})
            lines.append(f"- {literal(link['ruleId'])} · {literal(link['authorityId'])} · "
                         f"{literal(link['edition'])} · {literal(link['article'])} · {literal(entry.get('source', '출처 미확인'))} · "
                         f"{literal(link['expert'])} · {literal(item['codes'])}")
            if "movedTo" in entry:
                dest = audit["authorities"][entry["movedTo"]]
                lines.append("  - 이동 대상 " + literal([dest["title"], dest["edition"], dest["article"]]))
    if "revision" in result:
        diff = result["revision"]
        row = diff["cases"][result["binding"]["caseId"]]
        lines += ["- 개정 근거 " + literal(diff["policy"]["source"]),
                  "- 경과규정 " + literal(diff["policy"]["transition"]),
                  "- 지정 사건 판본·사유·비교 " + literal([row["edition"], row["selectionReason"], row["comparison"]]),
                  "실행한 모델은 입력한 신판이다. 구판 선택 또는 판본 미확정 시 신판 결과의 적용을 보류한다."]
    for row in result["diagnostics"]:
        lines.append(f"- diagnostics.json[{row['index']}] · {literal(row['witnessId'])} · "
                     f"개념 {literal(row['concepts'])} · 인용 {literal(row['citations'])}")
        if row["sharedUnitCitations"]:
            lines.append("  - 동일 원문 단위의 참고 인용(직접 근거 미확인) " + literal(row["sharedUnitCitations"]))
        if "edition" in row:
            lines.append("  - 해당 입력의 판본과 선택 사유 " + literal([row["edition"], row["selectionReason"]]))
    return ("\n".join(lines) + "\n").encode()
