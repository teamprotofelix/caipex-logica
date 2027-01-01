"""Compare an independently recorded inventory with a schema-checked translation."""
from collections import Counter, defaultdict
import re


def anchors(rule):
    return set(re.findall(r"\bS[0-9]+\b", rule["source"], re.ASCII))


def uncovered_pages(progress, rows):
    # Compare interval unions without expanding potentially very large page ranges.
    planned = sorted((r["pages"]["start"], r["pages"]["end"]) for r in rows)
    spans = sorted((s["start"], s["end"]) for status in ("done", "partial", "pending", "blocked")
                   for s in progress[status])
    gaps = []
    i = 0
    for start, end in spans:
        cursor = start
        while i < len(planned) and planned[i][0] <= end:
            left, right = planned[i]
            if cursor < left:
                gaps.append([cursor, left - 1])
            cursor = max(cursor, right + 1)
            if right > end:
                break
            i += 1
        if cursor <= end:
            gaps.append([cursor, end])
    return gaps


def audit(units, progress, models):
    if "inventory" not in progress:
        return {"status": "NOT_RUN", "reason": "변환 전 원문 목록 없음"}
    rows = progress["inventory"]
    expected = {r["unitId"]: r for r in rows}
    mapped = {u["unitId"]: u for u in units}
    ids = set(expected)
    gaps = uncovered_pages(progress, rows)
    missing = sorted(ids - mapped.keys())
    extra = sorted((mapped.keys() | progress["units"].keys()) - ids)
    duplicates = {kind: sorted(uid for uid, n in Counter(r["unitId"] for r in items).items() if n > 1)
                  for kind, items in (("inventory", rows), ("sourceMap", units))}
    positions = defaultdict(list)
    problems = defaultdict(list)
    held = {}
    parents = {}
    for uid, row in expected.items():
        page = row["pages"]
        cell = row.get("cell", {})
        key = (page["start"], page["end"], cell.get("table"), cell.get("row"),
               cell.get("column"), None if cell else row["location"])
        positions[key].append(uid)
        if page["start"] > page["end"]:
            problems[uid].append("쪽 역전")
        if row["kind"] in ("판단표", "표행", "표셀") and not cell:
            problems[uid].append("표 좌표 없음")
        if "parentId" in row:
            parents[uid] = row["parentId"]
            if parents[uid] not in ids or parents[uid] not in mapped:
                problems[uid].append("상위 원문 누락")
        elif row["kind"] in ("단서", "각주", "예외", "재예외"):
            problems[uid].append("귀속 단위 없음")
        state = progress["units"].get(uid)
        if "holdReason" in row:
            held[uid] = row["holdReason"]
            if state == "done":
                problems[uid].append("보류와 완료 동시 표시")
        elif state != "done":
            problems[uid].append("진행 상태 또는 보류 사유 누락")
        if uid not in mapped:
            continue
        unit = mapped[uid]
        for field in ("pages", "printed", "location", "kind"):
            if row[field] != unit[field]:
                problems[uid].append(field + " 불일치")
        if bool(unit["ruleIds"]) == bool(unit["excludedReason"]):
            problems[uid].append("규칙 또는 제외 사유 필요")
    duplicates["position"] = sorted(u for group in positions.values() if len(group) > 1 for u in group)

    # Walk each parent chain once, including disconnected cycles.
    visited = set()
    for uid in parents:
        path = {}
        while uid in parents and uid not in visited:
            if uid in path:
                for key in list(path)[path[uid]:]:
                    problems[key].append("귀속 순환")
                break
            path[uid] = len(path)
            uid = parents[uid]
        visited.update(path)

    claims = defaultdict(set)
    for u in units:
        for rid in u["ruleIds"]:
            claims[rid].add(u["unitId"])
    trace = {}
    orphan = set()
    for model, ir in sorted(models.items()):
        for rule in ir["rules"]:
            rid = rule["id"]
            refs = anchors(rule)
            if rid in trace or not refs or refs != claims[rid] or not refs <= ids & mapped.keys():
                orphan.add(rid)
            trace[rid] = {"model": model, "unitIds": sorted(refs)}
    orphan.update(claims.keys() - trace.keys())
    invalid = set(missing) | set(problems) | set(held)
    for group in duplicates.values():
        invalid.update(group)
    for rid in orphan:
        invalid.update(claims[rid])
        if rid in trace:
            invalid.update(trace[rid]["unitIds"])
    children = defaultdict(list)
    for child, parent in parents.items():
        children[parent].append(child)
    queue = list(invalid)
    while queue:
        for child in children[queue.pop()]:
            if child not in invalid:
                invalid.add(child)
                problems[child].append("상위 원문 미확인")
                queue.append(child)
    eligible = ids - invalid
    linked = sorted(uid for uid in eligible if mapped[uid]["ruleIds"])
    excluded = sorted(uid for uid in eligible if not mapped[uid]["ruleIds"])
    total = len(ids)
    partial = (gaps or invalid or extra or orphan or not linked or
               any(progress[k] for k in ("partial", "pending", "blocked", "unresolved", "next")))
    return dict(status="partial" if partial else "complete", total=total,
                formalized=linked, excluded=excluded, formalizedRate=len(linked)/total,
                excludedRate=len(excluded)/total, missing=missing, unexpected=extra,
                duplicates=duplicates, orphanRules=sorted(orphan), problems=dict(problems),
                held=held, uncoveredPages=gaps, rules=trace, inventory=rows, semanticReview="NOT_RUN")


def excerpt_pages(request, page_count):
    """Check a declared mapping against independently requested inclusive ranges."""
    pages = []
    last = 0
    for span in request["ranges"]:
        start, end = span["start"], span["end"]
        if type(start) is not int or type(end) is not int:
            raise ValueError("물리 쪽 정수 필요")
        if not last < start <= end <= page_count:
            raise ValueError("발췌 범위 중복·역순 또는 원본 범위 초과")
        if end - start + 1 > len(request["pages"]) - len(pages):
            raise ValueError("발췌 대응 누락")
        pages.extend(range(start, end + 1))
        last = end
    if any(type(row["original"]) is not int for row in request["pages"]):
        raise ValueError("대응 쪽 정수 필요")
    if pages != [row["original"] for row in request["pages"]]:
        raise ValueError("발췌 대응 누락·중복·역순 또는 다른 물리 쪽")
    return pages
