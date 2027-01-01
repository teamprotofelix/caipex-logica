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


def trace(ir, units, case, result):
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
    for uid, links in by_unit.items():
        unit = units[uid]
        for section, field in (("facts", "factIds"), ("rules", "ruleIds")):
            expected = {declarations[p]["name"] for p in links if p.startswith("/"+section+"/")}
            if set(unit[field]) != expected:
                raise ValueError(f"{uid} {field} 역참조 불일치")
        if bool(links) == bool(unit["excludedReason"]):
            raise ValueError(f"{uid} 선언 연결 또는 제외 사유 필요")
    return dict(byUnit=by_unit, declarations=declarations)
