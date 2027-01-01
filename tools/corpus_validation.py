"""Reconcile a pre-translation unit inventory with the freshly integrated model."""
import re

if __package__:
    from .corpus import anchors
    from .source_map import require
else:
    from corpus import anchors
    from source_map import require


def reconcile(plan, inventory, entries):
    require(isinstance(inventory, dict) and inventory.keys() == {"sourceSha256", "batches"}
            and inventory["sourceSha256"] == plan["sourceSha256"], "목록 원문 해시 불일치")
    batches = inventory["batches"]
    require(isinstance(batches, dict) and batches.keys() == {b["id"] for b in plan["batches"]},
            "목록 구간 불일치")
    seen, spans, rows = set(), [], {}
    for span in plan["batches"]:
        bid = span["id"]
        expected = batches[bid]
        require(isinstance(expected, dict) and expected, f"{bid} 원문 목록 필요")
        for uid, pages in expected.items():
            require(re.fullmatch(r"S[0-9]+", uid) and uid not in seen, f"{uid} 목록 ID 오류 또는 중복")
            require(isinstance(pages, list) and len(pages) == 2 and all(type(n) is int for n in pages)
                    and span["start"] <= pages[0] <= span["end"]
                    and pages[0] <= pages[1] <= plan["pageCount"], f"{uid} 목록 쪽 오류")
            spans.append(pages)
            seen.add(uid)
        batch = entries.get(bid, {})
        units = {u["unitId"]: u for u in batch.get("units", [])}
        for uid, unit in units.items():
            require(expected.get(uid) == [unit["start"], unit["end"]], f"{uid} 목록 귀속 또는 쪽 불일치")
        unreadable = set(batch.get("unreadable", []))
        require(batch.get("status") != "blocked" or unreadable, f"{bid} 판독 보류 ID 필요")
        excluded = {u for u in units if units[u].get("excludedReason")} - unreadable
        rows[bid] = dict(section=span["section"], pages=[span["start"], span["end"]],
                         submitted=batch.get("status", "pending"), reason=batch.get("reason"),
                         expected=len(expected), missing=sorted(expected.keys() - units.keys()),
                         unreadable=sorted(unreadable), excluded=sorted(excluded))
    end = 0
    for first, last in sorted(spans):
        require(first <= end + 1, f"원문 목록 {end+1}쪽 누락")
        end = max(end, last)
    require(end == plan["pageCount"], "원문 목록 마지막 쪽 누락")
    return rows


def coverage(state, inventory, rows, dataset, limit):
    info = state["integration"]
    entries = state["entries"]
    linked = {uid for b in entries.values() for rule in b["rules"] for uid in anchors(rule)}
    enumerated = info.get("verification", {}).get("status") == "ENUMERATED"
    limited = "verification" in info and len({f for b in entries.values() for f in b["facts"]}) > limit
    for bid, row in rows.items():
        expected = set(inventory["batches"][bid])
        submitted = expected.difference(row["missing"])
        checked = submitted & linked if enumerated else set()
        row["status"] = "partial" if row["missing"] and row["submitted"] == "done" else row["submitted"]
        row["checked"] = sorted(checked)
        row["limited"] = sorted(submitted & linked) if limited else []
        row["notRun"] = sorted(expected.difference(checked, row["excluded"]))
        row["counts"] = {k: len(row[k]) for k in
                         ("missing", "unreadable", "excluded", "checked", "limited", "notRun")}
    totals = {k: sum(r["counts"][k] for r in rows.values()) for k in next(iter(rows.values()))["counts"]}
    totals["expected"] = sum(r["expected"] for r in rows.values())
    return dict(dataset=dataset, sourceSha256=state["plan"]["sourceSha256"],
                inventorySha256=state["inventorySha256"], integrity=state["integrity"],
                edition=state["plan"]["edition"], interpretationId=state["plan"]["interpretationId"],
                factLimit=limit, wholeDocument=info["wholeDocument"], problems=info["problems"],
                next=state["next"], totals=totals, batches=rows,
                crossBatchConflicts=info["crossBatchConflicts"], exampleMismatches=info["exampleMismatches"])
