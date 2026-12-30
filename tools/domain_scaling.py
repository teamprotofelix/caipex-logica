"""Exact Boolean counting for single-model questions over independent domains."""
from collections import defaultdict
import hashlib
import json
from math import prod

if __package__:
    from .egl_checks import LIMIT, assignments, scan, conflict_keys, target_key
    from .egl_eval import active, observations, truth
else:
    from egl_checks import LIMIT, assignments, scan, conflict_keys, target_key
    from egl_eval import active, observations, truth


MAX_FACTS = 256
MAX_WORK = 2_000_000


def dependencies(expr):
    if expr is None:
        return set()
    if isinstance(expr, str):
        return {expr}
    return set().union(*(dependencies(child) for child in next(iter(expr.values()))))


def components(facts, links):
    """Join facts occurring together in a constraint, including transitive links."""
    neighbors = {key: set() for key in facts}
    for edge in links:
        if edge:
            first = min(edge)
            for key in edge:
                neighbors[first].add(key)
                neighbors[key].add(first)
    seen = set()
    for key in facts:
        if key in seen:
            continue
        group = {key}
        stack = [key]
        while stack:
            new = neighbors[stack.pop()] - group
            stack.extend(new)
            group.update(new)
        seen.update(group)
        yield frozenset(group)


def projection(model, names, rules, constraints):
    return dict(model, facts={k: v for k, v in model["facts"].items() if k in names},
                rules=rules, constraints=[expr for refs, expr in constraints if refs <= names])


def solve(model, targets, pairs, required, modes):
    facts = model["facts"]
    if len(facts) > MAX_FACTS:
        return dict(status="UNKNOWN", reason=f"독립 탐색 전체 사실 한도 {MAX_FACTS}개")

    selected = []
    others = []
    focus = dependencies(required)
    for rule in model["rules"]:
        refs = dependencies(rule["when"]) | dependencies(rule["unless"])
        if target_key(rule) in targets:
            selected.append(rule)
            focus.update(refs)
        else:
            others.append((rule, refs))

    constraints = [(dependencies(expr), expr) for expr in model["constraints"]]
    groups = list(components(facts, [refs for refs, _ in constraints]))
    by_fact = {key: group for group in groups for key in group}
    main = frozenset().union(*(by_fact[k] for k in focus))
    independent = [g for g in groups if g.isdisjoint(main)]
    # Reachability is reported even for unobserved rules. Evaluate each on its
    # own constraint closure, never using a single arbitrary background value.
    reach = defaultdict(list)
    for rule, refs in others:
        scope = frozenset().union(*(by_fact[k] for k in refs))
        reach[scope].append(rule)

    def ordered(group):
        return [k for k in facts if k in group]

    plan = dict(totalFacts=len(facts), questionFacts=ordered(main),
                questionRules=[r["id"] for r in selected], visited=0,
                components=[], replayed=0)

    def stop(reason):
        return dict(status="UNKNOWN", reason=reason, domain=plan)

    jobs = [(main, selected)] + [(g, []) for g in independent] + list(reach.items())
    work = 0
    for index, (group, rules) in enumerate(jobs):
        if len(group) > LIMIT:
            phase = "질문" if index == 0 else ("도달성" if rules else "배경 제약")
            return stop(f"{phase} 결합 범위 {len(group)}개 사실이 {LIMIT}개 한도 초과")
        cost = 1 + len(rules) + sum(refs <= group for refs, _ in constraints)
        if index == 0:
            cost += len(targets) + len(pairs)
        work += (1 << len(group)) * cost
        if work > MAX_WORK:
            return stop(f"독립 탐색 작업 한도 {MAX_WORK} 초과")

    digest = hashlib.sha256()

    def record(value):
        digest.update(json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n")

    def stream(local):
        record([list(local["facts"]), [rule["id"] for rule in local["rules"]]])
        plan["visited"] += 1 << len(local["facts"])
        for case in assignments(local):
            record([case, observations(local, case)])
            yield case

    record([model, targets, pairs, required, modes])
    background = {}
    for group in independent:
        local = projection(model, group, [], constraints)
        count = 0
        for case in stream(local):
            if not count:
                background.update(case)
            count += 1
        plan["components"].append(dict(facts=ordered(group), allowed=count))
        if not count:
            return dict(stop("배경 제약 모순"), cases=0)
    factor = prod(c["allowed"] for c in plan["components"])
    plan["multiplier"] = factor
    local = projection(model, main, selected, constraints)
    result = scan(local, None, None, targets, pairs, required, modes, stream(local))
    plan["localAllowed"] = result["cases"]
    result["domain"] = plan
    if not result["cases"]:
        return result
    for key in ("cases", "requiredCases", "outsideCases"):
        if key in result:
            result[key] *= factor

    reasons = result.get("unreachableReasons", {})
    for scope, rules in reach.items():
        local = projection(model, scope, rules, constraints)
        possible, fired = set(), set()
        for case in stream(local):
            for rule in rules:
                if truth(rule["when"], case):
                    possible.add(rule["id"])
                if active(rule, case):
                    fired.add(rule["id"])
        for rule in rules:
            rid = rule["id"]
            if rid not in fired:
                reasons[rid] = "LOG-003" if rid in possible else "LOG-002"
    result["unreachable"] = [r["id"] for r in model["rules"] if r["id"] in reasons]
    if reasons:
        result["unreachableReasons"] = {rid: reasons[rid] for rid in result["unreachable"]}

    for label, hit in result["firstWitness"].items():
        full = background | hit["input"]
        case = {k: full[k] for k in facts}
        if not all(truth(expr, case) for expr in model["constraints"]):
            return stop("전체 모델 제약 재생 실패")
        outputs = observations(model, case)
        if label.startswith("COM-001 "):
            observed = label.split(" ", 1)[1]
            valid = truth(required, case) and not any(observed + "/" + m in outputs for m in modes)
        else:
            valid = label in conflict_keys(outputs, targets, pairs)
        if not valid:
            return stop("전체 모델 반례 재생 실패")
        hit.update(input=case, outputs=outputs)
        plan["replayed"] += 1
    plan["traceSha256"] = digest.hexdigest()
    return result
