"""Finite Boolean verification for EGL. Question domains never filter the background."""
from itertools import product

if __package__:
    from .egl_eval import active, observations, truth
    from .egl_parser import MODES, name, parse_expr
else:
    from egl_eval import active, observations, truth
    from egl_parser import MODES, name, parse_expr

LIMIT = 14


def canonical(expr):
    """Hashable tree for conjunction sets. Keep the parser's original IR intact."""
    if isinstance(expr, str):
        return expr
    op, children = next(iter(expr.items()))
    return op, frozenset(map(canonical, children))


def assignments(model, given=None):
    fixed = {k: v for k, v in (given or {}).items() if v is not None}
    free = [k for k in model["facts"] if k not in fixed]
    for bits in product((False, True), repeat=len(free)):
        case = fixed | dict(zip(free, bits))
        if all(truth(expr, case) for expr in model["constraints"]):
            yield case


def unknown(reason):
    return {"status": "UNKNOWN", "reason": reason}


def partial(model, given):
    if not isinstance(given, dict) or any(
        key not in model["facts"] or type(value) not in (bool, type(None))
        for key, value in given.items()
    ):
        raise ValueError("사실 입력 오류")
    values = [truth(expr, given) for expr in model["constraints"]]
    if False in values:
        return dict(status="OUTSIDE", constraints=values, activation={})
    if len(model["facts"]) > LIMIT and None in values:
        return dict(unknown("14개 사실 한도"), constraints=values, activation={})
    if None in values and next(assignments(model, given), None) is None:
        return dict(status="OUTSIDE", constraints=values, activation={})
    # A satisfying completion is evidence of compatibility only.
    return dict(status="COMPATIBLE", constraints=values,
                activation={r["id"]: active(r, given) for r in model["rules"]})


def target_key(rule):
    return "/".join(rule[k] for k in ("scope", "actor", "action"))


def parse_target(value):
    parts = value.split("/")
    if len(parts) != 3:
        raise ValueError("범위/주체/행위 필요")
    return "/".join(map(name, parts))


def exclusive_pairs(question):
    """Expand mode pairs per observed target, or compare two full output keys."""
    for left, right in question["exclusive"]:
        if left == right:
            raise ValueError("동일 결론의 배타 선언")
        if left in MODES and right in MODES:
            for target in question["observe"]:
                yield target + "/" + left, target + "/" + right
        else:
            for key in (left, right):
                target, _, mode = key.rpartition("/")
                if target not in question["observe"] or mode not in MODES:
                    raise ValueError("배타 결론의 대상 또는 양태 오류")
            yield left, right


def conflict_keys(outputs, targets, pairs):
    keys = set()
    for key in outputs:
        target, mode = key.rsplit("/", 1)
        if targets is not None and target not in targets:
            continue
        if mode == "금지" and any(target + "/" + m in outputs for m in ("의무", "허용", "재량")):
            keys.add("LOG-001 " + target)
    for left, right in pairs:
        if left not in outputs or right not in outputs:
            continue
        a, x = left.rsplit("/", 1)
        b, y = right.rsplit("/", 1)
        if a == b and "금지" in (x, y) and {x, y} & {"의무", "허용", "재량"}:
            continue  # Already represented by the built-in conflict for this target.
        keys.add("LOG-001 " + " <> ".join(sorted((left, right))))
    return sorted(keys)


def check(m, other=None, target=None, *, question=None):
    model = m
    if other is not None:
        if (model["facts"] != other["facts"] or
                set(map(canonical, model["constraints"])) != set(map(canonical, other["constraints"]))):
            raise ValueError("공통 사실 정의와 제약을 먼저 정렬하세요")
    if target is not None and not any(target == target_key(r) for r in model["rules"]):
        raise ValueError("판단 대상 오류")
    required = modes = None
    targets = None
    pairs = []
    if question is not None:
        targets = [parse_target(t) for t in question["observe"]]
        pairs = list(exclusive_pairs(question))
        if question["requiredWhen"] is not None:
            required = parse_expr(question["requiredWhen"], model["facts"])
            modes = question["allowedModes"]
        if "strategy" in question and question["strategy"] != "independent":
            raise ValueError("미지원 탐색 방식")
        if question.get("strategy") == "independent":
            if other is not None or target is not None or question.get("compare") is not None:
                raise ValueError("독립 탐색은 단일 모델 질문만 지원")
            if __package__:
                from .domain_scaling import solve
            else:
                from domain_scaling import solve
            return solve(model, targets, pairs, required, modes)
    if len(model["facts"]) > LIMIT:
        return unknown("14개 사실 한도")
    return scan(model, other, target, targets, pairs, required, modes, assignments(model))


def scan(model, other, target, targets, pairs, required, modes, cases):
    possible, fired, hits = set(), set(), {}
    count = required_count = 0
    for case in cases:
        count += 1
        outputs = observations(model, case)
        possible.update(r["id"] for r in model["rules"] if truth(r["when"], case))
        fired.update(rid for ids in outputs.values() for rid in ids)
        for key in conflict_keys(outputs, targets, pairs):
            hits.setdefault(key, dict(input=case, outputs=outputs))
        if target and not any(k.startswith(target + "/") for k in outputs):
            hits.setdefault("unobserved", dict(input=case))
        if required is not None and truth(required, case):
            required_count += 1
            for observed in targets:
                if not any(observed + "/" + mode in outputs for mode in modes):
                    hits.setdefault("COM-001 " + observed, dict(input=case, outputs=outputs))
        if other is not None:
            after = observations(other, case)
            if outputs != after:
                kind = "effect" if outputs.keys() != after.keys() else "basisOnly"
                hits.setdefault(kind, dict(input=case, before=outputs, after=after))

    if not count:
        return dict(unknown("배경 제약 모순"), cases=0)
    missing = [r["id"] for r in model["rules"] if r["id"] not in fired]
    result = dict(status="ENUMERATED", cases=count, firstWitness=hits, unreachable=missing)
    if missing:
        result["unreachableReasons"] = {
            rid: "LOG-003" if rid in possible else "LOG-002" for rid in missing
        }
    if required is not None:
        result.update(requiredCases=required_count, outsideCases=count-required_count)
        if not required_count:
            result.update(unknown("판단 의무 영역이 비어 있음"))
    return result
