"""Exact bounded simultaneous activation over independent IR components."""
from itertools import product
from math import prod
from time import monotonic

if __package__:
    from .domain_scaling import components, MAX_FACTS
    from .compiler.reference import values, local_activation, apply_exceptions, LIMIT
else:
    from domain_scaling import components, MAX_FACTS
    from compiler.reference import values, local_activation, apply_exceptions, LIMIT

MAX_CASES = 2 ** LIMIT


def dependencies(ir):
    """Collect transitive inputs of each expression, including both derivation signs."""
    refs = []
    for node in ir["nodes"]:
        if "fact" in node:
            names = {ir["facts"][node["fact"]]["name"]}
        else:
            children = node.get("args", []) + [c["when"] for c in node.get("clauses", [])]
            names = set().union(*(refs[i] for i in children))
        refs.append(names)
    return refs


def representatives(ir, query):
    # All supported numeric tests are against constants. Truth cannot change
    # between consecutive cut points, even for negative or very wide bounds.
    domains = {}
    for fact in ir["facts"]:
        name = fact["name"]
        domains[name] = {False, True} if fact["type"] == "boolean" else {query["bounds"][name][0]}
    for node in ir["nodes"]:
        if node["op"] in ("CMP", "EQ"):
            name = ir["facts"][node["fact"]]["name"]
            lo, hi = query["bounds"][name]
            for point in (node["value"], node["value"] + 1):
                if lo <= point <= hi:
                    domains[name].add(point)
    return {k: sorted(v) for k, v in domains.items()}


def plan(ir, query):
    domains = representatives(ir, query)
    refs = dependencies(ir)
    rules = {r["id"]: r for r in ir["rules"]}
    links = [{e["rule"], e["target"]} for e in ir.get("exceptions", [])]
    requested = set(query["rules"])
    groups = [g for g in components(rules, links) if g & requested]
    rule_refs = {}
    for group in groups:
        names = set().union(*(refs[rules[r][key]] for r in group
                              for key in ("when", "unless") if rules[r][key] is not None))
        for rid in group & requested:
            rule_refs[rid] = names
    constraints = {i: refs[i] for i in ir["constraints"]}
    parts = []
    free = []
    for group in components(domains, [*constraints.values(), *rule_refs.values()]):
        names = [name for name in domains if name in group]
        checks = [i for i, deps in constraints.items() if deps <= group]
        targets = [rid for rid in query["rules"] if rule_refs[rid] <= group]
        if checks or targets:
            parts.append(dict(facts=names, constraints=checks, rules=targets,
                              cases=prod(len(domains[k]) for k in names)))
        else:
            free.extend(names)
    whole = dict(facts=list(domains), constraints=ir["constraints"], rules=query["rules"],
                 cases=prod(map(len, domains.values())))
    scope = dict(totalFacts=len(domains), ruleDependencies={k: sorted(rule_refs[k]) for k in query["rules"]},
                 questionFacts=[k for part in parts if part["rules"] for k in part["facts"]],
                 freeFacts=free, components=parts, fullCases=whole["cases"],
                 partitionCases=sum(p["cases"] for p in parts), limit=MAX_CASES)
    return domains, whole, scope


def enumerate_parts(ir, domains, jobs, timeout_ms):
    deadline = monotonic() + timeout_ms / 1000
    case = {key: choices[0] for key, choices in domains.items()}
    rules = {r["id"]: r for r in ir["rules"]}
    visited = 0
    impossible = uncertain = False
    for job in jobs:
        valid = possible = matched = unresolved = False
        names = job["facts"]
        for row in product(*(domains[k] for k in names)):
            if monotonic() >= deadline:
                return dict(status="UNKNOWN", reason="timeout", visited=visited)
            visited += 1
            case.update(zip(names, row))
            table = values(ir, case)
            guards = [table[i] for i in job["constraints"]]
            if False in guards:
                continue
            if None in guards:
                possible = True
                continue
            valid = True
            if ir.get("exceptions"):
                result = dict(activation={k: local_activation(r, table) for k, r in rules.items()})
                apply_exceptions(ir["exceptions"], result)
                active = [result["activation"][k] for k in job["rules"]]
            else:
                active = [local_activation(rules[k], table) for k in job["rules"]]
            if False not in active:
                if None in active:
                    unresolved = True
                else:
                    matched = True
                    break
        # Even after a local UNSAT, a disconnected constraint can empty the domain.
        if not valid and not possible:
            return dict(status="OUTSIDE", reason="범위 내 배경 제약 모순", visited=visited)
        if not matched:
            if not valid or possible or unresolved:
                uncertain = True
            else:
                impossible = True
    if uncertain:
        return dict(status="UNKNOWN", reason="도출·제약·규칙 발동 미확정", visited=visited)
    if impossible:
        return dict(status="UNSAT", reason="허용 사건 중 동시 발동 불가", visited=visited)
    return dict(status="SAT", witness=case, visited=visited)
