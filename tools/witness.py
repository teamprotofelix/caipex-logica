"""Summarize a complete Boolean witness over an exhaustively checked domain."""


def explain(first, outcomes):
    """Drop a literal only if every admissible completion keeps the same delta.

    A bit records a disagreement with the first assignment. A candidate subset
    must intersect every disagreement mask for a counterexample to the delta.
    """
    names = list(first)
    masks = []
    bad = set()
    for case, preserved in outcomes:
        mask = sum(1 << i for i, key in enumerate(names) if case[key] != first[key])
        masks.append(mask)
        if not preserved:
            bad.add(mask)
    if 0 not in masks or 0 in bad:
        raise ValueError("첫 반례를 재현할 수 없음")
    keep = (1 << len(names)) - 1
    for i in range(len(names)):
        candidate = keep & ~(1 << i)
        if all(mask & candidate for mask in bad):
            keep = candidate
    return {
        "input": {key: first[key] for i, key in enumerate(names) if keep & (1 << i)},
        "allowedCompletions": sum(not (mask & keep) for mask in masks),
        "minimality": "SUBSET_MINIMAL",
    }
