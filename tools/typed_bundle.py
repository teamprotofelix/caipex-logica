"""Translation bundle 0.4. Keep the single-model engine as the only case evaluator."""
if __package__:
    from . import model_bundle
    from .compiler.procedure import execute
    from .compiler.migration import canonical, digest
    from .compiler.typed_trace import trace
    from .report import literal, provenance_lines
    from .validate_bundle import TYPED_INPUTS, decode, encode, hashes, require, typed_inputs, typed_snapshot
else:
    import model_bundle
    from compiler.procedure import execute
    from compiler.migration import canonical, digest
    from compiler.typed_trace import trace
    from report import literal, provenance_lines
    from validate_bundle import TYPED_INPUTS, decode, encode, hashes, require, typed_inputs, typed_snapshot


def render(meta, units, index):
    lines = ["", "## 원문과 확장 선언 · 묶음 0.4", "",
             f"해석 {literal(meta['interpretationId'])} · 지정 사건 {literal(meta['caseId'])}",
             "원문 인용과 선언을 연결했다. 해석의 적절성과 법적 판단은 별도 검토가 필요하다."]
    for uid, row in units.items():
        pages = row["pages"]
        lines += ["", f"### {uid} · PDF {pages['start']}~{pages['end']}쪽 · 인쇄 {literal(row['printed'])}",
                  f"{literal(row['section'])} {literal(row['item'])} {literal(row['location'])}",
                  literal(row["quote"])]
        if row["excludedReason"]:
            lines.append("제외 사유 " + literal(row["excludedReason"]))
        for pointer in index["byUnit"][uid]:
            item = index["declarations"][pointer]
            at = item["at"]
            kind = item.get("type") or item.get("kind") or item.get("mode") or pointer.split("/")[1]
            lines.append(f"- {literal(item['name'])} · {literal(kind)} · model.egl {at['line']}행 "
                         f"{at['column']}열 · {literal(pointer)} · 사건 {literal(item['observation'])}")
    if "effects" in index:
        lines.extend(provenance_lines(index))
    if "procedure" in index:
        proc = index["procedure"]
        lines += ["", "## 절차 검사 범위", "",
                  f"{proc['mode']} · {proc['status']} · 규칙 적합성 {index['caseStatus']}",
                  "후보는 입력한 절차와 고정 사실에 한정한다. 유한 순환은 무한 반복을 증명하지 않는다."]
        for item in proc["paths"]:
            lines.append(f"- {item['kind']} · {item['code'] or '별도 관찰'} · {item['id']} · "
                         + " ".join(item["unitIds"]))
            lines.append("  - 처리한 사건 " + literal(item["taken"]))
        if proc["mode"] == "SEARCH":
            lines.append("미검사 질문 " + literal(proc["unexercised"]) + " · 한도와 보류 " + literal(proc["reasons"]))
    return ("\n".join(lines)+"\n").encode()


def generate(inputs, with_evidence=False, delivery=False, candidate=None):
    meta, units, case = typed_inputs(inputs)
    original, data = model_bundle.generate(inputs["model.egl"], inputs["case.json"], with_evidence,
                                           include_terminal=True)
    ir = decode(data, "ir.json")
    require(ir["irVersion"] == meta["irVersion"] and ir["edition"] == meta["edition"],
            "IR 버전 또는 판본 불일치")
    require({f["name"]: f["type"] for f in ir["facts"]} == meta["types"], "선언 타입 불일치")
    run = decode(data, "run.json")
    if ir["irVersion"] == "2.7":
        root = execute(ir, dict(facts=case["facts"], events=[])) if "temporal" in case else run
        result = root["ruleResult"]
        context = dict(run=run, guards=root.get("guards", {}),
                       findings=decode(data, "diagnostics.json"), witnesses=decode(data, "witnesses.jsonl"))
        index = trace(ir, units, case["facts"], result, context)
        version = "LOGICA P42"
    else:
        result = run["caseResult"]
        index = trace(ir, units, case, result)
        version = "LOGICA P41" if "effects" in index else "LOGICA P40"
    index.update(caseId=meta["caseId"], interpretationId=meta["interpretationId"],
                 irSha256=digest(data["ir.json"]), caseStatus=result["status"], inputs=meta["inputs"])
    del data["manifest.json"]  # Compare regenerated artifacts before their enclosing manifest.
    data.update(inputs)
    data["trace.json"] = encode(index)
    data["report.md"] += render(meta, units, index)
    if "context.json" in inputs:
        if __package__:
            from .review_context import integrate
        else:
            from review_context import integrate
        review, section = integrate(meta, units, ir, case, index, data)
        data["context-review.json"] = encode(review)
        data["report.md"] += section
        version = "LOGICA P43"
        if review["status"] == "REVIEW":
            original["status"] = "partial"
    if delivery:
        if __package__:
            from .delivery import attach
        else:
            from delivery import attach
        alternate = None
        if candidate is not None:
            changed = dict(inputs)
            changed["model.egl"] = candidate
            metadata = decode(inputs, "typed.json")
            metadata["inputs"]["model.egl"] = digest(candidate)
            # P43 bindings authenticate only the original model.
            changed.pop("context.json", None)
            metadata["inputs"].pop("context.json", None)
            changed["typed.json"] = encode(metadata)
            check, artifacts = generate(changed)
            alternate = (decode(artifacts, "ir.json"), decode(artifacts, "trace.json"),
                         check["status"], len(decode(artifacts, "diagnostics.json")))
            data["candidate.egl"] = candidate
        attach(data, units, ir, index, original, alternate)
        version = "LOGICA P46"
    files = hashes(data)
    manifest = dict(original, formatVersion="0.4", toolVersion=version, files=files,
                    runId=digest(canonical(files)), interpretationId=meta["interpretationId"],
                    caseId=meta["caseId"], edition=ir["edition"])
    data["manifest.json"] = encode(manifest)
    return manifest, data


def verify(root, trusted=None):
    data = typed_snapshot(root, bundle=True)
    inputs = {k: data[k] for k in TYPED_INPUTS | ({"context.json"} & data.keys())}
    if trusted is not None:
        require(inputs == typed_snapshot(trusted), "신뢰한 0.4 입력과 불일치")
    manifest, expected = generate(inputs, "evidence.json" in data,
                                  "delivery.json" in data, data.get("candidate.egl"))
    for key, value in expected.items():
        require(data[key] == value, f"0.4 재생 불일치 {key}")
    return manifest, data
