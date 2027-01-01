"""Compare independently supplied readings with EGL. Never alter the parsed model."""
if __package__:
    from .egl_checks import LIMIT, assignments
    from .egl_eval import active, truth
    from .egl_parser import name, parse_expr
    from .source_audit import anchors, audit
else:
    from egl_checks import LIMIT, assignments
    from egl_eval import active, truth
    from egl_parser import name, parse_expr
    from source_audit import anchors, audit


TARGET = ("scope", "actor", "action")
SWAP = {"의무": "허용", "허용": "의무"}


def reading(row, facts):
    for key in TARGET:
        name(row[key])
    if row["mode"] == "필요" and row["action"] not in facts:
        raise ValueError("필요 요건 사실 미선언")
    when = parse_expr(row["when"], facts)
    time_gate = parse_expr(row["timeWhen"], facts) if "timeWhen" in row else None
    if time_gate is not None:
        when = {"ALL": [when, time_gate]}
    return dict(row, when=when, timeWhen=time_gate,
                unless=parse_expr(row["unless"], facts) if row["unless"] is not None else None)


def output(rule, case):
    if active(rule, case):
        return "/".join(rule[k] for k in (*TARGET, "mode"))
    return None


def variants(rule):
    if rule["mode"] in SWAP:
        yield "swapMode", dict(rule, mode=SWAP[rule["mode"]])
    if rule["unless"] is not None:
        yield "dropException", dict(rule, unless=None)
    guard = rule["when"]
    if isinstance(guard, dict):
        op, children = next(iter(guard.items()))
        if op in ("ALL", "ANY"):
            yield "swapOperator", dict(rule, when={"ANY" if op == "ALL" else "ALL": children})


def compare(model, rule, expected):
    # Count rule-local output differences. Other rules may mask a change in a model.
    if len(model["facts"]) > LIMIT:
        return dict(status="UNKNOWN", reason="14개 사실 한도")
    mutants = dict(variants(rule))
    changes = {k: {"count": 0} for k in mutants}
    time_gate = expected["timeWhen"]
    hits = {}
    count = fired = different = 0
    for case in assignments(model):
        count += 1
        actual = output(rule, case)
        wanted = output(expected, case)
        fired += actual is not None or wanted is not None
        if actual != wanted:
            different += 1
            codes = []
            outside_time = time_gate is not None and actual is not None and not truth(time_gate, case)
            # When both rules fire, the difference is in the output alone.
            if actual is None or wanted is None:
                if not outside_time and truth(rule["when"], case) != truth(expected["when"], case):
                    codes.append("TRN-003")
                if bool(rule["unless"] and truth(rule["unless"], case)) != bool(
                        expected["unless"] and truth(expected["unless"], case)):
                    codes.append("COM-002")
            if outside_time or any(rule[k] != expected[k] for k in TARGET):
                codes.append("TRN-004")
            if rule["mode"] != expected["mode"]:
                codes.append("SEM-006")
            for code in codes:
                hits.setdefault(code, dict(input=case, actual=actual, expected=wanted))
        for label, mutant in mutants.items():
            after = output(mutant, case)
            if actual != after:
                changes[label]["count"] += 1
                changes[label].setdefault("first", dict(input=case, before=actual, after=after))
    if not count:
        return dict(status="UNKNOWN", reason="배경 제약 모순")
    result = dict(status="ENUMERATED", cases=count, different=different, witnesses=hits, mutations=changes)
    if not fired:
        result.update(status="UNKNOWN", reason="양쪽 규칙 모두 미발동")
    return result


def inspect_translation(units, progress, models):
    coverage = audit(units, progress, models)
    rows = progress.get("translationChecks", [])
    rules = {(key, rule["id"]): rule for key, model in models.items() for rule in model["rules"]}
    seen = set()
    results, candidates = [], []
    if coverage["status"] == "NOT_RUN":
        raise ValueError("번역 대조에는 원문 inventory 필요")
    planned = {r["unitId"] for r in progress["inventory"]}
    verified = set(coverage["formalized"]) | set(coverage["excluded"])
    for uid in coverage["missing"]:
        candidates.append(dict(code="TRN-001", unitIds=[uid], reason="대응표 누락"))
    for rid in coverage["orphanRules"]:
        candidates.append(dict(code="TRN-002", ruleId=rid, reason="원문 연결 불일치"))
    unknown = coverage["status"] != "complete" or not rows
    for row in rows:
        key, rid = row["model"], row["ruleId"]
        pair = key, rid
        if pair in seen or key not in models:
            raise ValueError(f"중복 검사 또는 미등록 모델 {pair}")
        seen.add(pair)
        expected = reading(row, models[key]["facts"])
        ids = set(row["unitIds"])
        if not ids <= planned:
            raise ValueError(f"원문 목록 밖의 해석 근거 {rid}")
        base = dict(model=key, ruleId=rid, unitIds=sorted(ids))
        rule = rules.get(pair)
        if rule is None:
            results.append(dict(base, rationale=row["rationale"], expected=expected, actual=None,
                                status="UNKNOWN", reason="예상 규칙 없음"))
            candidates.append(dict(base, code="TRN-001", reason="예상 규칙 없음"))
            unknown = True
            continue
        refs = anchors(rule)
        for code, delta in (("TRN-001", ids - refs), ("TRN-002", refs - ids)):
            if delta:
                candidates.append(dict(base, code=code, unitIds=sorted(delta), reason="해석과 규칙의 출처 차이"))
        if not refs or not (ids | refs) <= verified:
            result = dict(status="UNKNOWN", reason="원문 미확인")
        else:
            result = compare(models[key], rule, expected)
        unknown |= result["status"] != "ENUMERATED"
        results.append(dict(base, rationale=row["rationale"], actual=rule, expected=expected, **result))
        for code, witness in result.get("witnesses", {}).items():
            candidates.append(dict(base, code=code, witness=witness))
    return dict(status="partial" if unknown else "complete", sourceStatus=coverage["status"],
                unresolved=progress["unresolved"], held=coverage["held"],
                checks=results, unchecked=[list(pair) for pair in sorted(rules.keys() - seen)],
                candidates=candidates, expertReview="NOT_RUN")


def compare_cases(ir, cases):
    """Score determinate whole-model outputs only, preserving unscored observations."""
    if __package__:
        from .compiler.reference import evaluate
    else:
        from compiler.reference import evaluate

    rows = []
    counts = dict(MATCH=0, MISMATCH=0, UNCONFIRMED=0, UNKNOWN=0, OUTSIDE=0)
    for case in cases:
        result = evaluate(ir, case["input"])
        actual = sorted(result["outputs"])
        expected = case["expected"]
        status = result["status"]
        if status == "COMPATIBLE" and (None in result["activation"].values()
                                       or None in result["constraints"]):
            status = "UNKNOWN"
        if expected is None:
            verdict = "UNCONFIRMED"
        elif status != "COMPATIBLE":
            verdict = status
        else:
            verdict = "MATCH" if sorted(expected) == actual else "MISMATCH"
        counts[verdict] += 1
        record = dict(case, verdict=verdict, evaluation=status,
                      actual=actual if status == "COMPATIBLE" else None,
                      activation=result["activation"], evidence=result["evidence"])
        if verdict == "MISMATCH":
            record.update(missing=sorted(set(expected)-set(actual)),
                          unexpected=sorted(set(actual)-set(expected)))
        rows.append(record)
    scored = counts["MATCH"] + counts["MISMATCH"]
    return dict(counts=counts, scored=scored,
                mismatchRate=counts["MISMATCH"]/scored if scored else None, cases=rows)
