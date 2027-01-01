"""Bounded event-prefix search for one fixed IR 2.7 case."""
from collections import defaultdict, deque
import re

from .procedure import execute
from .reference import validate_case


def validate(ir, request):
    if not ir or ir["irVersion"] != "2.7":
        raise ValueError("IR 2.7 절차 필요")
    if not isinstance(request, dict) or set(request) != {"facts", "temporal"}:
        raise ValueError("facts와 temporal 필요")
    query = request["temporal"]
    if not isinstance(query, dict) or set(query) != {"maxDepth", "maxPrefixes", "checks"}:
        raise ValueError("maxDepth, maxPrefixes, checks 필요")
    for key, limit in (("maxDepth", 256), ("maxPrefixes", 50000)):
        if type(query[key]) is not int or not 1 <= query[key] <= limit:
            raise ValueError(f"{key} 범위 1~{limit}")
    if not isinstance(query["checks"], list):
        raise ValueError("checks 배열 필요")
    events = {e["id"] for e in ir["procedure"]["events"]}
    dates = {f["name"] for f in ir["facts"] if f["type"] == "date"}
    deadlines = {d["id"] for d in ir["deadlines"]}
    ids = set()
    for rule in query["checks"]:
        if not isinstance(rule, dict) or not all(isinstance(v, str) for v in rule.values()):
            raise ValueError("검사 항목은 문자열 필드 필요")
        keys = {"id", "event", "unitId"}
        if set(rule) == keys | {"before"}:
            if rule["before"] not in events or rule["before"] == rule["event"]:
                raise ValueError("서로 다른 선언된 선행·후행 사건 필요")
        elif set(rule) == keys | {"deadline", "dateFact"}:
            if rule["deadline"] not in deadlines or rule["dateFact"] not in dates:
                raise ValueError("선언된 기한과 날짜 사실 필요")
        else:
            raise ValueError("선행 또는 기한 검사 항목 필요")
        if rule["event"] not in events or not re.fullmatch("S[0-9]+", rule["unitId"]):
            raise ValueError("선언된 사건과 S번호 필요")
        if not re.fullmatch("[A-Za-z가-힣_][A-Za-z가-힣_0-9]*", rule["id"]) or rule["id"] in ids:
            raise ValueError("검사 ID 오류 또는 중복")
        ids.add(rule["id"])
    return query


def search(ir, request, *, include_terminal=False):
    query = validate(ir, request)
    facts = request["facts"]
    root = execute(ir, dict(facts=facts, events=[]))
    graph = ir["procedure"]
    start = graph["initial"]["id"]
    finals = {row["id"] for row in graph["finals"]}
    result = dict(scope="FIXED_FACTS", query=query, initial=start, complete=False,
                  depthReached=0, stateCount=0, prefixes=0, terminalPaths=0,
                  reasons=[], findings=[], witnesses=[], reachedStates=[],
                  deadlines=root["ruleResult"].get("deadlines", {}))
    if "guards" not in root:
        return dict(result, status=root["status"], reasons=[root["reason"]],
                    unexercised=sorted(c["id"] for c in query["checks"]))
    clean, _ = validate_case(ir, facts)

    # Only transitions that P26 can actually take are traversed. Unknown and
    # ambiguous alternatives prevent both a complete verdict and false deadlocks.
    groups = defaultdict(lambda: defaultdict(list))
    for edge in graph["transitions"]:
        if root["guards"][edge["id"]] is not False:
            groups[edge["start"]][edge["event"]].append(edge)
    origins = {d["id"]: ir["facts"][d["start"]]["name"] for d in ir["deadlines"]}
    checks = defaultdict(list)
    for item in query["checks"]:
        checks[item["event"]].append(item)
    observed, reasons, reached, recorded = set(), set(), set(), set()

    def record(kind, key, path, states, **detail):
        if (kind, key) in recorded:
            return
        trace = dict(facts=facts, events=list(path))
        replay = execute(ir, trace)
        if (replay["consumed"] != len(path) or tuple(s.get("end") for s in replay["steps"]) != states[1:]
                or (kind == "DEADLOCK" and replay["status"] != "BLOCKED")):
            raise ValueError("경로 반례 재생 실패")
        taken = [step["event"] for step in replay["steps"]]
        if taken != list(path):
            raise ValueError("사건 순서 재생 실패")
        if kind == "MISSING_PREDECESSOR" and detail["check"]["before"] in taken[:-1]:
            raise ValueError("선행 누락 재생 실패")
        if kind == "LATE":
            due = replay["ruleResult"]["deadlines"][detail["check"]["deadline"]].get("due")
            if due != detail["due"] or detail["actual"] <= due:
                raise ValueError("기한 초과 재생 실패")
        wid = f"W{len(recorded)+1}"
        recorded.add((kind, key))
        result["findings"].append(dict(kind=kind, key=key, witnessId=wid, **detail))
        result["witnesses"].append(dict(witnessId=wid, input=trace, states=list(states),
                                        steps=replay["steps"], status=replay["status"]))

    queue = deque([((), (start,))])
    while queue:
        path, states = queue.popleft()
        current = states[-1]
        reached.add(current)
        result["prefixes"] += 1
        result["depthReached"] = max(result["depthReached"], len(path))
        if path:
            if current in states[:-1]:
                record("CYCLE", current, path, states, loopStart=states.index(current))
            for item in checks[path[-1]]:
                key = item["id"]
                observed.add(key)
                if "before" in item:
                    if item["before"] not in path[:-1]:
                        record("MISSING_PREDECESSOR", key, path, states, check=item)
                else:
                    actual = clean.get(item["dateFact"])
                    due = result["deadlines"][item["deadline"]].get("due")
                    if not actual or not due:
                        reasons.add("UNKNOWN_DATE " + key)
                    elif actual < clean[origins[item["deadline"]]]:
                        reasons.add("DATE_BEFORE_START " + key)
                    elif actual > due:
                        record("LATE", key, path, states, check=item, actual=actual, due=due)
        if current in finals:
            if include_terminal and not result["terminalPaths"]:
                sample = execute(ir, dict(facts=facts, events=list(path)))
                if sample["status"] != "COMPLETED" or sample["consumed"] != len(path):
                    raise ValueError("종결 경로 재생 실패")
                result["firstTerminal"] = sample["steps"]
            result["terminalPaths"] += 1
            continue
        if not groups[current]:
            record("DEADLOCK", current, path, states)
        for event, options in groups[current].items():
            if any(root["guards"][e["id"]] is None for e in options):
                reasons.add(f"UNKNOWN_GUARD {current} {event}")
            elif len(options) > 1:
                reasons.add(f"AMBIGUOUS {current} {event}")
            elif len(path) >= query["maxDepth"]:
                reasons.add("DEPTH_LIMIT")
            elif result["prefixes"] + len(queue) >= query["maxPrefixes"]:
                reasons.add("PREFIX_LIMIT")
            else:
                queue.append((path+(event,), states+(options[0]["end"],)))
    absent = sorted({c["id"] for c in query["checks"]} - observed)
    if recorded:
        status = "VIOLATION" if any(k != "CYCLE" for k, _ in recorded) else "CYCLE"
    elif reasons:
        status = "NOT_FOUND_WITHIN_LIMIT" if reasons <= {"DEPTH_LIMIT", "PREFIX_LIMIT"} else "UNKNOWN"
    elif absent:
        status = "NOT_EXERCISED"
    else:
        status = "NORMAL"
    return dict(result, status=status, stateCount=len(reached), reachedStates=sorted(reached),
                complete=not reasons, reasons=sorted(reasons), unexercised=absent)
