"""Three-valued evaluation of freshly compiled IR, independent of legacy tree walkers."""
from itertools import product
import operator
from .modalities import assess, CONTEXT
from .deadlines import calculate, civil

COMPARE = {"=": operator.eq, "<": operator.lt, ">": operator.gt,
           "<=": operator.le, ">=": operator.ge}

if __package__ == "compiler":
    from egl_checks import LIMIT, conflict_keys
else:
    from ..egl_checks import LIMIT, conflict_keys


def count_test(op, n, low, high):
    """An open list has no finite upper bound. A straddled threshold stays unknown."""
    if op == "=":
        if low > n or (high is not None and high < n):
            return False
        return True if low == high == n else None
    if op in ("<", "<="):
        opposite = count_test(">=" if op == "<" else ">", n, low, high)
        return None if opposite is None else not opposite
    minimum = n + (op == ">")
    if low >= minimum:
        return True
    return False if high is not None and high < minimum else None


def conclusion(clauses, table):
    """Only an activated clause supports its sign. Preserve possible opposition."""
    supported = {c["conclusion"] for c in clauses if table[c["when"]] is True}
    possible = {c["conclusion"] for c in clauses if table[c["when"]] is None}
    if len(supported) == 1 and possible <= supported:
        return next(iter(supported))
    return None


def inference_trace(ir, table, case):
    steps, conflicts = {}, []
    for index, node in enumerate(ir["nodes"]):
        if node["op"] != "DERIVE":
            continue
        clauses = [dict(c, active=table[c["when"]]) for c in node["clauses"]]
        signs = {c["conclusion"] for c in clauses if c["active"] is True}
        conflict = len(signs) == 2
        if conflict:
            conflicts.append("DERIVATION " + node["name"])
        steps[node["name"]] = dict(node=index, scope=node["scope"], value=table[index],
                                   conflict=conflict, clauses=clauses)
    acts = {a["name"]: dict(a, value=case.get(a["name"])) for a in ir["acts"]}
    return dict(derived=steps, actualActs=acts, derivationConflicts=conflicts)


def values(ir, case, trace=None):
    result = []
    dates = calculate(ir, case) if ir.get("deadlines") else {}
    groups = {g["id"]: g for g in ir.get("sets", [])}
    for index, node in enumerate(ir["nodes"]):
        op = node["op"]
        if "group" in node:
            group = groups[node["group"]]
            members = {m: result[i] for m, i in zip(group["members"], node["args"])}
            low = sum(v is True for v in members.values())
            high = low + list(members.values()).count(None) if group["complete"] else None
            if op == "COUNT":
                v = count_test(node["comparator"], node["threshold"], low, high)
            elif op == "EXISTS":
                v = count_test(">=", 1, low, high)
            else:
                v = False if False in members.values() else True if low == high else None
            if trace is not None:
                trace.append(dict(node=index, group=group["id"], op=op, at=node["at"],
                                  members=members, lower=low, upper=high, value=v))
        elif op == "DERIVE":
            v = conclusion(node["clauses"], result)
        elif op in ("CMP", "DUE"):
            left = case.get(ir["facts"][node["fact"]]["name"])
            right = node["value"] if op == "CMP" else dates[node["deadline"]].get("due")
            v = None if left is None or right is None else COMPARE[node["comparator"]](left, right)
        elif op == "EQ":
            raw = case.get(ir["facts"][node["fact"]]["name"])
            v = None if raw is None else raw == node["value"]
        elif op == "FACT":
            v = case.get(ir["facts"][node["fact"]]["name"])
        else:
            args = [result[i] for i in node["args"]]
            if op == "NOT":
                v = None if args[0] is None else not args[0]
            elif op == "ALL":
                v = False if False in args else None if None in args else True
            else:
                v = True if True in args else None if None in args else False
        result.append(v)
    return result


def conflicts(ir, result):
    keys = (result.get("modalCandidates", []) if ir["irVersion"] == "2.6"
            else conflict_keys(result["outputs"], None, []))
    return keys + result.get("derivationConflicts", [])


def evaluate(ir, case):
    if ir["irVersion"] == "2.7":
        raise ValueError("절차 모델은 --trace로 실행하세요")
    if ir["irVersion"] != "2":
        clean, evidence = validate_case(ir, case)
        trace = []
        result = run(ir, clean, trace)
        if ir.get("deadlines"):
            result["deadlines"] = calculate(ir, clean)
        if ir.get("sets") or ir["irVersion"] in ("2.2", "2.3"):
            result["quantifiers"] = trace
        result["expertEvidence"] = evidence
        result["conflicts"] = conflicts(ir, result)
        return result
    names = [f["name"] for f in ir["facts"]]
    if not isinstance(case, dict) or case.keys()-set(names) or any(
            v is not None and type(v) is not bool for v in case.values()):
        raise ValueError("선언한 사실명과 true, false, null만 허용")
    return run(ir, case)


def apply_exceptions(links, result):
    """Intersect ancestor guards first. Only grounded replacements suppress a target."""
    active = result["activation"]
    eligible = active.copy()
    suppressed, pending, unranked = {}, {}, []
    blocked = set()
    for link in links:
        child, target = link["rule"], link["target"]
        pair = (eligible[target], eligible[child])
        eligible[child] = False if False in pair else None if None in pair else True
        if eligible[child] is False:
            continue
        # Even if the parent is unknown, a definite local override
        # prevents it from winning in every completion.
        if link["unitIds"] and active[child] is True:
            blocked.add(target)
        if not link["unitIds"]:
            unranked.append(link)
        elif eligible[child] is True:
            suppressed.setdefault(target, []).append(link)
        else:
            pending.setdefault(target, []).append(link)

    # A re-exception replaces the exception's effect, without re-emitting
    # the original rule. Its own explicitly stated effect is the result.
    for rid, value in eligible.items():
        active[rid] = False if rid in blocked else None if rid in pending else value
    result.update(eligible=eligible, suppressed=suppressed, pendingPriority=pending,
                  unranked=unranked)


def local_activation(rule, table):
    guard = table[rule["when"]]
    exc = False if rule["unless"] is None else table[rule["unless"]]
    return False if guard is False or exc is True else None if None in (guard, exc) else True


def run(ir, case, trace=None):
    table = values(ir, case, trace)
    constraints = [table[i] for i in ir["constraints"]]
    result = dict(status="COMPATIBLE", constraints=constraints, activation={}, outputs={}, evidence={})
    if "acts" in ir:
        result.update(inference_trace(ir, table, case))
    if False in constraints:
        return dict(result, status="OUTSIDE")
    if None in constraints:
        free = [f["name"] for f in ir["facts"] if case.get(f["name"]) is None]
        if ir["irVersion"] == "2" and len(ir["facts"]) > LIMIT:
            return dict(result, status="UNKNOWN", reason=f"{LIMIT}개 사실 한도")
        domains = classes(ir, case)
        if domains is None:
            return dict(result, status="UNKNOWN", reason="입력 조합 한도 초과")
        uncertain = False
        for bits in product(*domains):
            full = values(ir, case | dict(zip(free, bits)))
            checks = [full[i] for i in ir["constraints"]]
            if all(checks):
                break
            if False not in checks:
                uncertain = True
        else:
            if uncertain:
                return dict(result, status="UNKNOWN", reason="목록·날짜 또는 도출 사실로 제약 미확정")
            return dict(result, status="OUTSIDE")
    for r in ir["rules"]:
        result["activation"][r["id"]] = local_activation(r, table)
    if "exceptions" in ir:
        apply_exceptions(ir["exceptions"], result)
    modal = ir["irVersion"] == "2.6"
    if modal:
        result.update(assess(ir, result))
    parts = CONTEXT + ("direction", "mode") if modal else ("scope", "actor", "action", "mode")
    for r in ir["rules"]:
        if result["activation"][r["id"]]:
            key = "/".join(r[k] for k in parts)
            result["outputs"].setdefault(key, []).append(r["id"])
            result["evidence"][r["id"]] = {k: r[k] for k in ("source", "sourceAt", "unitIds", "at")}
    for ids in result["outputs"].values():
        ids.sort()
    return result


def validate_case(ir, case):
    if not isinstance(case, dict) or case.keys() - {f["name"] for f in ir["facts"]}:
        raise ValueError("선언된 사실과 필드 경로만 허용")
    clean, evidence = {}, {}
    for f in ir["facts"]:
        key = f["name"]
        if "objectId" in f and key not in case:
            raise ValueError(f"{key} 필수 필드 누락")
        value = case.get(key)
        if value is None:
            continue
        if f.get("expert"):
            if (not isinstance(value, dict) or set(value) != {"value", "evidence"}
                    or not isinstance(value["evidence"], str) or not value["evidence"].strip()):
                raise ValueError(f"{key} 전문가 판단과 근거 필요")
            evidence[key] = value["evidence"]
            value = value["value"]
        expected = {"boolean": bool, "integer": int, "enum": str, "date": str}[f["type"]]
        if type(value) is not expected:
            raise ValueError(f"{key} 타입 불일치 ({f['type']})")
        if f["type"] == "date":
            try:
                civil(value)
            except ValueError:
                raise ValueError(f"{key} 유효한 YYYY-MM-DD 날짜 필요") from None
        if "choices" in f and value not in f["choices"]:
            raise ValueError(f"{key} 열거 범위 오류")
        clean[key] = value
    return clean, evidence


def classes(ir, case):
    """Preserve cut points and one representative per nonempty integer gap."""
    ordered = set()
    literals = {}
    for node in ir["nodes"]:
        if node["op"] == "CMP":
            ordered.add(node["fact"])
        if node["op"] in ("EQ", "CMP"):
            literals.setdefault(node["fact"], set()).add(node["value"])
    groups = []
    size = 1
    for i, f in enumerate(ir["facts"]):
        if case.get(f["name"]) is not None:
            continue
        if f["type"] == "date":
            # Unknown civil dates cannot be completed with Boolean samples.
            domain = [None]
        elif i in ordered:
            cuts = sorted(literals[i])
            domain = [cuts[0]-1, *cuts, cuts[-1]+1]
            domain.extend(a+1 for a, b in zip(cuts, cuts[1:]) if a+1 < b)
        elif f["type"] == "integer":
            used = literals.get(i, set())
            other = next(n for n in range(len(used)+1) if n not in used)
            domain = sorted(used) + [other]
        else:
            domain = f.get("choices", (False, True))
        size *= len(domain)
        if size > 2**LIMIT:
            return None
        groups.append(domain)
    return groups


def check_typed(ir):
    if ir["irVersion"] == "2.7":
        return dict(status="UNKNOWN", reason="절차 모델은 --trace로 실행하세요")
    if any(f["type"] == "date" for f in ir["facts"]):
        return dict(status="UNKNOWN", reason="날짜 전체 탐색 미지원. --facts로 사건을 입력하세요")
    domains = classes(ir, {})
    if domains is None:
        return dict(status="UNKNOWN", reason="입력 조합 한도 초과")
    witnesses = {}
    pending = {}
    fired = set()
    total = compatible = 0
    uncertain = False
    for row in product(*domains):
        total += 1
        case = {f["name"]: v for f, v in zip(ir["facts"], row)}
        result = run(ir, case)
        if result["status"] == "OUTSIDE":
            continue
        unresolved = result["status"] == "UNKNOWN"
        if unresolved:
            uncertain = True
        else:
            compatible += 1
        if None in result["activation"].values() or result.get("modalStatus") == "UNKNOWN":
            uncertain = True
        fired.update(k for k, v in result["activation"].items() if v)
        deferred = result.get("pendingConflicts", [])
        if deferred:
            uncertain = True
        for key in conflicts(ir, result) + deferred:
            bucket = pending if unresolved or key in deferred else witnesses
            if key not in bucket:
                bucket[key] = {
                    f["name"]: dict(value=v, evidence="가상 탐색값") if f.get("expert") else v
                    for f, v in zip(ir["facts"], row)}
    if uncertain:
        return dict(status="UNKNOWN", reason="목록·도출 사실 또는 우선관계로 검사 미확정", classes=total,
                    firstWitness=witnesses, unresolvedWitness=pending, unreachable=None)
    domain = "INTEGER_INTERVALS" if any(n["op"] == "CMP" for n in ir["nodes"]) else "EQUALITY_CLASSES"
    return dict(status="ENUMERATED" if compatible else "OUTSIDE", domain=domain,
                classes=total, compatible=compatible, firstWitness=witnesses,
                unreachable=[r["id"] for r in ir["rules"] if r["id"] not in fired] if compatible else None)
