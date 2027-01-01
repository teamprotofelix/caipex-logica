"""Index freshly compiled declarations by source unit, IR pointer and case observation."""


def observation(section, item, case, result):
    key = item.get("id", item.get("name"))
    if section == "facts":
        return dict(provided=key in case, value=case.get(key))
    if section == "rules":
        return dict(active=result["activation"].get(key),
                    outputs=[k for k, ids in result["outputs"].items() if key in ids])
    if section == "sets":
        return dict(quantifiers=[q for q in result.get("quantifiers", []) if q["group"] == key])
    if section == "deadlines":
        return result.get("deadlines", {}).get(key)
    if section == "objects":
        return {k: v for k, v in case.items() if k.startswith(key+".")}
    return dict(calendarVersion=item["version"])


def trace(ir, units, case, result, procedure=None):
    """Unanchored scalar facts use the explicit reverse links in the source map."""
    by_unit = {uid: [] for uid in units}
    declarations = {}
    for section in ("objects", "facts", "sets", "calendars", "deadlines", "rules"):
        for i, item in enumerate(ir.get(section, [])):
            key = item.get("id", item.get("name"))
            refs = item.get("unitIds")
            if section == "facts" and not refs:
                refs = [uid for uid, u in units.items() if key in u["factIds"]]
            if not refs or not set(refs) <= units.keys():
                raise ValueError(f"{key} 원문 S번호 누락 또는 범위 오류")
            pointer = f"/{section}/{i}"
            for uid in refs:
                by_unit[uid].append(pointer)
            entry = {k: item[k] for k in ("at", "sourceAt", "type", "choices", "kind", "mode",
                                           "expert", "objectId", "parent", "members", "owner") if k in item}
            entry.update(name=key, unitIds=refs, observation=observation(section, item, case, result))
            if section == "calendars":
                entry["observation"]["deadlines"] = [
                    d["id"] for d in ir["deadlines"] if d["policy"]["calendar"] == key]
            declarations[pointer] = entry
    index = dict(byUnit=by_unit, declarations=declarations)
    if ir["irVersion"] in ("2.4", "2.5", "2.6", "2.7"):
        provenance(index, ir, case, result)
    if procedure is not None:
        from .procedure_trace import connect
        index["procedure"] = connect(index, ir["procedure"], **procedure)
    for uid, links in by_unit.items():
        unit = units[uid]
        for section, field in (("facts", "factIds"), ("rules", "ruleIds")):
            expected = {declarations[p]["name"] for p in links if p.startswith("/"+section+"/")}
            if set(unit[field]) != expected:
                raise ValueError(f"{uid} {field} 역참조 불일치")
        checks = index.get("procedure", {}).get("checksByUnit", {})
        if bool(links or uid in checks) == bool(unit["excludedReason"]):
            raise ValueError(f"{uid} 선언 연결 또는 제외 사유 필요")
    return index


def provenance(index, ir, case, result):
    """Keep the expression DAG shared. Reference evaluation remains authoritative."""
    from .reference import local_activation, validate_case, values

    table = values(ir, validate_case(ir, case)[0])
    entries = index["declarations"]
    nodes = index["nodes"] = {}

    def register(pointer, item, name, observation, optional=False):
        refs = item["unitIds"]
        if not refs and not optional:
            raise ValueError(f"{name} 원문 S번호 누락")
        for uid in refs:
            if uid not in index["byUnit"]:
                raise ValueError(f"{name} 원문 S번호 범위 오류")
            index["byUnit"][uid].append(pointer)
        entries[pointer] = dict(name=name, unitIds=refs, at=item["at"], sourceAt=item["sourceAt"],
                                observation=observation)

    facts = {f["name"]: f"/facts/{i}" for i, f in enumerate(ir["facts"])}
    for i, act in enumerate(ir["acts"]):
        fact = entries[facts[act["name"]]]
        if set(fact["unitIds"]) != set(act["unitIds"]):
            raise ValueError(f"{act['name']} 행위와 사실의 S번호 불일치")
        fact["observation"]["act"] = f"/acts/{i}"
        register(f"/acts/{i}", act, act["name"], result["actualActs"][act["name"]])

    for i, node in enumerate(ir["nodes"]):
        path = f"/nodes/{i}"
        step = nodes[path] = dict(op=node["op"], value=table[i],
                                  inputs=[f"/nodes/{n}" for n in node.get("args", [])])
        if "fact" in node:
            step["inputs"].append(f"/facts/{node['fact']}")
        if node["op"] != "DERIVE":
            continue
        derived = result["derived"][node["name"]]
        if derived["value"] is None:
            step["reason"] = ("상충 도출" if derived["conflict"] else
                              "조건 미상" if any(c["active"] is None for c in derived["clauses"])
                              else "발동 근거 없음")
        for j, clause in enumerate(derived["clauses"]):
            pointer = f"{path}/clauses/{j}"
            step["inputs"].append(pointer)
            obs = dict(when=f"/nodes/{clause['when']}", active=clause["active"],
                       conclusion=clause["conclusion"], derived=node["name"], value=table[i],
                       reason=step.get("reason"))
            register(pointer, clause, clause["id"], obs)

    paths = {rule["id"]: f"/rules/{i}" for i, rule in enumerate(ir["rules"])}
    index["effects"] = {key: [paths[r] for r in ids] for key, ids in result["outputs"].items()}
    for rule in ir["rules"]:
        rid = rule["id"]
        obs = entries[paths[rid]]["observation"]
        local = local_activation(rule, table)
        obs.update(context={k: rule[k] for k in ("scope", "actor", "action", "target", "time",
                                                "direction", "mode") if k in rule},
                   when=f"/nodes/{rule['when']}", local=local, relations=[])
        if rule["unless"] is not None:
            obs["unless"] = f"/nodes/{rule['unless']}"
        if rid not in result["activation"]:
            obs["reason"] = result.get("reason", result["status"])
            continue
        obs["eligible"] = result.get("eligible", result["activation"])[rid]
        if obs["active"] is None:
            obs["reason"] = ("예외 적용 미확정" if rid in result.get("pendingPriority", {}) else
                             "상위 규칙 미확정" if local is True else "조건 또는 자체 예외 미확정")

    for i, link in enumerate(ir.get("exceptions", [])):
        pointer = f"/exceptions/{i}"
        child, target = link["rule"], link["target"]
        for rid in (child, target):
            entries[paths[rid]]["observation"]["relations"].append(pointer)
        if child not in result["activation"]:
            state = "미평가"
        elif link in result["suppressed"].get(target, []):
            state = "억제"
        elif link in result["pendingPriority"].get(target, []):
            state = "미확정"
        elif link in result["unranked"]:
            state = "우선 근거 없음"
        else:
            state = "미적용"
        register(pointer, link, link["kind"], dict(rule=paths[child], target=paths[target],
                 state=state, active=result["activation"].get(child)), optional=True)

    for k in ("constraints", "reason", "modalStatus", "modalCandidates", "pendingConflicts",
              "uncheckedModes", "derivationConflicts"):
        if k in result:
            index[k] = result[k]
