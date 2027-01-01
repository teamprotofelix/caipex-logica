"""Run a prepared excerpt or recheck an archived bundle against trusted inputs."""
import argparse
from hashlib import sha256
import json
import os
import re
import sys

if __package__:
    from . import logica
    from .validate_bundle import ROOT, checked_path, decode, encode, inputs, require, snapshot
else:
    import logica
    from validate_bundle import ROOT, checked_path, decode, encode, inputs, require, snapshot


def digest(data):
    return {k: sha256(v).hexdigest() for k, v in sorted(data.items())}


def tool_commit():
    kit = ROOT / "KIT.json"
    if kit.is_file():
        return json.loads(kit.read_bytes())["commit"]
    commit = logica.revision() or os.environ.get("GITHUB_SHA", "")
    return commit if re.fullmatch(r"[a-f0-9]{40}([a-f0-9]{24})?", commit) else None


def run(root, out, archive=None):
    bundle = archive or out / "bundle"
    require(not out.is_relative_to(root) and not (archive and out.is_relative_to(archive)),
            "입력 밖에 새 출력 경로 필요")
    out.mkdir(mode=0o700, parents=True)
    stages = {name: dict(ran=False, exitCode=None, reason="선행 단계 미완료")
              for name in ("source", "review", "validate", "replay", "pack")}
    record = dict(input=str(root), bundle=str(bundle), stages=stages, zip=None)
    stage = stages["source"]

    def start(name, data):
        nonlocal stage
        stage = stages[name]
        stage.update(ran=True, inputs=digest(data), reason=None)

    def finish(data, reason=None):
        stage.update(outputs=digest(data), exitCode=3 if reason else 0, reason=reason)

    try:
        start("source", {})
        record["toolCommit"] = tool_commit()
        require(not root.is_file(), "PDF 등 원문은 판독·EGL 번역 후 번역 폴더로 입력하세요")
        files = snapshot(root)
        stage["inputs"] = digest(files)
        # inputs compiles the models and calls source_map.validate.
        source, models = inputs(files)
        progress = source["progress"]
        coverage = logica.audit(source["sourceMap"], progress, models)
        meta = logica.metadata(files, source, models)
        if record["toolCommit"]:
            meta["commit"] = record["toolCommit"]
            meta.pop("commitReason", None)
        record.update(originalSha256=meta["sha256"], hashReason=meta["hashReason"],
                      inventory=coverage["status"], unresolved=progress["unresolved"],
                      expectedCases={q["questionId"]: len(q.get("expectedCases", []))
                                     for q in source["checks"]})
        audit = {"inventory.json": encode(coverage)}
        (out / "inventory.json").write_bytes(audit["inventory.json"])
        hold = None
        if coverage["status"] != "complete":
            hold = coverage.get("reason", "원문 대장·보류 항목 확인")
            record["held"] = coverage.get("held", {})
        finish(audit, hold)

        start("review", files)
        if archive:
            # Only reuse run identity and historical revision for bytewise comparison.
            saved = snapshot(archive, bundle=True)
            old = decode(saved, "manifest.json")
            require(isinstance(old, dict) and "runId" in old and "commit" in old, "실행 정보 누락")
            meta.update(runId=old["runId"], commit=old["commit"])
            meta.pop("commitReason", None)
            if "commitReason" in old:
                meta["commitReason"] = old["commitReason"]
        meta["evidenceVersion"] = logica.evidence.VERSION
        manifest, data = logica.review_files(files, source, models, meta)
        if not archive:
            logica.write_tree(bundle, data)
        reason = "검사 범위 미완료" if manifest["status"] != "complete" else None
        finish(data, reason)
        start("validate", saved if archive else data)
        _, checked = logica.verify(bundle, False)
        require(checked == data, "신뢰한 번역 폴더로 재계산한 결과와 불일치")
        finish(checked, reason)
        start("replay", checked)
        _, replayed = logica.verify(bundle, True)
        require(replayed == checked, "재생 중 묶음 변경")
        finish(replayed, reason)
        record["findings"] = [d["code"] for d in decode(replayed, "diagnostics.json")]
        if hold or reason:
            stages["pack"]["reason"] = hold or reason
            record.update(status="partial", next=progress["next"] or hold or "report.md 검사 범위 확인")
            return 3

        start("pack", replayed)
        destination = out / "review.zip"
        temp = out / "review.tmp.zip"
        try:
            logica.pack(replayed, temp)
            finish({destination.name: temp.read_bytes()})
            temp.rename(destination)
        finally:
            temp.unlink(missing_ok=True)
        record.update(status="complete", zip=str(destination), next="report.md 근거와 해석 검토")
        return 0
    except (ValueError, OSError, RecursionError, KeyError, TypeError) as error:
        stage.update(exitCode=2, reason=str(error))
        record.update(status="FAILED", next="실패 단계 확인 후 새 경로에서 재실행")
        return 2
    finally:
        (out / "pilot.json").write_bytes(encode(record))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--bundle", help="보관 묶음 폴더를 신뢰한 --input과 대조")
    args = parser.parse_args(argv)
    try:
        out = checked_path(args.out)
        code = run(checked_path(args.input), out, checked_path(args.bundle) if args.bundle else None)
        print((out / "pilot.json").read_text(encoding="utf-8"))
        return code
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
