"""Finite, event-driven traces with a fixed case and three-valued guards."""
from collections import defaultdict

from .reference import evaluate, validate_case, values


def reachable(initial, outgoing, allowed):
    seen = {initial}
    queue = [initial]
    while queue:
        for edge in outgoing[queue.pop()]:
            if allowed(edge) and edge["end"] not in seen:
                seen.add(edge["end"])
                queue.append(edge["end"])
    return seen


def execute(ir, trace):
    if ir["irVersion"] != "2.7":
        raise ValueError("절차 선언이 있는 EGL 0.2 필요")
    if (not isinstance(trace, dict) or set(trace) != {"facts", "events"}
            or not isinstance(trace["events"], list)):
        raise ValueError("facts 객체와 events 배열 필요")
    graph = ir["procedure"]
    states = {s["id"] for s in graph["states"]}
    events = {s["id"] for s in graph["events"]}
    finals = {s["id"] for s in graph["finals"]}
    initial = graph["initial"]["id"]
    for event in trace["events"]:
        if not isinstance(event, str) or event not in events:
            raise ValueError(f"미선언 사건 {event}")
    outgoing = defaultdict(list)
    for edge in graph["transitions"]:
        outgoing[edge["start"]].append(edge)
    structural = reachable(initial, outgoing, lambda edge: True)
    # The rule engine observes facts only. Its outputs never insert events.
    model = dict(ir, irVersion="2.6" if ir["modal"] else "2.5")
    facts, _ = validate_case(model, trace["facts"])
    rules = evaluate(model, trace["facts"])
    result = dict(initial=initial, current=initial, steps=[], ruleResult=rules,
                  structurallyUnreachable=sorted(states-structural), consumed=0)
    if rules["status"] != "COMPATIBLE" or None in rules["constraints"]:
        return dict(result, status="OUTSIDE" if rules["status"] == "OUTSIDE" else "UNKNOWN",
                    reason="배경 제약 위반 또는 미확정")
    table = values(model, facts)
    guards = {t["id"]: True if t["when"] is None else table[t["when"]] for t in graph["transitions"]}

    def possible(edge):
        return guards[edge["id"]] is not False

    # Unresolved guards are retained, so absence of a path is conservative.
    upper = reachable(initial, outgoing, possible)
    blocked = sorted(s for s in upper-finals if not any(map(possible, outgoing[s])))
    result.update(guards=guards, caseUnreachable=sorted(states-upper), blockedStates=blocked)
    current = initial
    for i, event in enumerate(trace["events"], 1):
        candidates = [e for e in outgoing[current] if e["event"] == event]
        enabled = [e for e in candidates if guards[e["id"]] is True]
        step = dict(index=i, start=current, event=event,
                    candidates=[dict(id=e["id"], guard=guards[e["id"]], at=e["at"],
                                     unitIds=e["unitIds"]) for e in candidates])
        result["steps"].append(step)
        if len(enabled) > 1:
            status = "AMBIGUOUS"
        elif any(guards[e["id"]] is None for e in candidates):
            status = "UNKNOWN"
        elif not enabled:
            status = "BLOCKED" if current in blocked else "REJECTED"
        else:
            edge = enabled[0]
            current = edge["end"]
            step.update(status="TAKEN", transition=edge["id"], end=current)
            result.update(current=current, consumed=i)
            continue
        step.update(status=status, available=sorted({e["event"] for e in outgoing[current] if possible(e)}))
        return dict(result, status=status)
    if current in finals:
        status = "COMPLETED"
    elif current in blocked:
        status = "BLOCKED"
    elif not any(guards[e["id"]] is True for e in outgoing[current]):
        status = "UNKNOWN"
    else:
        status = "OPEN"
    return dict(result, status=status)
