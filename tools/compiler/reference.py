"""Three-valued evaluation of freshly compiled IR, independent of legacy tree walkers."""
from itertools import product

if __package__ == "compiler":
    from egl_checks import LIMIT, conflict_keys
else:
    from ..egl_checks import LIMIT, conflict_keys


def values(ir, case):
    result = []
    for node in ir["nodes"]:
        op = node["op"]
        if op == "EQ":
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


def evaluate(ir, case):
    if ir["irVersion"] == "2.1":
        clean, evidence = validate_case(ir, case)
        result = run(ir, clean)
        result["expertEvidence"] = evidence
        result["conflicts"] = conflict_keys(result["outputs"], None, [])
        return result
    names = [f["name"] for f in ir["facts"]]
    if not isinstance(case, dict) or case.keys()-set(names) or any(
            v is not None and type(v) is not bool for v in case.values()):
        raise ValueError("선언한 사실명과 true, false, null만 허용")
    return run(ir, case)


def run(ir, case):
    table = values(ir, case)
    constraints = [table[i] for i in ir["constraints"]]
    result = dict(status="COMPATIBLE", constraints=constraints, activation={}, outputs={}, evidence={})
    if False in constraints:
        return dict(result, status="OUTSIDE")
    if None in constraints:
        free = [f["name"] for f in ir["facts"] if case.get(f["name"]) is None]
        if ir["irVersion"] == "2" and len(ir["facts"]) > LIMIT:
            return dict(result, status="UNKNOWN", reason=f"{LIMIT}개 사실 한도")
        domains = classes(ir, case)
        if domains is None:
            return dict(result, status="UNKNOWN", reason="입력 조합 한도 초과")
        for bits in product(*domains):
            full = values(ir, case | dict(zip(free, bits)))
            if all(full[i] for i in ir["constraints"]):
                break
        else:
            return dict(result, status="OUTSIDE")
    for r in ir["rules"]:
        guard = table[r["when"]]
        exc = False if r["unless"] is None else table[r["unless"]]
        fired = False if guard is False or exc is True else None if None in (guard, exc) else True
        result["activation"][r["id"]] = fired
        if fired:
            key = "/".join(r[k] for k in ("scope", "actor", "action", "mode"))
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
        expected = {"boolean": bool, "integer": int, "enum": str}[f["type"]]
        if type(value) is not expected:
            raise ValueError(f"{key} 타입 불일치 ({f['type']})")
        if "choices" in f and value not in f["choices"]:
            raise ValueError(f"{key} 열거 범위 오류")
        clean[key] = value
    return clean, evidence


def classes(ir, case):
    """Equality is the only integer predicate, so one fresh value covers all other integers."""
    literals = {}
    for node in ir["nodes"]:
        if node["op"] == "EQ":
            literals.setdefault(node["fact"], set()).add(node["value"])
    groups = []
    size = 1
    for i, f in enumerate(ir["facts"]):
        if case.get(f["name"]) is not None:
            continue
        if f["type"] == "integer":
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
    domains = classes(ir, {})
    if domains is None:
        return dict(status="UNKNOWN", reason="입력 조합 한도 초과")
    witnesses = {}
    fired = set()
    total = compatible = 0
    for row in product(*domains):
        total += 1
        case = {f["name"]: v for f, v in zip(ir["facts"], row)}
        result = run(ir, case)
        if result["status"] == "OUTSIDE":
            continue
        compatible += 1
        fired.update(k for k, v in result["activation"].items() if v)
        for key in conflict_keys(result["outputs"], None, []):
            if key not in witnesses:
                witnesses[key] = {
                    f["name"]: dict(value=v, evidence="가상 탐색값") if f.get("expert") else v
                    for f, v in zip(ir["facts"], row)}
    return dict(status="ENUMERATED" if compatible else "OUTSIDE", domain="EQUALITY_CLASSES",
                classes=total, compatible=compatible, firstWitness=witnesses,
                unreachable=[r["id"] for r in ir["rules"] if r["id"] not in fired] if compatible else None)
