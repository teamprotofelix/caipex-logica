"""Isolated optional Z3 process. Only the parent compiles EGL and certifies cases."""
import json
import operator
import sys

OPS = {"=": operator.eq, "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}


def solve(ir, query):
    import z3
    solver = z3.Solver()
    solver.set(timeout=query["timeoutMs"], random_seed=query["seed"])
    symbols = []
    for i, fact in enumerate(ir["facts"]):
        if fact["type"] == "boolean":
            symbol = z3.Bool(f"x{i}")
        else:
            symbol = z3.Int(f"x{i}")
            lo, hi = query["bounds"][fact["name"]]
            solver.add(symbol >= lo, symbol <= hi)
        symbols.append(symbol)
    nodes = []
    for n in ir["nodes"]:
        op = n["op"]
        if op == "FACT":
            expr = symbols[n["fact"]]
        elif op in ("CMP", "EQ"):
            expr = OPS[n.get("comparator", "=")](symbols[n["fact"]], n["value"])
        else:
            combine = {"NOT": z3.Not, "ALL": z3.And, "ANY": z3.Or}[op]
            expr = combine(*(nodes[i] for i in n["args"]))
        nodes.append(expr)
    solver.add(*(nodes[i] for i in ir["constraints"]))
    for background in (True, False):
        if not background:
            for rule in ir["rules"]:
                if rule["id"] in query["rules"]:
                    solver.add(nodes[rule["when"]])
                    if rule["unless"] is not None:
                        solver.add(z3.Not(nodes[rule["unless"]]))
        status = solver.check()
        if status == z3.unknown:
            return dict(status="UNKNOWN", reason=solver.reason_unknown())
        if status == z3.unsat:
            if background:
                return dict(status="OUTSIDE", reason="범위 내 배경 제약 모순")
            return dict(status="UNSAT", reason="허용 사건 중 동시 발동 불가")
    model = solver.model()
    case = {}
    for fact, symbol in zip(ir["facts"], symbols):
        value = model.eval(symbol, model_completion=True)
        case[fact["name"]] = z3.is_true(value) if fact["type"] == "boolean" else value.as_long()
    return dict(status="SAT", witness=case)


def main():
    import resource
    ir, query = json.load(sys.stdin)
    limit = query["memoryMiB"] * 1024**2
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    import z3
    return solve(ir, query) | {"solverVersion": z3.get_version_string()}


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (MemoryError, OSError, ImportError) as error:
        print(json.dumps(dict(status="UNKNOWN", reason=str(error) or "memory limit")))
