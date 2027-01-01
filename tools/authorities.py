"""Audit citations for every rule of a selected translation model."""
import argparse
import hashlib
import json
from pathlib import Path

if __package__:
    from .concepts import fields
    from .source_map import anchors, read_json, read_translation, require, unique, validate
else:
    from concepts import fields
    from source_map import anchors, read_json, read_translation, require, unique, validate


def register(rows):
    require(isinstance(rows, list), "근거 목록 필요")
    for row in rows:
        fields(row, ("id", "kind", "title", "edition", "article", "status", "scope",
                     "facts", "actor", "action", "mode"), ("source", "movedTo"))
        require(row["kind"] in ("법령", "판례", "지침"), "근거 유형 오류")
        require(row["status"] in ("active", "deleted", "moved"), "조항 상태 오류")
        require((row["status"] == "moved") == ("movedTo" in row), "이동 대상 확인")
        require(row["mode"] in ("의무", "금지", "허용", "재량", "추정", "간주", "원칙",
                                "필요", "불가", "권고", "미정"), "양태 오류")
    catalog = unique(rows, "id")
    for row in rows:
        if "movedTo" in row:
            dest = catalog.get(row["movedTo"])
            require(dest and dest["status"] == "active" and dest["kind"] == row["kind"],
                    f"{row['id']} 유효한 최종 이동 대상 필요")
    return catalog


def diagnose(rule, link, entry):
    if not entry:
        return ["UNKNOWN_AUTHORITY"]
    codes = []
    if "source" not in entry:
        codes.append("MISSING_SOURCE")
    if entry["edition"] != link["edition"]:
        codes.append("EDITION_MISMATCH")
    if entry["article"] != link["article"]:
        codes.append("ARTICLE_MISMATCH")
    if entry["status"] != "active":
        codes.append(entry["status"].upper())
    for field in ("scope", "actor", "action"):
        if entry[field] != rule[field]:
            codes.append(field.upper() + "_MISMATCH")
    if entry["mode"] == "미정":
        codes.append("UNRESOLVED_MODE")
    if "direction" in rule:
        # The register cannot establish direction, target or timing.
        return codes + ["CHECK_MODAL_CONTEXT"]
    # Only compare aligned, sourced references. The facts still need human review.
    modes = {entry["mode"], rule["mode"]}
    if not codes and "금지" in modes and modes & {"의무", "허용", "재량"}:
        codes.append("CONFLICT_CANDIDATE")
    elif not codes and len(modes) > 1:
        codes.append("MODE_DIFFERENCE")
    return codes


def review(root, data):
    require(isinstance(data, dict) and data.keys() == {
        "sourceId", "edition", "model", "modelSha256", "mapSha256", "authorities", "links"}, "입력 필드 오류")
    require(isinstance(data["model"], str) and isinstance(data["links"], list), "모델과 인용 목록 필요")
    digest = hashlib.sha256((root / "source-map.jsonl").read_bytes()).hexdigest()
    require(data["mapSha256"] == digest, "원문 지도 해시 불일치")
    units, facts, progress, models = read_translation(root)
    validate(units, facts, progress, models)
    model = models.get(data["model"])
    require(model and data["edition"] == model["edition"]
            and data["sourceId"] == progress["sourceId"], "모델 또는 원문 판본 불일치")
    model_path = root / "models" / (data["model"] + ".egl")
    model_digest = hashlib.sha256(model_path.read_bytes()).hexdigest()
    require(model_digest == data["modelSha256"], "EGL 모델 해시 불일치")
    return inspect_links(data, units, model)


def inspect_links(data, units, model):
    require(isinstance(data["links"], list), "인용 목록 필요")
    catalog = register(data["authorities"])
    rules = unique(model["rules"], "id")
    sources = unique(units, "unitId")
    results, pending, seen = [], [], set()
    for link in data["links"]:
        fields(link, ("ruleId", "authorityId", "edition", "article", "expert"),
               ("reviewer", "note", "concern"))
        rid, aid = link["ruleId"], link["authorityId"]
        require(rid in rules and (rid, aid) not in seen, f"{rid} 규칙 미등록 또는 중복 인용")
        seen.add((rid, aid))
        require(link["expert"] in ("pending", "checked"), "전문가 확인 상태 오류")
        metadata = {"reviewer", "note"} & link.keys()
        if link["expert"] == "checked":
            require(len(metadata) == 2, "검토자와 검토 의견 필요")
        else:
            require(not metadata, "미확인 인용에 확인 기록 불가")
            pending.append([rid, aid])
        codes = diagnose(rules[rid], link, catalog.get(aid))
        if "concern" in link:
            codes.append("LEGALITY_CANDIDATE")
        results.append(dict(link=link, codes=codes))
    linked = {rid for rid, _ in seen}
    missing = sorted(rules.keys() - linked)
    cited = sorted({uid for rule in rules.values() for uid in anchors(rule)})
    return dict(sourceId=data["sourceId"], edition=data["edition"], model=data["model"],
                mapSha256=data["mapSha256"], modelSha256=data["modelSha256"], authorities=catalog, rules=rules,
                anchors={uid: {k: sources[uid][k] for k in ("location", "quote")} for uid in cited},
                results=results, missingCitations=missing, pending=pending,
                status="REVIEW" if missing or pending or any(r["codes"] for r in results) else "CHECKED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("translation", type=Path)
    parser.add_argument("registry", type=Path)
    args = parser.parse_args()
    try:
        report = review(args.translation, read_json(args.registry))
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 3 if report["status"] == "REVIEW" else 0


if __name__ == "__main__":
    raise SystemExit(main())
