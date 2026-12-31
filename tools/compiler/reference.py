"""Three-valued evaluation of freshly compiled IR, independent of legacy tree walkers."""
from itertools import product

if __package__ == "compiler":
    from egl_checks import LIMIT
else:
    from ..egl_checks import LIMIT


def values(ir, case):
    result = []
    for node in ir["nodes"]:
        op = node["op"]
        if op == "FACT":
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
    names = [f["name"] for f in ir["facts"]]
    if not isinstance(case, dict) or case.keys()-set(names) or any(
            v is not None and type(v) is not bool for v in case.values()):
        raise ValueError("선언한 사실명과 true, false, null만 허용")
    table = values(ir, case)
    constraints = [table[i] for i in ir["constraints"]]
    result = dict(status="COMPATIBLE", constraints=constraints, activation={}, outputs={}, evidence={})
    if False in constraints:
        return dict(result, status="OUTSIDE")
    if None in constraints:
        if len(names) > LIMIT:
            return dict(result, status="UNKNOWN", reason=f"{LIMIT}개 사실 한도")
        free = [k for k in names if case.get(k) is None]
        for bits in product((False, True), repeat=len(free)):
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
