"""Compile validated questions into reproducible observations and model findings."""
import hashlib
import json

if __package__:
    from .compare import compare
    from .egl import check, observations, truth, MODES
    from .egl_checks import target_key, parse_target, LIMIT, assignments
    from .source_map import require
    from .source_audit import audit
    from .translation_audit import inspect_translation
else:
    from compare import compare
    from egl import check, observations, truth, MODES
    from egl_checks import target_key, parse_target, LIMIT, assignments
    from source_map import require
    from source_audit import audit
    from translation_audit import inspect_translation

VERSION = "LOGICA 0.2 P13"
MODERN = "LOGICA 0.2 P23"
ADVICE = {
    "LOG-001": ("상반된 조치가 동시에 발동할 수 있음", "같은 주체·시점인지 확인하고 단서의 적용 대상을 명시한다."),
    "LOG-002": ("배경 제약에서 원조건을 만족할 수 없음", "제약의 독립 근거와 조건의 부정 범위를 확인한다."),
    "LOG-003": ("원조건을 만족해도 예외가 항상 발동을 차단함", "예외와 재예외의 귀속을 확인한다."),
    "COM-001": ("필수 판단 사건에 지정한 출력이 없음", "판단 의무의 근거와 누락된 행을 확인한다."),
    "TRN-006": ("원문 예상표와 모델 출력이 다름", "예상표와 원문의 요건을 다시 대조한 후 번역을 재검사한다."),
}


def evidence(q, model, hit, label, number):
    case = hit["input"]
    before = observations(model, case)
    active = sorted({rid for group in before.values() for rid in group})
    excluded = [r["id"] for r in model["rules"] if r["id"] not in active]
    return dict(witnessId=f"W{number}", questionId=q["questionId"], input=case,
                constraints=[json.dumps(c, ensure_ascii=False) for c in model["constraints"]],
                active=active, excluded=excluded, before=before, after=hit.get("after"),
                description=label, command="python3 tools/logica.py replay --bundle <bundle>",
                minimized=False)


def issues(q, model, result):
    """One first counterexample per output type, plus per-rule reachability."""
    for label, hit in result["firstWitness"].items():
        code = label.split()[0]
        targets = label.split()[1::2]
        if code == "LOG-001":
            keys = hit["outputs"]
            if len(targets) == 1:
                targets = [k for k in keys if k.rsplit("/", 1)[0] == targets[0]
                           and k.rsplit("/", 1)[1] in ("금지", "의무", "허용", "재량")]
            rules = [rid for key in targets for rid in keys[key]]
        else:
            rules = [r["id"] for r in model["rules"] if target_key(r) == targets[0]]
        yield code, label, rules, hit
    for rid, code in result.get("unreachableReasons", {}).items():
        yield code, f"{rid} 도달 불가", [rid], None
    for expected in q.get("expectedCases", []):
        case = expected["input"]
        require(case.keys() == model["facts"].keys() and all(truth(c, case) for c in model["constraints"]),
                "예상표에는 허용된 완전 입력 필요")
        for key in expected["outputs"]:
            target, _, mode = key.rpartition("/")
            require(target in q["observe"] and mode in MODES, "예상표 출력 오류")
        actual = {k for k in observations(model, case) if k.rsplit("/", 1)[0] in q["observe"]}
        if actual != set(expected["outputs"]):
            rules = [r["id"] for r in model["rules"] if target_key(r) in q["observe"]]
            yield "TRN-006", f"예상 {expected['outputs']} / 관측 {sorted(actual)}", rules, {"input": case}


def activation_digest(model, other):
    """Commit to every allowed input and output, including those with no finding."""
    digest = hashlib.sha256()
    for case in assignments(model):
        row = [case, observations(model, case)]
        if other is not None:
            row.append(observations(other, case))
        digest.update(json.dumps(row, sort_keys=True).encode() + b"\n")
    return digest.hexdigest()


def legacy_version(source):
    if any(q.get("strategy") == "independent" for q in source["checks"]):
        return "LOGICA 0.2 P11"
    if "translationChecks" in source["progress"]:
        return "LOGICA 0.2 P10"
    return "LOGICA 0.2 P09" if "inventory" in source["progress"] else "LOGICA 0.2 P05"


def completion(source, models, runs, translation=None):
    if translation and translation["status"] != "complete":
        return "partial"
    progress = source["progress"]
    if audit(source["sourceMap"], progress, models)["status"] == "partial":
        return "partial"
    done = {row["questionId"] for row in runs if row["status"] == "ENUMERATED"}
    reviewed = {q["model"] for q in source["checks"] if not q["compare"] and q["questionId"] in done}
    if (len(done) != len(runs) or reviewed != models.keys()
            or any(progress[k] for k in ("pending", "partial", "blocked", "unresolved", "next"))
            or any(v != "done" for v in progress["units"].values())):
        return "partial"
    return "complete"


def analyze(source, models, run_id, tool_version=VERSION):
    runs, diagnostics, witnesses, details = [], [], [], {}
    for q in source["checks"]:
        qid = q["questionId"]
        key = q["model"]
        model = models[key]
        pair = q["compare"]
        for target in q["observe"]:
            parse_target(target)
        if pair:
            result = compare(model, models[pair[1]], at=q["rationale"])
        else:
            result = check(model, question=q)
        details[qid] = result
        ok = result["status"] == "ENUMERATED"
        start = len(diagnostics)
        if ok and pair:
            for kind in ("effect", "basisOnly"):
                hit = result["firstWitness"].get(kind)
                if hit:
                    witnesses.append(evidence(q, model, hit, kind, len(witnesses) + 1))
        elif ok:
            for code, label, rules, hit in issues(q, model, result):
                ids = []
                if hit is not None:
                    witness = evidence(q, model, hit, label, len(witnesses) + 1)
                    ids.append(witness["witnessId"])
                    witnesses.append(witness)
                units = {u["unitId"] for u in source["sourceMap"] if set(rules) & set(u["ruleIds"])}
                units.update(q["unitIds"] + q["constraintUnitIds"])
                impact, advice = ADVICE[code]
                diagnostics.append(dict(
                    findingId=f"D{len(diagnostics)+1}", code=code, layer="translation" if code == "TRN-006" else "model",
                    severity="high" if code == "LOG-001" else "medium", questionId=qid,
                    unitIds=sorted(units), ruleIds=sorted(set(rules)), interpretationId=q["interpretationId"],
                    claim=label, evidenceIds=ids, verification="COUNTEREXAMPLE" if ids else "PROVEN",
                    interpretationStatus="SUSPECTED", expertStatus="UNCONFIRMED",
                    improvement=advice, impact=impact))
        allowed = result.get("cases", 0)
        attempted = 2 ** len(model["facts"]) if "cases" in result or result.get("reason") == "배경 제약 모순" else 0
        runs.append(dict(questionId=qid, status=result["status"],
                         command="tools.compare.compare" if pair else "tools.egl.check",
                         exitCode=0 if ok else 3, attempted=attempted, allowed=allowed,
                         excluded=attempted-allowed, limits=[f"이진 사실 {LIMIT}개 한도"],
                         stopReason=result.get("reason"), manual=False,
                         findingCount=len(diagnostics)-start if ok else None))
        if q.get("strategy") == "independent":
            runs[-1]["limits"] = [f"독립 탐색 단위당 이진 사실 {LIMIT}개 한도"]
            if "domain" in result:
                runs[-1]["domain"] = result["domain"]
        elif ok:
            runs[-1]["activationSha256"] = activation_digest(model, models[pair[1]] if pair else None)
    run = dict(runId=run_id, toolVersion=tool_version, checks=runs)
    data = dict(run=run, diagnostics=diagnostics, witnesses=witnesses)
    translation = None
    if "translationChecks" in source["progress"]:
        translation = inspect_translation(source["sourceMap"], source["progress"], models)
        data["translation-audit"] = translation
    return data, details, completion(source, models, runs, translation)
