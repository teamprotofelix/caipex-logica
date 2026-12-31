"""Compare two chapter-marked EGL sources. Never trust saved verification data."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

if __package__:
    from .compiler.migration import digest
    from .compiler.reference import check_typed, evaluate, conflicts
    from .compiler.semantic import compile_source
    from .egl_parser import NAME
else:
    from compiler.migration import digest
    from compiler.reference import check_typed, evaluate, conflicts
    from compiler.semantic import compile_source
    from egl_parser import NAME


def sections(text):
    blocks, owners, aliases = {}, {}, {}
    current = None
    for i, line in enumerate(text.splitlines(), 1):
        words = line.split()
        if words[:2] == ["#", "구간"]:
            if len(words) != 3 or not re.fullmatch(NAME, words[2]) or words[2] in blocks:
                raise ValueError(f"{i}행 구간 ID 오류 또는 중복")
            current = words[2]
            blocks[current] = []
        elif words[:2] == ["#", "별칭"]:
            if (not current or len(words) != 4 or words[2] in aliases
                    or not all(re.fullmatch(NAME, k) for k in words[2:])):
                raise ValueError(f"{i}행 별칭 선언 오류 또는 중복")
            aliases[words[2]] = (current, words[3])
        if current:
            owners[i] = current
            blocks[current].append(line)
        elif words and words[0] != "EGL" and not line.lstrip().startswith("#"):
            raise ValueError(f"{i}행 선언 앞에 # 구간 ID 필요")
    if not blocks:
        raise ValueError("# 구간 ID 필요")
    return blocks, owners, aliases


def target(rule):
    return "/".join(rule[k] for k in ("scope", "actor", "action"))


def graph(ir, owners, aliases, ir_constraint_lines):
    edges = set()
    def owner(item):
        return owners[item["at"]["line"]]

    def link(a, b, kind, name, both=False):
        if a != b:
            edges.add((a, b, kind, name))
            if both:
                edges.add((b, a, kind, name))

    anchors = {}
    def source(item):
        bid = owner(item)
        for uid in item.get("unitIds", []):
            link(anchors.setdefault(uid, bid), bid, "source", uid, True)

    facts = {f["name"]: owner(f) for f in ir["facts"]}
    unresolved = []
    for alias, (section, key) in aliases.items():
        if alias in facts or key not in facts:
            unresolved.append(alias)
        else:
            link(section, facts[key], "alias", alias + " → " + key, True)

    def read(index, consumer, kind):
        node = ir["nodes"][index]
        if "fact" in node:
            fact = ir["facts"][node["fact"]]
            link(owner(fact), consumer, kind, fact["name"])
        for c in node.get("clauses", []):
            link(owner(c), consumer, "derived", node["name"])
        for child in node.get("args", []):
            read(child, consumer, kind)

    for item in ir.get("acts", []):
        source(item)
    for n in ir["nodes"]:
        for c in n.get("clauses", []):
            source(c)
            link(owner(n), owner(c), "conclusion", n["name"], True)
            read(c["when"], owner(c), "premise")
    # A derived name can point to an earlier node. Use the declaration line.
    for line, index in ir_constraint_lines.items():
        bid = owners[line]
        read(index, bid, "constraint")
        for section in set(owners.values()):
            link(bid, section, "domain", "제약")
    rules, groups = {}, {}
    for r in ir["rules"]:
        bid = rules[r["id"]] = owner(r)
        source(r)
        if r["mode"] == "필요" and r["action"] in facts:
            link(facts[r["action"]], bid, "required", r["action"])
        read(r["when"], bid, "condition")
        if r["unless"] is not None:
            read(r["unless"], bid, "unless")
        link(groups.setdefault(target(r), bid), bid, "output", target(r), True)
    for edge in ir.get("exceptions", []):
        source(edge)
        for rid in (edge["target"], edge["rule"]):
            link(owner(edge), rules[rid], edge["kind"], rid, True)
    return edges, rules, unresolved


def snapshot(data, parsed=None):
    text = data.decode("utf-8-sig")
    blocks, owners, aliases = parsed or sections(text)
    ir = compile_source(text)
    lines = text.splitlines()
    constraints = [i for i in owners if lines[i-1].split()[:1] == ["제약"]]
    edges, rules, unresolved = graph(ir, owners, aliases, dict(zip(constraints, ir["constraints"], strict=True)))
    return dict(blocks=blocks, ir=ir, edges=edges, rules=rules, unresolved=unresolved,
                constraints=[lines[i-1] for i in constraints],
                sources={r["id"]: lines[r["at"]["line"]-1] for r in ir["rules"]})


def closure(changed, edges):
    users = defaultdict(set)
    for a, b, _, _ in edges:
        users[a].add(b)
    seen = set(changed)
    queue = list(changed)
    while queue:
        for user in users[queue.pop()] - seen:
            seen.add(user)
            queue.append(user)
    return seen


def fallback(old, new):
    for model in (old, new):
        if model["unresolved"]:
            return "별칭 확인 필요"
        if model["ir"]["irVersion"] != "2":
            return "확장 IR 전체 검사"
    if old["ir"]["languageVersion"] != new["ir"]["languageVersion"]:
        return "언어 버전 변경"
    if old["constraints"] != new["constraints"]:
        return "배경 제약 변경"
    if [f["name"] for f in old["ir"]["facts"]] != [f["name"] for f in new["ir"]["facts"]]:
        return "입력 영역 또는 순서 변경"
    return None


def incremental(old, new, affected, baseline):
    # Keep all facts and constraints. Only skip unchanged, disconnected outputs.
    ir = new["ir"]
    keep = set()
    for rid, bid in new["rules"].items():
        if (bid not in affected and old["rules"].get(rid) == bid
                and old["sources"][rid] == new["sources"][rid]):
            keep.add(rid)
    if not keep:
        return None
    selected = [r for r in ir["rules"] if r["id"] not in keep]
    kept_keys = {"LOG-001 " + target(r) for r in ir["rules"] if r["id"] in keep}
    if any("LOG-001 " + target(r) in kept_keys for r in selected):
        return None
    result = check_typed(dict(ir, rules=selected))
    if result["status"] != "ENUMERATED":
        return None
    for key, case in baseline["firstWitness"].items():
        if key in kept_keys:
            result["firstWitness"][key] = case
    dead = set(result["unreachable"]) | (set(baseline["unreachable"]) & keep)
    result["unreachable"] = [r["id"] for r in ir["rules"] if r["id"] in dead]
    return result, sorted(keep)


def compare(before, after, force=False):
    report = dict(beforeSha256=digest(before), afterSha256=digest(after))
    old = snapshot(before)
    a = old["blocks"]
    parsed = sections(after.decode("utf-8-sig"))
    b = parsed[0]
    changed = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
    report.update(changed=sorted(changed), removed=sorted(a.keys()-b.keys()))
    try:
        new = snapshot(after, parsed)
    except ValueError as error:
        return dict(report, mode="FULL", status="NOT_RUN", reason=str(error),
                    affected=sorted(closure(changed, old["edges"])), reviewTargets=sorted(b),
                    verification=None, checkedRules=[], reusedRules=[], replayed=[])
    edges = old["edges"] | new["edges"]
    affected = closure(changed, edges)
    ir = new["ir"]
    reason = "요청한 전체 검사" if force else fallback(old, new)
    partial = None
    if not reason:
        baseline = check_typed(old["ir"])
        if baseline["status"] == "ENUMERATED":
            partial = incremental(old, new, affected, baseline)
        if partial is None:
            reason = "재사용 가능한 독립 결과 없음"
    result, reused = partial or (check_typed(ir), [])
    replayed = []
    for bucket in ("firstWitness", "unresolvedWitness"):
        for key, case in result.get(bucket, {}).items():
            event = evaluate(ir, case)
            if key not in conflicts(ir, event) + event.get("pendingConflicts", []):
                raise ValueError(f"반례 재생 실패 {key}")
            replayed.append(key)
    checked = new["rules"].keys() - set(reused) if result["status"] == "ENUMERATED" else set()
    return dict(report, mode="FULL" if reason else "SCOPED", reason=reason,
                status="UNKNOWN" if new["unresolved"] else result["status"],
                affected=sorted(affected), reviewTargets=sorted(b if reason else affected & b.keys()),
                unresolvedAliases=new["unresolved"], reusedRules=reused,
                checkedRules=sorted(checked),
                edges=[dict(provider=x, consumer=y, kind=k, name=n,
                            before=edge in old["edges"], after=edge in new["edges"])
                       for edge in sorted(edges) for x, y, k, n in [edge]],
                verification=result, replayed=sorted(replayed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    try:
        result = compare(args.before.read_bytes(), args.after.read_bytes(), args.full)
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "ENUMERATED" else 3


if __name__ == "__main__":
    sys.exit(main())
