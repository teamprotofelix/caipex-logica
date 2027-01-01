"""Review scoped term definitions against one edition of a translation."""
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path

if __package__:
    from .source_map import read_json, read_translation, require, unique, validate
else:
    from source_map import read_json, read_translation, require, unique, validate


def fields(row, required, optional=()):
    require(isinstance(row, dict) and set(required) <= row.keys() <= set(required) | set(optional),
            f"필드 확인 {required}")
    for key, value in row.items():
        require(isinstance(value, str) and value and value == value.strip(), f"문자열 확인 {key}")


def paths(graph, start):
    """One shortest relation chain per reachable concept."""
    parent = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for target, rid in graph[node]:
            if target not in parent:
                parent[target] = node, rid
                queue.append(target)
    return parent


def chain(parent, end):
    ids = []
    while parent[end]:
        end, rid = parent[end]
        ids.append(rid)
    return ids[::-1]


def inspect_graph(terms, relations):
    definitions, supers = defaultdict(list), defaultdict(list)
    exclusions, pending = [], []
    for rid, row in relations.items():
        a, b, kind = row["from"], row["to"], row["kind"]
        require(a in terms and b in terms and terms[a]["scope"] == terms[b]["scope"],
                f"{rid} 미등록 개념 또는 범위 혼합")
        if kind == "candidate":
            pending.append(rid)
        elif kind == "equivalent":
            for graph in (definitions, supers):
                graph[a].append((b, rid))
                graph[b].append((a, rid))
        elif kind == "depends":
            definitions[a].append((b, rid))
        elif kind == "subset":
            supers[a].append((b, rid))
        elif kind == "disjoint":
            exclusions.append((a, b, rid))
        else:
            raise ValueError(f"{rid} 관계 유형 오류")

    findings = []
    for node in terms:
        # Only an actual definition edge can start a circular definition.
        deps = [(b, r) for b, r in definitions[node] if relations[r]["kind"] == "depends"]
        for target, rid in deps:
            back = paths(definitions, target)
            if node in back:
                findings.append(dict(code="DEFINITION_CYCLE", concept=node,
                                     path=[rid] + chain(back, node)))
                break
        if exclusions:
            reachable = paths(supers, node)
            for a, b, rid in exclusions:
                if a in reachable and b in reachable:
                    findings.append(dict(code="EMPTY_CONCEPT", concept=node, disjoint=rid,
                                         left=chain(reachable, a), right=chain(reachable, b)))
    return findings, pending


def review(root, data):
    require(isinstance(data, dict) and data.keys() == {
        "sourceId", "edition", "mapSha256", "concepts", "relations"},
            "개념 사전 필드 오류")
    digest = hashlib.sha256((root / "source-map.jsonl").read_bytes()).hexdigest()
    require(data["mapSha256"] == digest, "원문 지도 해시 불일치")
    units, facts, progress, models = read_translation(root)
    validate(units, facts, progress, models)
    edition = data["edition"]
    require(data["sourceId"] == progress["sourceId"] and models and
            all(m["edition"] == edition for m in models.values()), "판본 불일치")
    return inspect_terms(data, units, facts)


def inspect_terms(data, units, facts):
    """Use either a verified translation dictionary or typed IR facts."""
    sources = unique(units, "unitId")
    dictionary = unique(facts, "factId")
    names = defaultdict(list)
    anchors = {}
    require(isinstance(data["concepts"], list) and data["concepts"]
            and isinstance(data["relations"], list), "개념 및 관계 배열 필요")
    for item in data["concepts"]:
        fields(item, ("id", "name", "scope", "definition", "unitId"), ("factId",))
        names[item["name"]].append(item["id"])
        if "factId" in item:
            fact = dictionary.get(item["factId"])
            require(fact and item["unitId"] in fact["unitIds"] and
                    all(item[k] == fact[k] for k in ("name", "definition")), f"{item['id']} 사실 근거 불일치")
    for row in data["relations"]:
        required = ["id", "kind", "from", "to", "unitId"]
        if isinstance(row, dict) and row.get("kind") == "equivalent":
            required.append("approvedBy")
        fields(row, required)
    terms = unique(data["concepts"], "id")
    relations = unique(data["relations"], "id")
    for row in [*terms.values(), *relations.values()]:
        uid = row["unitId"]
        require(uid in sources, f"원문 근거 없음 {uid}")
        anchors[uid] = {k: sources[uid][k] for k in ("pages", "section", "location", "quote")}
    findings, pending = inspect_graph(terms, relations)
    homonyms = {k: v for k, v in names.items() if len(v) > 1}
    return dict(sourceId=data["sourceId"], edition=data["edition"], mapSha256=data["mapSha256"], concepts=terms, relations=relations,
                anchors=anchors, homonyms=homonyms, pending=pending, findings=findings,
                status="REVIEW" if findings or pending or homonyms else "CHECKED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("translation", type=Path)
    parser.add_argument("dictionary", type=Path)
    args = parser.parse_args()
    try:
        result = review(args.translation, read_json(args.dictionary))
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 3 if result["status"] == "REVIEW" else 0


if __name__ == "__main__":
    raise SystemExit(main())
