"""LOGICA v0.2 review, validate, replay and pack. Accept only prepared translation files."""
import argparse
import json
from pathlib import Path
import re
import sys
import uuid

if __package__:
    from . import model_bundle, evidence, typed_bundle
    from .compiler.migration import convert, canonical, compile_source, locations as location_index
    from .source_audit import audit
    from .report import render
    from .review import analyze, VERSION, MODERN, legacy_version
    from .validate_bundle import (ROOT, checked_path, snapshot, typed_snapshot, inputs, validate, pack,
                                  encode, decode, hashes, require, validate_manifest)
else:
    import model_bundle, evidence, typed_bundle
    from compiler.migration import convert, canonical, compile_source, locations as location_index
    from source_audit import audit
    from report import render
    from review import analyze, VERSION, MODERN, legacy_version
    from validate_bundle import (ROOT, checked_path, snapshot, typed_snapshot, inputs, validate, pack,
                                 encode, decode, hashes, require, validate_manifest)


def revision():
    """Best effort for local Git checkouts, without starting a subprocess."""
    git = ROOT / ".git"
    try:
        head = (git / "HEAD").read_text().strip()
        if head.startswith("ref: refs/heads/") and ".." not in head:
            head = (git / head[5:]).read_text().strip()
        if re.fullmatch(r"[a-f0-9]{40}([a-f0-9]{24})?", head):
            return head
    except OSError:
        pass
    return None


def metadata(files, source, models):
    progress = source["progress"]
    spans = [p for key in ("done", "partial", "blocked", "pending") for p in progress[key]]
    first, last = min(p["start"] for p in spans), max(p["end"] for p in spans)
    info = decode(files, "source.json") if "source.json" in files else {}
    require(isinstance(info, dict) and info.keys() <=
            {"originalName", "sha256", "hashReason", "revised", "effective", "pageCount", "requested"},
            "source.json 필드 오류")
    commit = revision()
    manifest = dict(formatVersion="0.2", runId=uuid.uuid4().hex, sourceId=progress["sourceId"],
                    originalName=progress["sourceId"], sha256=None, hashReason="원본 파일 미제공",
                    edition=next(iter(models.values()))["edition"], revised=None, effective=None,
                    pageCount=last, requested=dict(start=first, end=last), toolVersion=VERSION,
                    commit=commit, irOrigin="parser", missing={})
    if next(iter(models.values()))["version"] == "0.2":
        manifest.update(formatVersion="0.3", toolVersion=MODERN)
    manifest.update(info)
    if info.get("sha256") and "hashReason" not in info:
        manifest["hashReason"] = None
    if not commit:
        manifest["commitReason"] = "로컬 커밋 확인 불가"
    validate_manifest(dict(manifest, status="partial", files={}), progress)
    return manifest


def generate(files, source, models, manifest):
    result, details, status = analyze(source, models, manifest["runId"], manifest["toolVersion"])
    output = {k: v for k, v in files.items() if k != "source.json"}
    locations = {}
    for key, model in models.items():
        if model["version"] == "0.2":
            raw = files[f"models/{key}.egl"]
            ir = compile_source(raw.decode("utf-8-sig"))
            locations[key] = location_index(ir, raw)
            output[f"ir/{key}.json"] = canonical(ir)
        else:
            output[f"ir/{key}.json"] = encode(model)
    if locations:
        output["locations.json"] = encode(locations)
    for key, value in result.items():
        is_lines = key == "witnesses"
        output[key + (".jsonl" if is_lines else ".json")] = encode(value, is_lines)
    manifest = dict(manifest, status=status)
    coverage = audit(source["sourceMap"], source["progress"], models)
    output["report.md"] = render(manifest, source, result, details, output, coverage, models).encode("utf-8")
    if locations:
        lines = ["", "## EGL 0.2 원문 위치", ""]
        for key, index in locations.items():
            lines.append(f"- models/{key}.egl · IR SHA-256 {index['irSha256']}")
            for entry in index["entries"]:
                if "id" in entry:
                    at = entry["at"]
                    lines.append(f"  - {entry['id']} · {at['line']}행 {at['column']}열 · " +
                                 " ".join(entry["unitIds"]))
        output["report.md"] += ("\n".join(lines)+"\n").encode()
    if manifest.get("evidenceVersion") == evidence.VERSION:
        evidence.attach(output, evidence.folder(source, models, result, details))
    manifest["files"] = hashes(output)
    output["manifest.json"] = encode(manifest)
    return output


def write_tree(out, output):
    out.mkdir(mode=0o700, parents=True)
    for name, content in output.items():
        file = out / name
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("xb") as stream:
            stream.write(content)


def migrate(root, out):
    require(not out.exists() and not out.is_relative_to(root), "입력 밖의 새 경로 필요")
    if root.is_file():
        require(root.suffix == out.suffix == ".egl", "입출력 파일은 .egl 필요")
        converted, result = convert(model_bundle.regular(root))
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("xb") as stream:
            stream.write(converted)
        return {str(root): result}
    files = snapshot(root)
    _, models = inputs(files)
    results = {}
    for key in models:
        path = f"models/{key}.egl"
        try:
            files[path], results[path] = convert(files[path])
        except ValueError as error:
            raise ValueError(f"{path} {error}") from error
    inputs(files)
    write_tree(out, files)
    return results


def review_files(files, source, models, manifest):
    """Review a single input snapshot shared with the source audit."""
    output = generate(files, source, models, manifest)
    checked, _, _ = validate(output)
    return checked, output


def review(root, out, case=None, with_evidence=False, delivery=False, candidate=None):
    require(candidate is None or delivery, "--candidate에는 --delivery 필요")
    require(not delivery or (root / "typed.json").is_file(), "--delivery는 0.4 전용")
    require(not out.exists() and not out.is_relative_to(root), "새 출력 폴더를 입력 밖에 지정하세요")
    if root.is_file():
        require(root.suffix == ".egl", "단일 모델은 .egl 필요")
        checked, output = model_bundle.generate(model_bundle.regular(root),
                                                model_bundle.regular(case) if case else None, with_evidence)
    elif (root / "typed.json").is_file():
        require(case is None, "0.4 사건은 폴더의 case.json 사용")
        checked, output = typed_bundle.generate(typed_snapshot(root), with_evidence, delivery,
                                                model_bundle.regular(candidate) if candidate else None)
    else:
        require(case is None, "--case는 단일 모델 전용")
        files = snapshot(root)
        source, models = inputs(files)
        manifest = metadata(files, source, models)
        if with_evidence:
            manifest["evidenceVersion"] = evidence.VERSION
        checked, output = review_files(files, source, models, manifest)
    write_tree(out, output)
    return checked


def verify(root, replay, trusted=None):
    if (root / "typed.json").is_file():
        return typed_bundle.verify(root, trusted)
    require(trusted is None, "--trusted는 0.4 전용")
    if (root / "model.egl").is_file():
        return model_bundle.verify(root)
    data = snapshot(root, bundle=True)
    manifest, source, models = validate(data)
    if replay or "evidence.json" in data:
        require(manifest["toolVersion"] in (VERSION, MODERN, legacy_version(source)), "도구 버전 불일치")
        expected = generate(data, source, models, manifest)
        if "evidence.json" in data:
            require(expected["evidence.json"] == data["evidence.json"], "반례 근거 재생 불일치")
        for key in ("run.json", "diagnostics.json", "witnesses.jsonl", "report.md", "manifest.json"):
            require(expected[key] == data[key], f"재생 불일치 {key}")
    return manifest, data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    for name in ("review", "validate", "replay", "pack", "migrate"):
        sub = commands.add_parser(name)
        sub.add_argument("--input" if name in ("review", "migrate") else "--bundle", required=True)
        if name in ("validate", "replay", "pack"):
            sub.add_argument("--trusted", help="0.4 원본 입력 폴더 대조")
        if name == "review":
            sub.add_argument("--delivery", action="store_true", help="0.4 통합 진단보고서")
            sub.add_argument("--candidate", help="재검사할 가상 수정 EGL")
            sub.add_argument("--evidence", action="store_true", help="반례 축소와 근거 추적")
            sub.add_argument("--case", help="JSON facts for a single EGL 0.2 model")
        if name in ("review", "pack", "migrate"):
            sub.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "migrate":
            results = migrate(checked_path(args.input), checked_path(args.out))
            print(json.dumps(dict(command="migrate", status="MATCH", models=results), ensure_ascii=False))
            return 0
        if args.cmd == "review":
            manifest = review(checked_path(args.input), checked_path(args.out),
                              checked_path(args.case) if args.case else None, args.evidence, args.delivery,
                              checked_path(args.candidate) if args.candidate else None)
        else:
            root = checked_path(args.bundle)
            manifest, data = verify(root, args.cmd != "validate",
                                    checked_path(args.trusted) if args.trusted else None)
            if args.cmd == "pack":
                out = checked_path(args.out)
                require(not out.is_relative_to(root), "ZIP은 묶음 밖에 저장하세요")
                if args.trusted:
                    require(not out.is_relative_to(checked_path(args.trusted)), "ZIP은 원본 밖에 저장하세요")
                pack(data, out)
        print(json.dumps(dict(command=args.cmd, status=manifest["status"], runId=manifest["runId"])))
        return 0 if manifest["status"] == "complete" else 3
    except (ValueError, OSError, RecursionError) as error:
        print(json.dumps(dict(command=args.cmd, status="FAILED", reason=str(error)),
                         ensure_ascii=False), file=sys.stderr)
        return 2
    except Exception as error:
        print(json.dumps(dict(command=args.cmd, status="INTERNAL_ERROR", reason=str(error)),
                         ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
