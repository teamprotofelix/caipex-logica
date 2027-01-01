"""Versioned, reproducible single-model EGL 0.2 analyses. Never execute supplied IR."""
import stat

if __package__:
    from . import evidence
    from .compiler.migration import canonical, compile_source, digest, locations
    from .compiler.temporal import search
    from .compiler.procedure import execute as trace_run
    from .compiler.reference import check_typed, evaluate, conflicts
    from .report import literal
    from .validate_bundle import decode, encode, hashes, require
else:
    import evidence
    from compiler.migration import canonical, compile_source, digest, locations
    from compiler.temporal import search
    from compiler.procedure import execute as trace_run
    from compiler.reference import check_typed, evaluate, conflicts
    from report import literal
    from validate_bundle import decode, encode, hashes, require


FILES = {"model.egl", "ir.json", "run.json", "diagnostics.json", "witnesses.jsonl",
         "manifest.json", "report.md"}


def regular(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"일반 파일 필요 {path}")
    return path.read_bytes()


def execute(ir, case):
    result = evaluate(ir, case)
    if ir["irVersion"] == "2":
        result["conflicts"] = conflicts(ir, result)
    return result


def temporal_bundle(ir, data, source, request, *, include_terminal=False):
    run = search(ir, request, include_terminal=include_terminal)
    run["locations"] = locations(ir, source)
    witnesses = run.pop("witnesses")
    findings = run.pop("findings")
    data["run.json"] = encode(run)
    data["diagnostics.json"] = encode(findings)
    data["witnesses.jsonl"] = encode(witnesses, True)
    titles = {"LATE": "기한 초과", "MISSING_PREDECESSOR": "필수 선행 사건 누락",
              "DEADLOCK": "진행 불가", "CYCLE": "반복 가능 경로"}
    limits = request["temporal"]
    lines = ["# 절차 경로 탐색", "", f"판본 {literal(ir['edition'])} · {run['status']}",
             f"도달 상태 {run['stateCount']}개 · 검사한 경로 {run['prefixes']}/{limits['maxPrefixes']}개 · "
             f"최대 깊이 {run['depthReached']}/{limits['maxDepth']} · 종결 경로 {run['terminalPaths']}개",
             "고정 사실 " + literal(request["facts"]),
             "고정 입력의 경로 탐색 완료 " + literal(run["complete"]),
             "탐색 제한 및 보류 " + literal(run["reasons"]),
             "검사 대상 사건 미도달 " + literal(run.get("unexercised", [])),
             "가상 경로에서 찾은 후보이며 전체 사건의 안전이나 실제 위법을 판정하지 않는다."]
    edges = {t["id"]: t for t in ir["procedure"]["transitions"]}
    for item, witness in zip(findings, witnesses):
        lines.extend(["", f"## {item['witnessId']} · {titles[item['kind']]} · {item['key']}", ""])
        if "check" in item:
            lines.append("검사 근거 " + literal(item["check"]))
        if "due" in item:
            lines.append(f"가정일 {item['actual']} · 기한 {item['due']}")
        if "loopStart" in item:
            lines.append(f"경로의 {item['loopStart']}단계 상태로 복귀한다. 초기 상태는 0단계다.")
        lines.append("상태 경로 " + literal(witness["states"]))
        for step in witness["steps"]:
            edge = edges[step["transition"]]
            lines.append(f"- {edge['id']} · {edge['start']} → {edge['event']} → {edge['end']} · "
                         + f"{edge['at']['line']}행 · " + " ".join(edge["unitIds"]))
    data["report.md"] = ("\n".join(lines)+"\n").encode()
    return finish(data, ir, run["complete"] and not run.get("unexercised"), "LOGICA P27")


def procedure_bundle(ir, data, source, case_bytes, *, include_terminal=False):
    require(case_bytes is not None, "절차 실행에는 --case 파일 필요")
    data["case.json"] = case_bytes
    trace = decode(data, "case.json")
    if isinstance(trace, dict) and "temporal" in trace:
        return temporal_bundle(ir, data, source, trace, include_terminal=include_terminal)
    run = trace_run(ir, trace)
    run["locations"] = locations(ir, source)
    data["run.json"] = encode(run)
    status = run["status"]
    rules = run["ruleResult"]
    uncertain = (None in rules["activation"].values() or rules.get("modalStatus") == "UNKNOWN"
                 or any(d["status"] != "CALCULATED" for d in rules.get("deadlines", {}).values()))
    complete = status == "COMPLETED" and not uncertain
    findings = [] if status == "COMPLETED" else [
        dict(state=status, current=run["current"], consumed=run["consumed"])]
    if uncertain:
        findings.append(dict(state="UNKNOWN", scope="rules"))
    findings.extend(dict(state="CASE", claim=k) for k in rules["conflicts"])
    for key in ("structurallyUnreachable", "caseUnreachable", "blockedStates"):
        if run.get(key):
            findings.append(dict(state=key, states=run[key]))
    data["diagnostics.json"] = encode(findings)
    data["witnesses.jsonl"] = encode([], True)
    lines = ["# EGL 절차 실행", "", f"판본 {literal(ir['edition'])} · IR 2.7",
             f"실행 결과 {status} · 현재 상태 {run['current']} · 처리 사건 {run['consumed']}건",
             "기록된 사건만 전이시킨다. 의무 발동은 이행의 증거가 아니다.", "",
             "## 사건 기록", ""]
    for step in run["steps"]:
        lines.append(f"- {step['index']}. {step['start']} → {step['event']} · {step['status']} "
                     + step.get("end", ""))
        if "available" in step:
            lines.append("  - 가능한 다음 사건 " + literal(step["available"]))
        for c in step["candidates"]:
            lines.append(f"  - {c['id']} · 조건 {literal(c['guard'])} · {c['at']['line']}행 · "
                         + " ".join(c["unitIds"]))
    for key, title in (("structurallyUnreachable", "구조상 도달 불가"), ("caseUnreachable", "입력상 도달 불가"),
                       ("blockedStates", "진행 불가"), ("reason", "사유")):
        if key in run:
            lines.append(f"\n{title} " + literal(run[key]))
    lines += ["", "## 별도 규칙 판정", "", "효과 " + literal(run["ruleResult"]["outputs"]),
              "충돌 후보 " + literal(run["ruleResult"]["conflicts"])]
    if uncertain:
        lines.append("규칙 판정 또는 기한 계산에 미확정 항목이 있다.")
    for key in ("pendingConflicts", "deadlines"):
        if rules.get(key):
            lines.append(key + " " + literal(rules[key]))
    data["report.md"] = ("\n".join(lines)+"\n").encode()
    return finish(data, ir, complete, "LOGICA P26")


def generate(source, case_bytes=None, with_evidence=False, *, include_terminal=False):
    manifest, data = base_bundle(source, case_bytes, include_terminal=include_terminal)
    if with_evidence:
        evidence.attach(data, evidence.single(data))
        manifest.update(evidenceVersion=evidence.VERSION, files=hashes(data))
        manifest["runId"] = digest(canonical(manifest["files"]))
        data["manifest.json"] = encode(manifest)
    return manifest, data


def base_bundle(source, case_bytes=None, *, include_terminal=False):
    ir = compile_source(source.decode("utf-8-sig"))
    require(ir["languageVersion"] == "0.2", "단일 모델은 EGL 0.2 필요. migrate로 먼저 변환하세요")
    data = {"model.egl": source, "ir.json": canonical(ir)}
    if ir["irVersion"] == "2.7":
        return procedure_bundle(ir, data, source, case_bytes, include_terminal=include_terminal)
    run = check_typed(ir)
    witnesses, findings = [], []
    index = locations(ir, source)
    rules = {r["id"]: r for r in ir["rules"]}

    def record(label, case, state, result):
        wid = f"W{len(witnesses)+1}"
        witnesses.append(dict(witnessId=wid, input=case, result=result))
        if label.startswith("DERIVATION "):
            name = label.split()[1]
            relevant = [c for c in result["derived"][name]["clauses"] if c["active"]]
        elif ir["irVersion"] == "2.6":
            relevant = [rules[k] for k in label.split()[-1].split("/")]
        else:
            target = label.split()[1]
            relevant = [r for r in rules.values() if result["activation"].get(r["id"])
                        and "/".join(r[k] for k in ("scope", "actor", "action")) == target
                        and r["mode"] in ("의무", "허용", "금지", "재량")]
        findings.append(dict(findingId=f"D{len(findings)+1}", claim=label, state=state,
                             witnessId=wid, irSha256=index["irSha256"],
                             rules=[{k: r[k] for k in ("id", "at", "sourceAt", "unitIds")} for r in relevant]))

    for bucket in ("firstWitness", "unresolvedWitness"):
        for label, case in sorted(run.get(bucket, {}).items()):
            result = execute(ir, case)
            require(label in result.get("conflicts", []) + result.get("pendingConflicts", []),
                    f"반례 재생 불일치 {label}")
            record(label, case, "CANDIDATE" if bucket == "firstWitness" else "UNKNOWN", result)
    if case_bytes is not None:
        data["case.json"] = case_bytes
        case = decode(data, "case.json")
        result = execute(ir, case)
        run["caseResult"] = result
        if result["status"] != "OUTSIDE":
            for label in result["conflicts"] + result.get("pendingConflicts", []):
                pending = result["status"] == "UNKNOWN" or label in result.get("pendingConflicts", [])
                record(label, case, "UNKNOWN" if pending else "CASE", result)

    complete = run["status"] == "ENUMERATED"
    if case_bytes is not None:
        complete &= (result["status"] == "COMPATIBLE" and result.get("modalStatus") != "UNKNOWN"
                     and None not in result["activation"].values()
                     and all(d["status"] == "CALCULATED" for d in result.get("deadlines", {}).values()))
    run["locations"] = index
    data["run.json"] = encode(run)
    data["diagnostics.json"] = encode(findings)
    data["witnesses.jsonl"] = encode(witnesses, True)
    lines = ["# EGL 0.2 모델 진단", "", f"판본 {literal(ir['edition'])} · IR {ir['irVersion']}",
             f"전체 검사 {run['status']} · 입력 조합 {run.get('classes', '미산출')} · 진단 기록 {len(findings)}건",
             "모델의 충돌 후보와 미확정 결과를 표시한다. PDF 대조와 법적 판단은 별도다.",
             f"IR SHA-256 {index['irSha256']}", ""]
    if "reason" in run:
        lines.append(literal(run["reason"]))
    if run.get("unreachable"):
        lines.append("발동 불가 규칙 " + literal(run["unreachable"]))
    for finding, witness in zip(findings, witnesses):
        lines.extend(["", f"## {finding['findingId']} · {finding['state']} · {literal(finding['claim'])}",
                      f"{witness['witnessId']} 입력 {literal(witness['input'])}"])
        for rule in finding["rules"]:
            at = rule["at"]
            item = rules.get(rule["id"])
            effect = (" ".join(item[k] for k in ("actor", "mode", "direction", "action", "target", "time")
                               if k in item) if item else "도출 근거")
            lines.append(f"- {rule['id']} · {literal(effect)} · model.egl {at['line']}행 {at['column']}열 · "
                         + " ".join(rule["unitIds"]))
        lines.append("각 근거와 적용 범위, 예외 우선관계를 대조한다.")
    if case_bytes is not None:
        lines.extend(["", "## 지정 사건", "", "입력 " + literal(case), "",
                      f"제약 적합성 {result['status']}", ""])
        for rid, value in result["activation"].items():
            label = {True: "발동", False: "미발동", None: "미상"}[value]
            lines.append(f"- {rid} · {label}")
        for key, label in (("outputs", "효과"), ("suppressed", "억제"), ("conflicts", "충돌 후보"),
                           ("pendingConflicts", "보류"), ("uncheckedModes", "양태 검사 제외"),
                           ("deadlines", "기한"), ("reason", "사유")):
            if result.get(key):
                lines.append(f"- {label} " + literal(result[key]))
        lines.extend(["", "전체 입력별 근거와 추론 경로는 run.json의 caseResult에서 확인한다."])
    data["report.md"] = ("\n".join(lines)+"\n").encode()
    return finish(data, ir, complete, "LOGICA P23")


def finish(data, ir, complete, version):
    files = hashes(data)
    manifest = dict(formatVersion="egl-analysis-1", toolVersion=version,
                    runId=digest(canonical(files)), status="complete" if complete else "partial",
                    languageVersion="0.2", irVersion=ir["irVersion"], files=files)
    data["manifest.json"] = encode(manifest)
    return manifest, data


def verify(root):
    names = {p.name for p in root.iterdir()}
    require(FILES <= names <= FILES | {"case.json", "evidence.json"}, "단일 모델 묶음 파일 목록 오류")
    data = {name: regular(root/name) for name in sorted(names)}
    saved = decode(data, "manifest.json")
    require(isinstance(saved, dict) and saved.get("files") == hashes(data), "단일 모델 해시 불일치")
    require(("evidence.json" in data) == ("evidenceVersion" in saved), "반례 근거 파일 불일치")
    manifest, expected = generate(data["model.egl"], data.get("case.json"), "evidence.json" in data)
    for key in expected:
        require(expected[key] == data[key], f"모델 재생 불일치 {key}")
    return manifest, data
