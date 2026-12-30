"""P12 change impact and recovery evidence for a freshly integrated P06 checkpoint."""
from collections import defaultdict
import re

if __package__:
    from .egl_parser import NAME
else:
    from egl_parser import NAME


def anchors(line):
    return set(re.findall(r"\bS[0-9]+\b", line.rsplit("|", 1)[-1], re.ASCII))


def identifiers(expr):
    return set(re.findall(NAME, expr)) - {"ALL", "ANY", "NOT"}


def dependencies(entries):
    """Index even incomplete models. Missing terms and anchors have no owner yet."""
    owners = {u["unitId"]: bid for bid, b in entries.items() for u in b["units"]}
    dictionary = defaultdict(set)
    users = defaultdict(set)
    refs = []
    outputs = defaultdict(set)

    def link(bid, kind, uid):
        refs.append(dict(batch=bid, kind=kind, unitId=uid, owner=owners.get(uid)))

    for bid, b in entries.items():
        terms = set(b["facts"]) | set(b["aliases"]) | set(b["aliases"].values())
        for field in ("facts", "aliases"):
            for key, value in b[field].items():
                dictionary[key].add((field, value))
        for uid in b["context"]:
            link(bid, "context", uid)
        for unit in b["units"]:
            for uid in unit.get("refs", []):
                link(bid, unit["unitId"], uid)
        for example in b["examples"]:
            link(bid, "example", example["unitId"])
            terms.update(example["input"])
        for expr in b["constraints"]:
            terms.update(identifiers(expr))
        for rule in b["rules"]:
            for uid in sorted(anchors(rule)):
                link(bid, "rule", uid)
            fields = rule.split("|")
            if len(fields) == 5:
                terms.update(identifiers(fields[1]))
                terms.update(identifiers(fields[2]))
                result = fields[3].split()
                head = fields[0].split()
                if len(head) == 4 and len(result) == 2:
                    outputs[head[2], head[3], result[1]].add(bid)
                if len(result) == 2 and result[0] == "필요":
                    terms.add(result[1])
        for term in terms:
            users[term].add(bid)
    return dictionary, users, refs, outputs


def audit(previous, state):
    entries = state["entries"]
    old = previous["entries"] if previous else {}
    before, prior_users, prior_refs, prior_outputs = dependencies(old)
    after, users, refs, outputs = dependencies(entries)
    changed = {bid for bid in entries if entries[bid] != old.get(bid)}
    terms = sorted(k for k in before.keys() | after.keys() if before[k] != after[k])
    # A reassigned alias can affect users of either canonical term.
    affected = set(terms)
    for term in terms:
        affected.update(value for field, value in before[term] | after[term] if field == "aliases")
    targets = set(changed)
    for term in affected:
        targets.update(prior_users[term] | users[term])
    # A constraint limits every rule. Examples observe the complete output set.
    global_change = any(entries[bid]["constraints"] != old.get(bid, {}).get("constraints", [])
                        for bid in changed)
    global_change = global_change or any(
        identifiers(expr).intersection(affected)
        for snapshot in (old, entries) for b in snapshot.values() for expr in b["constraints"]
    )
    if targets:
        targets.update(bid for bid, b in entries.items() if b["examples"])
    if global_change or state["reopened"]:
        targets.update(row["id"] for row in state["progress"])
    # Traverse both graphs so removing an anchor cannot hide an old dependent.
    dependents = defaultdict(set)
    for ref in prior_refs + refs:
        dependents[ref["owner"]].add(ref["batch"])
    # A change to either side of a conflict also affects the opposite rule.
    for graph in (prior_outputs, outputs):
        for group in graph.values():
            for bid in group:
                dependents[bid].update(group)
    queue = list(targets)
    while queue:
        new = dependents[queue.pop()] - targets
        targets.update(new)
        queue.extend(new)

    targets.intersection_update(row["id"] for row in state["progress"])
    info = state["integration"]
    # Count only linked units in an actual enumeration. A declared dependency
    # alone gives no evidence that a rule was executed.
    linked = {uid for b in entries.values() for line in b["rules"] for uid in anchors(line)}
    checked = {bid for bid, b in entries.items() if state["checkedUnits"]["count"]
               and any(u["unitId"] in linked for u in b["units"])}
    pending = info.get("pendingBatches", [])
    return dict(
        previousIntegrity=previous["integrity"] if previous else None,
        integrity=state["integrity"], sourceSha256=state["plan"]["sourceSha256"],
        dictionaryVersion=state["plan"]["dictionaryVersion"],
        resumedFrom=previous["next"] if previous else None, next=state["next"],
        reopened=state["reopened"], previousOnly=sorted(old.keys() - entries.keys()),
        changedBatches=sorted(changed), changedTerms=terms,
        termUsers={k: sorted(users[k]) for k in sorted(users)},
        sections={row["id"]: row["section"] for row in state["plan"]["batches"]},
        references=[r for r in refs if r["batch"] != r["owner"]],
        globalConstraintChange=global_change, reviewTargets=sorted(targets),
        enumeratedBatches=sorted(checked), withoutEnumeration=sorted(targets - checked),
        pendingBatches=pending, scope=info["scope"], status=info["status"],
        wholeDocument=info["wholeDocument"], problems=info["problems"],
        crossBatchConflicts=info["crossBatchConflicts"], exampleMismatches=info["exampleMismatches"])
