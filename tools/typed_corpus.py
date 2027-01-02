"""Independent typed bundles with canonical, source-bound resumable checkpoints."""
from collections import Counter, defaultdict
from copy import deepcopy
import re

if __package__:
    from . import typed_bundle
    from .compiler.migration import canonical, digest
    from .corpus_validation import reconcile
    from .impact import closure
    from .validate_bundle import ROOT, decode, hashes, require, typed_inputs, typed_snapshot
else:
    import typed_bundle
    from compiler.migration import canonical, digest
    from corpus_validation import reconcile
    from impact import closure
    from validate_bundle import ROOT, decode, hashes, require, typed_inputs, typed_snapshot


def fingerprint(value):
    return digest(canonical(value))


def engine():
    # Invalidate cached analyses across changes to the evaluator or its schemas.
    files = [p for folder, pattern in (("tools", "*.py"), ("schema", "*.json"))
             for p in (ROOT / folder).rglob(pattern) if p != ROOT / "tools/build.py"]
    return fingerprint({p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in files})


def analyze(inputs):
    manifest, data = typed_bundle.generate(inputs)
    ir, run = (decode(data, name) for name in ("ir.json", "run.json"))
    trace = decode(data, "trace.json")
    dictionary = {}
    for i, fact in enumerate(ir["facts"]):
        definition = {k: v for k, v in fact.items() if k not in ("at", "sourceAt", "source", "unitIds")}
        dictionary[fact["name"]] = dict(definition=definition,
                                         unitIds=trace["declarations"][f"/facts/{i}"]["unitIds"])
    scope = {k: run[k] for k in ("status", "classes", "compatible", "reason", "reasons", "complete",
                                "prefixes", "depthReached", "unexercised", "consumed") if k in run}
    scope.update(caseStatus=trace["caseStatus"], mode=trace.get("procedure", {}).get("mode", "MODEL"))
    result = dict(inputs=hashes(inputs), runId=manifest["runId"], irVersion=ir["irVersion"],
                  caseId=trace["caseId"], status=manifest["status"], scope=scope, dictionary=dictionary,
                  diagnostics=decode(data, "diagnostics.json"), witnesses=decode(data, "witnesses.jsonl"))
    if "context-review.json" in data:
        result["context"] = decode(data, "context-review.json")
    return result


def scan(root, plan, spans, links):
    require(isinstance(links, dict) and links.keys() <= spans.keys(), "참조 구간 오류")
    files, owners, sources, terms = {}, {}, {}, defaultdict(list)
    paths = {p.name: p for p in root.iterdir()}
    require(paths.keys() <= spans.keys(), "계획 밖 파일 또는 혼합 입력")
    for bid, span in spans.items():
        refs = links.get(bid, [])
        require(isinstance(refs, list) and all(isinstance(u, str) and re.fullmatch("S[0-9]+", u)
                for u in refs) and len(set(refs)) == len(refs), f"{bid} 외부 참조 오류")
        if bid not in paths:
            continue
        inputs = typed_snapshot(paths[bid])
        meta, units, _ = typed_inputs(inputs)
        require(inputs["model.egl"].decode("utf-8-sig").split()[:2] == ["EGL", "0.2"],
                f"{bid} EGL 0.2 필요")
        require(all(meta[k] == plan[k] for k in ("edition", "interpretationId")), f"{bid} 판본·해석 불일치")
        for uid, row in units.items():
            pages = row["pages"]
            require(uid not in owners and span["start"] <= pages["start"] <= span["end"]
                    and pages["end"] <= plan["pageCount"], f"{bid} {uid} 중복 또는 쪽 오류")
            owners[uid] = bid
        if "context.json" in inputs:
            context = decode(inputs, "context.json")
            require(isinstance(context, dict), "보조 검사 객체 필요")
            concepts = context.get("concepts", {})
            require(isinstance(concepts, dict) and isinstance(concepts.get("concepts", []), list),
                    "개념 사전 오류")
            for item in concepts.get("concepts", []):
                require(isinstance(item, dict) and isinstance(item.get("name"), str), "개념 이름 필요")
                name = item["name"]
                if bid not in terms[name]:
                    terms[name].append(bid)
        for name in meta["types"]:
            if bid not in terms[name]:
                terms[name].append(bid)
        sources[bid] = list(units.values())
        files[bid] = inputs
    return files, owners, sources, terms


def dependencies(links, owners, terms):
    edges = []
    for user, refs in links.items():
        for uid in refs:
            owner = owners.get(uid)
            require(owner != user, f"{uid} 같은 구간 내부 참조")
            if owner:
                edges.append([owner, user, "source", uid])
    # A star in both directions preserves transitive impact without quadratic edges.
    for name, bids in terms.items():
        for bid in bids[1:]:
            edges.extend([[bids[0], bid, "term", name], [bid, bids[0], "term", name]])
    return sorted(edges)


def advance_typed(plan, spans, root, links, inventory=None, previous=None, limit=None, trusted=None):
    require(limit is None or limit > 0, "구간 수는 양수 필요")
    require(trusted is None or previous is not None, "신뢰 해시는 --resume 필요")
    identity = dict(format="typed-corpus-1", plan=plan, inventorySha256=fingerprint(inventory))
    version = engine()
    old, prior_edges, prior_links = {}, [], {}
    reuse = False
    if previous is not None:
        require(isinstance(previous, dict) and all(previous.get(k) == v for k, v in identity.items()),
                "재개 형식·계획·목록 불일치")
        key = fingerprint({k: v for k, v in previous.items() if k != "integrity"})
        require(key == previous.get("integrity") and trusted in (None, key), "진행표 무결성 오류")
        old = previous.get("entries")
        require(isinstance(old, dict) and old.keys() <= spans.keys(), "재개 구간 오류")
        reuse = trusted is not None and previous.get("engine") == version
        if reuse:
            prior_edges, prior_links = previous["edges"], previous["links"]

    files, owners, sources, terms = scan(root, plan, spans, links)
    require(old.keys() <= files.keys(), "재개 입력 구간 누락")
    new = [bid for bid in files if bid not in old][:limit]
    selected = set(old).union(new)
    edges = dependencies(links, owners, terms)
    changed = set(new)
    if reuse:
        changed.update(b for b in old if old[b]["inputs"] != hashes(files[b])
                       or links.get(b, []) != prior_links.get(b, []))
    else:
        changed.update(old)
    affected = closure(changed, prior_edges + edges)
    entries, submitted = {}, {}
    for bid in spans:
        if bid not in selected:
            continue
        entries[bid] = analyze(files[bid]) if bid in affected else old[bid]
        submitted[bid] = dict(status="done", units=[dict(unitId=u["unitId"], **u["pages"],
                              excludedReason=u["excludedReason"]) for u in sources[bid]])
    rows = reconcile(plan, inventory, submitted) if inventory is not None else None
    pending = [b for b in spans if b not in entries]
    excluded = {u["unitId"] for b in entries for u in sources[b] if u["excludedReason"]}
    unresolved = [[b, uid] for b in entries for uid in links.get(b, [])
                  if owners.get(uid) not in entries or uid in excluded]
    dictionary = defaultdict(dict)
    for bid, entry in entries.items():
        for term, item in entry["dictionary"].items():
            dictionary[term][bid] = item
    ambiguous = sorted(k for k, group in dictionary.items()
                       if len({fingerprint(t["definition"]) for t in group.values()}) > 1)
    concepts = defaultdict(list)
    for bid, entry in entries.items():
        terms_in_batch = entry.get("context", {}).get("concepts", {}).get("concepts", {})
        for item in terms_in_batch.values():
            concepts[item["name"]].append(dict(batch=bid, concept=item))
    homonyms = sorted(name for name, items in concepts.items()
                      if len({(x["concept"]["scope"], x["concept"]["definition"]) for x in items}) > 1)
    missing = sum(len(r["missing"]) for r in rows.values()) if rows is not None else None
    partial = [b for b, e in entries.items() if e["status"] != "complete"]
    summary = dict(processed=len(entries), notRun=len(pending), next=pending[0] if pending else None,
                   pending=pending, partial=partial, missingUnits=missing, unresolved=unresolved,
                   units=sum(len(sources[b]) for b in entries),
                   excluded=len(excluded),
                   diagnostics=sum(len(e["diagnostics"]) for e in entries.values()),
                   witnesses=sum(len(e["witnesses"]) for e in entries.values()),
                   ambiguousTerms=ambiguous, homonyms=homonyms, wholeDocument=False, scope="PER_BATCH",
                   scopes=dict(Counter(e["scope"]["status"] for e in entries.values())))
    incomplete = pending or partial or unresolved or ambiguous or homonyms or missing != 0
    summary["status"] = "partial" if incomplete else "complete"
    state = dict(identity, engine=version, links=links, edges=edges, entries=entries, summary=summary,
                 sources={b: sources[b] for b in entries}, dictionary=dict(dictionary), concepts=dict(concepts), coverage=rows)
    state["integrity"] = fingerprint(state)
    return deepcopy(state), dict(summary=summary, integrity=state["integrity"], recomputed=sorted(selected & affected),
                       reused=sorted(selected - affected), reviewTargets=sorted(affected & spans.keys()))
