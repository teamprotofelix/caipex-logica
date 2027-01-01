"""Source links for recorded events and replayed finite witnesses in bundle 0.4."""


def connect(index, graph, run, guards, findings, witnesses):
    entries = index["declarations"]
    pointers = {}
    search = "query" in run
    reached = set(run["reachedStates"] if search else
                  [run["initial"]] + [s["end"] for s in run["steps"] if "end" in s])
    for section, rows in graph.items():
        pointers[section] = {}
        initial = section == "initial"
        for i, row in enumerate([rows] if initial else rows):
            key = row["id"]
            path = f"/procedure/{section}" + ("" if initial else f"/{i}")
            pointers[section][key] = path
            refs = row["unitIds"]
            if not refs or not set(refs) <= index["byUnit"].keys():
                raise ValueError(f"{key} 절차 원문 S번호 누락 또는 범위 오류")
            for uid in refs:
                index["byUnit"][uid].append(path)
            if section == "transitions":
                obs = dict(start=row["start"], event=row["event"], end=row["end"],
                           evaluated=key in guards, guard=guards.get(key))
                if row["when"] is not None:
                    obs["when"] = f"/nodes/{row['when']}"
            elif section == "events":
                obs = dict(outgoing=[e["id"] for e in graph["transitions"] if e["event"] == key])
            else:
                obs = dict(reached=key in reached)
            entries[path] = dict(name=key, kind=section, at=row["at"], sourceAt=row["sourceAt"],
                                 unitIds=refs, observation=obs)

    summary = dict(mode="SEARCH" if search else "RECORD", status=run["status"], paths=[],
                   checksByUnit={})
    states, events, edges = (pointers[k] for k in ("states", "events", "transitions"))

    def record(key, kind, steps, check=None):
        links = ["/procedure/initial", states[run["initial"]]]
        current = run["initial"]
        for step in steps:
            links.append(events[step["event"]])
            if "transition" in step:
                current = step["end"]
                links.extend([edges[step["transition"]], states[current]])
            else:
                links.extend(edges[c["id"]] for c in step["candidates"])
        if current in pointers["finals"]:
            links.append(pointers["finals"][current])
        if kind == "DEADLOCK":
            exits = [edges[t["id"]] for t in graph["transitions"] if t["start"] == current]
            links.extend(path for path in exits if path not in links)
        units = {uid for path in links for uid in entries[path]["unitIds"]}
        if check:
            units.add(check["unitId"])
        code = {"MISSING_PREDECESSOR": "PRC-001", "DEADLOCK": "PRC-003"}.get(kind)
        taken = [s["event"] for s in steps if s["status"] == "TAKEN"]
        summary["paths"].append(dict(id=key, kind=kind, code=code, pointers=links, taken=taken,
                                     check=check, unitIds=sorted(units)))

    if not search:
        record("case", "DEADLOCK" if run["status"] == "BLOCKED" else run["status"], run["steps"])
        return summary

    for field in ("complete", "reasons", "unexercised", "depthReached", "prefixes", "terminalPaths", "query"):
        summary[field] = run[field]
    for check in run["query"]["checks"]:
        uid = check["unitId"]
        if uid not in index["byUnit"]:
            raise ValueError(f"{uid} 절차 질문의 원문 S번호 범위 오류")
        summary["checksByUnit"].setdefault(uid, []).append(check["id"])
    if "firstTerminal" in run:
        record("firstTerminal", "COMPLETED", run["firstTerminal"])
    by_id = {w["witnessId"]: w for w in witnesses}
    for item in findings:
        wid = item["witnessId"]
        record(wid, item["kind"], by_id[wid]["steps"], item.get("check"))
    return summary
