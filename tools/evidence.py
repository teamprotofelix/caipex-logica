"""Recompute witness reductions from trusted source, never from saved proof claims."""
import json

if __package__:
    from .compare import changes
    from .compiler.procedure import execute
    from .compiler.reference import evaluate, conflicts
    from .compiler.semantic import compile_source
    from .egl_checks import LIMIT, assignments, conflict_keys, exclusive_pairs
    from .egl_eval import observations, truth
    from .egl_parser import parse_expr
    from .report import literal
    from .witness import explain
else:
    from compare import changes
    from compiler.procedure import execute
    from compiler.reference import evaluate, conflicts
    from compiler.semantic import compile_source
    from egl_checks import LIMIT, assignments, conflict_keys, exclusive_pairs
    from egl_eval import observations, truth
    from egl_parser import parse_expr
    from report import literal
    from witness import explain

VERSION = "P28"
BUDGET = 128


def folder(source, models, result, details):
    questions = {q["questionId"]: q for q in source["checks"]}
    findings = {wid: d for d in result["diagnostics"] for wid in d["evidenceIds"]}
    rows = []
    for w in result["witnesses"]:
        wid, label, first = w["witnessId"], w["description"], w["input"]
        q = questions[w["questionId"]]
        model = models[q["model"]]
        d = findings.get(wid)
        ids = d["ruleIds"] if d else w["active"]
        row = dict(witnessId=wid, questionId=w["questionId"], claim=label, original=first,
                   model=q["model"], constraints=model["constraints"], constraintUnits=q["constraintUnitIds"],
                   rules=[r for r in model["rules"] if r["id"] in ids],
                   unitIds=d["unitIds"] if d else q["unitIds"])
        rows.append(row)
        if len(model["facts"]) > LIMIT or (d and d["code"] == "TRN-006"):
            row.update(method="NOT_RUN", reason="사실 한도 초과 또는 지정 예상표 입력 고정")
            continue
        if q["compare"]:
            other = models[q["compare"][1]]
            comparison = details[q["questionId"]]
            bases = comparison["context"]["basis"]
            expected = comparison["firstWitness"][label]["delta"]
            row.update(delta=expected, afterModel=q["compare"][1],
                       afterRules=[r for r in other["rules"] if any(
                           r["id"] in group for group in w["after"].values())])

        def preserves(case):
            outputs = observations(model, case)
            if q["compare"]:
                diff = changes(outputs, observations(other, case), [bases["before"], bases["after"]])
                return diff.get(label) == expected
            if d["code"] == "LOG-001":
                active = {rid for group in outputs.values() for rid in group}
                return set(ids) <= active and label in conflict_keys(outputs, q["observe"], exclusive_pairs(q))
            required = parse_expr(q["requiredWhen"], model["facts"])
            return truth(required, case) and not any(
                label.split()[1] + "/" + mode in outputs for mode in q["allowedModes"])

        reduced = explain(first, ((case, preserves(case)) for case in assignments(model)))
        count = 0
        for case in assignments(model, reduced["input"]):
            if not preserves(case):
                raise ValueError(f"{wid} 보완 사건 재생 불일치")
            count += 1
        if not count or count != reduced["allowedCompletions"]:
            raise ValueError(f"{wid} 보완 사건 수 불일치")
        row.update(method="SUBSET_MINIMAL", reduced=reduced["input"], replayed=count,
                   removed=sorted(first.keys()-reduced["input"].keys()))
    return dict(rows=rows, unchecked=[r["questionId"] for r in result["run"]["checks"]
                                      if r["status"] != "ENUMERATED"],
                withoutWitness=[d["findingId"] for d in result["diagnostics"] if not d["evidenceIds"]])


def shrink(original, test, states=None):
    """Try closed walks, individual events and then facts. No optimality claim."""
    path = states is not None
    if not test(original):
        raise ValueError("원본 반례 재생 불일치")
    facts = dict(original["facts"] if path else original)
    events = list(original["events"]) if path else []

    def candidate():
        return dict(facts=facts.copy(), events=events.copy()) if path else facts.copy()

    attempts = 0
    # Try removing whole return paths before single events. Keep original
    # indices valid by scanning from the end, skipping overlapping ranges.
    previous = {}
    blocks = []
    for index, state in enumerate(states or []):
        if state in previous and index-previous[state] > 1:
            blocks.append((previous[state], index))
        previous[state] = index
    boundary = len(events)
    for left, right in reversed(blocks):
        if attempts == BUDGET:
            break
        if right > boundary:
            continue
        removed = events[left:right]
        del events[left:right]
        attempts += 1
        if test(candidate()):
            boundary = left
        else:
            events[left:left] = removed
    block_attempts = attempts
    keys = sorted(k for k in facts if facts[k] is not None)
    total = len(keys) + len(events) + block_attempts
    for i in reversed(range(len(events))):
        if attempts == BUDGET:
            break
        event = events.pop(i)
        attempts += 1
        if not test(candidate()):
            events.insert(i, event)
    for key in keys:
        if attempts == BUDGET:
            break
        old, facts[key] = facts[key], None
        attempts += 1
        if not test(candidate()):
            facts[key] = old
    reduced = candidate()
    if not test(reduced):
        raise ValueError("축소 반례 재생 불일치")
    return dict(original=original, reduced=reduced, removed=[k for k in keys if facts[k] is None],
                method="REDUCED" if original != reduced else "UNCHANGED", attempts=attempts,
                untried=total-attempts, blockAttempts=block_attempts, replayed=1)


def temporal(ir, finding, witness):
    kind, key = finding["kind"], finding["key"]
    check = finding.get("check", {})
    edges = {e["id"]: e for e in ir["procedure"]["transitions"]}
    original = witness["input"]
    last = witness["steps"][-1]["transition"] if witness["steps"] else None

    def same(trace):
        run = execute(ir, trace)
        events = trace["events"]
        if "guards" not in run or run["consumed"] != len(events):
            return False
        if kind == "DEADLOCK":
            return run["current"] == key and run["status"] == "BLOCKED"
        if not events or run["steps"][-1]["transition"] != last:
            return False
        if kind == "CYCLE":
            return run["current"] == key and any(s["start"] == key for s in run["steps"])
        if events[-1] != check["event"]:
            return False
        if kind == "MISSING_PREDECESSOR":
            return check["before"] not in events[:-1]
        actual = trace["facts"].get(check["dateFact"])
        due = run["ruleResult"]["deadlines"][check["deadline"]].get("due")
        return (kind == "LATE" and actual is not None and actual == original["facts"][check["dateFact"]]
                and due == finding["due"] and finding["actual"] > due)

    row = shrink(original, same, witness["states"])
    after = execute(ir, row["reduced"])
    row.update(claim=kind+" "+key, beforePath=witness["states"],
               afterPath=[after["initial"]]+[s["end"] for s in after["steps"]],
               rules=[edges[s["transition"]] for s in after["steps"]], check=check)
    if kind == "LATE":
        row["deadline"] = next(d for d in ir["deadlines"] if d["id"] == check["deadline"])
    return row


def conflict(ir, finding, witness):
    label = finding["claim"]
    ids = {r["id"] for r in finding["rules"]}

    def same(case):
        state = evaluate(ir, case)
        if state["status"] != "COMPATIBLE" or not all(v is True for v in state["constraints"]):
            return False
        if label not in conflicts(ir, state):
            return False
        if label.startswith("DERIVATION "):
            clauses = state["derived"][label.split()[1]]["clauses"]
            return ids <= {r["id"] for r in clauses if r["active"]}
        return all(state["activation"][k] is True for k in ids)

    row = dict(claim=label, rules=finding["rules"], original=witness["input"])
    if finding["state"] == "UNKNOWN" or not same(witness["input"]):
        row.update(method="NOT_RUN", reason="미확정 판정 또는 미확정 배경 제약")
    else:
        row.update(shrink(witness["input"], same))
    return row


def trace_sources(ir, row, lines, owners):
    """Follow conditions and connected exception rules, retaining source positions."""
    relevant = {r["id"] for r in row["rules"]}
    pending, seen, refs = list(ir["constraints"]), set(), {}

    def cite(item, role):
        line = item["at"]["line"]
        refs[line] = dict(line=line, role=role, section=owners.get(line), text=lines[line-1].strip())
        for key in ("when", "unless"):
            if item.get(key) is not None:
                pending.append(item[key])

    if "procedure" in ir:
        for edge in row["rules"]:
            cite(edge, "전이")
        if "deadline" in row:
            cite(row["deadline"], "기한")
            cite(ir["facts"][row["deadline"]["start"]], "기산일")
            cite(next(f for f in ir["facts"] if f["name"] == row["check"]["dateFact"]), "사건일")
        if row["claim"].startswith("DEADLOCK "):
            for edge in ir["procedure"]["transitions"]:
                if edge["start"] == row["afterPath"][-1]:
                    cite(edge, "출구 조건")
    else:
        linked = set(relevant)
        while True:
            size = len(linked)
            for link in ir.get("exceptions", []):
                if link["rule"] in linked or link["target"] in linked:
                    cite(link, "예외 관계")
                    linked.update([link["rule"], link["target"]])
            if len(linked) == size:
                break
        for rule in ir["rules"]:
            if rule["id"] in linked:
                cite(rule, "충돌 규칙" if rule["id"] in relevant else "관련 규칙")
        for node in ir["nodes"]:
            for clause in node.get("clauses", []):
                if clause["id"] in relevant:
                    cite(clause, "도출")
    for index, text in enumerate(lines, 1):
        if text.split()[:1] == ["제약"]:
            cite({"at": {"line": index}}, "배경 제약")
    while pending:
        i = pending.pop()
        if i in seen:
            continue
        seen.add(i)
        node = ir["nodes"][i]
        pending.extend(node.get("args", []))
        if "fact" in node:
            cite(ir["facts"][node["fact"]], "입력 정의")
        for clause in node.get("clauses", []):
            cite(clause, "도출 조건")
    return [refs[i] for i in sorted(refs)]


def single(data):
    text = data["model.egl"].decode("utf-8-sig")
    ir = compile_source(text)
    lines = text.splitlines()
    owners, section = {}, None
    for index, line in enumerate(lines, 1):
        words = line.split()
        if len(words) == 3 and words[:2] == ["#", "구간"]:
            section = words[2]
        owners[index] = section
    run = json.loads(data["run.json"])
    temporal_run = "prefixes" in run
    findings = json.loads(data["diagnostics.json"])
    witnesses = [json.loads(line) for line in data["witnesses.jsonl"].splitlines()]
    rows = []
    if witnesses and len(findings) != len(witnesses):
        raise ValueError("반례 수 불일치")
    for finding, witness in zip(findings, witnesses):
        if witness["witnessId"] != finding["witnessId"]:
            raise ValueError("반례 연결 불일치")
        row = (temporal if temporal_run else conflict)(ir, finding, witness)
        row.update(witnessId=witness["witnessId"],
                   constraints=[dict(node=i, at=ir["nodes"][i]["at"]) for i in ir["constraints"]])
        row["sources"] = trace_sources(ir, row, lines, owners)
        rows.append(row)
    unchecked = list(run.get("reasons", [])) + list(run.get("unexercised", []))
    if run.get("reason"):
        unchecked.append(run["reason"])
    if ir["irVersion"] == "2.7" and not temporal_run:
        unchecked.append("지정 경로는 자동 탐색 반례가 없어 축소 제외")
    return dict(rows=rows, unchecked=unchecked)


def attach(data, evidence):
    evidence["version"] = VERSION
    lines = ["", "## 반례 축소 및 원인 추적", "",
             "원본 반례는 witnesses.jsonl에 보존한다. 축소 전후는 evidence.json에서 같은 W번호로 대조한다.",
             "미검사·탐색 제한 " + literal(evidence["unchecked"]),
             "반례 없는 진단 " + literal(evidence.get("withoutWitness", []))]
    for row in evidence["rows"]:
        lines += ["", f"### {row['witnessId']} · {literal(row['claim'])}", "",
                  "원본 " + literal(row["original"]), "제약 " + literal(row["constraints"])]
        if row["method"] == "NOT_RUN":
            lines.append("축소 미실시 · " + row["reason"])
            continue
        if row["method"] == "SUBSET_MINIMAL":
            lines.append(f"허용 보완 {row['replayed']}건 전부 재생 · 포함관계상 최소 · 최소 개수 미증명")
        else:
            label = "축소" if row["method"] == "REDUCED" else "원본 유지"
            lines.append(f"{label} · 삭제 시험 {row['attempts']}회 · 단일 삭제 미시도 {row['untried']}개 · 최소성 미증명")
        lines += ["재생 입력 " + literal(row["reduced"]), "제거한 사실 " + literal(row["removed"])]
        if "beforePath" in row:
            lines += ["원본 경로 " + literal(row["beforePath"]), "축소 경로 " + literal(row["afterPath"])]
        if "sources" in row:
            for ref in row["sources"]:
                section = literal(ref["section"]) + " · " if ref["section"] else ""
                lines.append(f"- {section}{ref['role']} · model.egl {ref['line']}행 · " + literal(ref["text"]))
        else:
            for field, model in (("rules", "model"), ("afterRules", "afterModel")):
                for rule in row.get(field, []):
                    lines.append(f"- {literal(row[model])} {rule['line']}행 · {rule['id']} · "
                                 + literal(rule["mode"]+" "+rule["action"])+" · "+literal(rule["source"]))
        for key, title in (("constraintUnits", "제약 근거"), ("unitIds", "원문"), ("check", "검사 질문")):
            if row.get(key):
                lines.append(f"- {title} " + literal(row[key]))
    data["evidence.json"] = (json.dumps(evidence, ensure_ascii=False, indent=2)+"\n").encode()
    data["report.md"] += ("\n".join(lines)+"\n").encode()
