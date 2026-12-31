"""P22 checks on the final effects of IR 2.6, after exception resolution."""
from collections import defaultdict
from itertools import combinations

# A duty requires a direction. The second component records choices that
# must remain available. Exemption removes a duty without banning performance.
MODES = {
    "의무": (True, (True,)),
    "금지": (False, (False,)),
    "허용": (None, (True,)),
    "재량": (None, (True, False)),
    "면제": (None, (False,)),
}
CONTEXT = ("scope", "actor", "action", "target", "time")


def meaning(rule):
    required, choices = MODES[rule["mode"]]
    if rule["direction"] == "부작위":
        required = None if required is None else not required
        choices = tuple(not value for value in choices)
    return required, choices


def incompatible(a, b):
    left, options = meaning(a)
    right, alternatives = meaning(b)
    return ((left is not None and (not left) in alternatives) or
            (right is not None and (not right) in options))


def assess(ir, result):
    groups = defaultdict(list)
    unchecked = []
    for rule in ir["rules"]:
        if result["activation"][rule["id"]] is not True:
            continue
        if rule["mode"] not in MODES:
            unchecked.append(rule["id"])
            continue
        groups[tuple(rule[k] for k in CONTEXT)].append(rule)

    # Any pair involving a rule that might be displaced needs review,
    # including a conflict with a third, otherwise independent rule.
    uncertain_targets = {link["target"] for link in result["unranked"]}

    candidates, deferred = [], []
    for context, rules in sorted(groups.items()):
        for a, b in combinations(sorted(rules, key=lambda r: r["id"]), 2):
            if not incompatible(a, b):
                continue
            x, y = a["id"], b["id"]
            key = "LOG-001 " + "/".join(context) + " " + x + "/" + y
            if x in uncertain_targets or y in uncertain_targets:
                deferred.append(key)
            else:
                candidates.append(key)
    status = "UNKNOWN" if uncertain_targets or None in result["activation"].values() else "CHECKED"
    return dict(modalStatus=status, modalCandidates=candidates, pendingConflicts=deferred,
                uncheckedModes=sorted(unchecked))
