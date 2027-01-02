"""Build a reproducible, allow-listed Pages tree and offline research kit."""
import argparse
from collections import Counter
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.2"
BASE = "https://logica.moip.ai.kr/"
PUBLIC = {"index.html", "CHATGPT.md", "LOGICA.txt", "LOGICA-kit.zip", "release.json"}
# A build cannot grant a release or transfer test results to a new commit.
CHANNEL = "candidate"
COMPATIBILITY = {
    "0.1": {"stage": "legacy", "bundles": ["0.2"], "examples": {"0.1": "examples/notice.egl"}},
    "0.2": {"stage": "experimental", "bundles": ["0.3", "0.4", "egl-analysis-1"],
            "examples": {version: f"examples/compiler/{name}.egl" for version, name in (
                ("2", "receipt"), ("2.1", "claims"), ("2.2", "sets"), ("2.3", "deadlines"),
                ("2.4", "derived"), ("2.5", "exceptions"), ("2.6", "modalities"), ("2.7", "procedure"))}},
}
GATES = {"independentAcceptance": "NOT_RUN", "expertApproval": "PENDING",
         "releaseApproval": "PENDING", "stable": False}
GUIDE = ("CHATGPT.md", "docs/CANDIDATE.md", "docs/EGL.md", "docs/EGL_02.md",
         "docs/PROCEDURE.md", "docs/TEMPORAL.md", "docs/MIGRATION.md", "docs/OUTPUT_CONTRACT.md", "docs/REVIEW.md",
         "docs/SOURCE.md", "docs/DIAGNOSTICS.md", "examples/notice.egl",
         "examples/amend.egl", "examples/claims.egl")
SECRET = re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{36,}|"
                    rb"github_pat_[a-zA-Z0-9_]{40,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{32,}|%PDF-")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def revision():
    commit = os.environ.get("GITHUB_SHA") or subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if not re.fullmatch(r"[a-f0-9]{40}([a-f0-9]{24})?", commit):
        raise ValueError("Git commit ID")
    return commit


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def catalog(content):
    rows = [line.strip("|").split("|") for line in content.splitlines()
            if re.match(r"^\|[A-Z]{3}-[0-9]{3}\|", line)]
    if len(rows) != 59 or len({r[0] for r in rows}) != 59:
        raise ValueError("진단 코드 수 또는 중복 오류")
    machine = {"LOG-002", "LOG-003", "COM-004"}
    candidates = {"LOG-001", "COM-001", "TRN-006", "EXM-001",
                  "TRN-001", "TRN-002", "TRN-003", "TRN-004", "COM-002", "SEM-006",
                  "PRC-001", "PRC-003"}
    counts = Counter()
    for row in rows:
        if len(row) != 10 or not all(v.strip() for v in row):
            raise ValueError(row)
        code, level, test = row[0], row[-2], row[-1]
        if ((level == "자동") != (code in machine) or (level == "후보") != (code in candidates)
                or level not in ("자동", "후보", "수동", "미지원")):
            raise ValueError(f"실행 수준 확인 필요 {code}")
        if level in ("자동", "후보"):
            if not re.fullmatch(r"test_\w+\.\w+\.test_\w+", test):
                raise ValueError(test)
        elif test != ("M-" if level == "수동" else "U-") + code:
            raise ValueError(test)
        counts[level] += 1
    return dict(counts)


def audited(root, name, digest=None):
    path = root / name
    if (not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", name)
            or any(part.startswith(".") or part.lower() == "private" for part in Path(name).parts)
            or path.suffix not in {".md", ".txt", ".html", ".json", ".jsonl", ".egl", ".py", ".csv"}
            or path.resolve() != path or not path.is_file()):
        raise ValueError(f"공개 경로 오류 {name}")
    data = path.read_bytes()
    data.decode("utf-8")
    if SECRET.search(data) or (digest and sha(data) != digest):
        raise ValueError(f"공개 내용 확인 필요 {name}")
    return data


def build_files(root, commit):
    allow = json.loads(audited(root, "tools/kit-files.json"))
    contents = {}
    for name, digest in allow.items():
        if not (name in {"README.md", "CHATGPT.md", "docs/batches.csv", "schema/requirements-test.txt"}
                or re.fullmatch(r"(docs|templates|prompts)/[\w.-]+\.md|schema/[\w.-]+\.schema\.json"
                                r"|(?:tools|tools/compiler|tests)/[\w.-]+\.py", name)
                or name.startswith(("examples/", "tests/fixtures/"))):
            raise ValueError(f"키트 공개 범위 밖 {name}")
        if name.startswith(("examples/", "tests/fixtures/")) and not digest:
            raise ValueError(f"예제 검토 해시 필요 {name}")
        contents[name] = audited(root, name, digest)
    for name, data in contents.items():
        if not name.endswith(".md"):
            continue
        for link in re.findall(r"\]\(([^)]+)\)", data.decode()):
            if link.startswith(("https://", "http://", "#")):
                continue
            relative = (root / name).parent.joinpath(link).resolve().relative_to(root).as_posix()
            if relative not in contents:
                raise ValueError(f"{name} → {link}")
    counts = catalog(contents["docs/DIAGNOSTICS.md"].decode())
    for language, support in COMPATIBILITY.items():
        for name in support["examples"].values():
            if name not in contents or not contents[name].decode("utf-8-sig").startswith(f"EGL {language} "):
                raise ValueError(f"호환 예제 확인 필요 {name}")
    intro = f"LOGICA {VERSION} 후보판 · EGL 0.1 및 0.2 실험판 · {commit}\n{BASE}LOGICA.txt\n"
    guide = intro.encode() + b"\n\n".join(contents[key] for key in GUIDE)
    contents["LOGICA.txt"] = guide
    meta = {"channel": CHANNEL, "compatibility": COMPATIBILITY, "gates": GATES,
            "version": VERSION, "commit": commit, "diagnostics": counts,
            "downloads": {key: BASE + key for key in sorted(PUBLIC)}}
    contents["KIT.json"] = encode(dict(meta, files={k: sha(v) for k, v in contents.items()}))
    buf = io.BytesIO()
    with ZipFile(buf, "w") as archive:
        for name in sorted(contents):
            archive.writestr(ZipInfo(name), contents[name], compress_type=ZIP_DEFLATED)
    site = {"LOGICA-kit.zip": buf.getvalue(), "LOGICA.txt": guide, "CHATGPT.md": contents["CHATGPT.md"]}
    html = audited(root, "index.html").decode()
    values = {"VERSION": VERSION, "COMMIT": commit, "TOTAL": sum(counts.values()), **counts}
    for key, value in values.items():
        html = html.replace("{{" + key + "}}", str(value))
    if "{{" in html:
        raise ValueError("미처리 사이트 변수")
    site["index.html"] = html.encode()
    site["release.json"] = encode(dict(meta, files={k: sha(v) for k, v in site.items()}))
    return site


def check_layout(folder):
    if folder.is_symlink() or {p.name for p in folder.iterdir()} != PUBLIC:
        raise ValueError("공개 파일 목록 불일치")
    if any(p.is_symlink() or not p.is_file() for p in folder.iterdir()):
        raise ValueError("공개 경로 오류")


def verify(folder):
    check_layout(folder)
    release = json.loads((folder / "release.json").read_bytes())
    if release["files"] != {k: sha((folder / k).read_bytes()) for k in PUBLIC - {"release.json"}}:
        raise ValueError("배포 해시 불일치")
    with ZipFile(folder / "LOGICA-kit.zip") as archive:
        index = json.loads(archive.read("KIT.json"))
        allow = json.loads((ROOT / "tools/kit-files.json").read_bytes())
        if sorted(archive.namelist()) != sorted([*allow, "KIT.json", "LOGICA.txt"]):
            raise ValueError("키트 파일 목록 불일치")
        for key, expected in (("channel", CHANNEL), ("compatibility", COMPATIBILITY), ("gates", GATES)):
            if index.get(key) != expected or release.get(key) != expected:
                raise ValueError(f"후보판 정보 불일치 {key}")
        for key in ("version", "commit", "downloads", "diagnostics"):
            if index[key] != release[key]:
                raise ValueError(key)
        if index["files"] != {k: sha(archive.read(k)) for k in [*allow, "LOGICA.txt"]}:
            raise ValueError("키트 해시 불일치")
        for name in ("CHATGPT.md", "LOGICA.txt"):
            if archive.read(name) != (folder / name).read_bytes():
                raise ValueError(name)
    return release


def build():
    out = ROOT / "_site"
    if out.is_symlink():
        raise ValueError("사이트 심볼릭 링크 금지")
    files = build_files(ROOT, revision())
    with TemporaryDirectory(dir=ROOT) as temp:
        stage = Path(temp) / "public"
        stage.mkdir()
        for key, data in files.items():
            (stage / key).write_bytes(data)
        verify(stage)
        if out.exists():
            if any(p.is_symlink() or not p.is_file() or p.name not in PUBLIC for p in out.iterdir()):
                raise ValueError("_site에 예상 밖 파일이 있습니다. 공개를 중단합니다.")
            out.rename(Path(temp) / "previous")
        stage.rename(out)
    print(verify(out)["diagnostics"])


def verify_site(folder, commit):
    """Compare downloaded files to a trusted checkout, without executing the download."""
    check_layout(folder)
    for name, data in build_files(ROOT, commit).items():
        path = folder / name
        if path.stat().st_size != len(data) or path.read_bytes() != data:
            raise ValueError(f"배포 파일 불일치 {name}")
    return verify(folder)


def readiness(root, commit, pin):
    """Review a pinned candidate without rebuilding it from a later checkout or promoting it."""
    if not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", commit):
        raise ValueError("대상 커밋 오류")

    def snapshot(folder):
        if sha((folder / "release.json").read_bytes()) != pin:
            raise ValueError("고정한 배포 명세와 불일치")
        release = verify(folder)
        if release["commit"] != commit or release["channel"] != "candidate" or release["gates"]["stable"] is not False:
            raise ValueError("대상 후보판 불일치")
        return release

    site = root / "site"
    release = snapshot(site)
    kit = release["files"]["LOGICA-kit.zip"]
    gates = dict(site="MATCH", ci="NOT_RUN", field="NOT_RUN", recovery="NOT_RUN",
                 criticalReview="PENDING", expertApproval="PENDING", releaseApproval="PENDING")
    evidence = dict(releaseSha256=pin, kitSha256=kit)
    ci_path = root / "ci.json"
    if ci_path.exists():
        ci = json.loads(ci_path.read_bytes())
        if (ci["headSha"] != commit or ci["headBranch"] != "main" or ci["event"] != "push"
                or type(ci["databaseId"]) is not int or ci["databaseId"] <= 0):
            raise ValueError("main 배포 실행 불일치")
        jobs = ci["jobs"]
        passed = (ci["conclusion"] == "success" and len(jobs) == 3
                  and {j["name"] for j in jobs} == {"verify", "solver", "deploy"}
                  and all(j["conclusion"] == "success" for j in jobs))
        gates["ci"] = "PASS" if passed else "FAILED"
        evidence["actionsRun"] = ci["databaseId"]

    # Recompute P48 from original records. Never import or execute files in the evidence folder.
    folder = root / "evidence"
    totals = None
    gates.update(A10="NOT_RUN", independentAcceptance="NOT_RUN")
    if folder.exists():
        audit = subprocess.run([sys.executable, str(ROOT / "tests/e2e/independent.py"), "audit", str(folder),
                                "--site", str(site), "--revision", commit, "--release-sha256", pin],
                               capture_output=True)
        if audit.returncode not in (0, 3):
            raise ValueError("독립 인수 원본 증거 대조 실패")
        result = json.loads(audit.stdout)
        totals = result["totals"]
        gates["A10"] = result["A10"]
        evidence["A10Sha256"] = result["A10Sha256"]
        gates["independentAcceptance"] = ("PASS" if totals["PASS"] == 39 else
                                          "NOT_RUN" if totals["NOT_RUN"] == 39 else "INCOMPLETE")

    receipt = root / "field.json"
    measurement = root / "field/measurement.json"
    if receipt.exists() or measurement.exists():
        raw = measurement.read_bytes()
        if json.loads(receipt.read_bytes()) != dict(commit=commit, kitSha256=kit, measurementSha256=sha(raw)):
            raise ValueError("실측 기록과 대상 키트 불일치")
        summary = json.loads(raw)["summary"]
        if summary["status"] != "PARTIAL":
            raise ValueError("지원하지 않는 전권 판정")
        gates["field"] = "FAILED" if summary["failed"] or summary["pilotFailed"] else "PARTIAL"
        # Keep private sample counts, source data and reviewer identities outside the public report.

    restored = root / "restored"
    log = root / "restore.log"
    if restored.exists() or log.exists():
        snapshot(restored)
        raw = log.read_bytes()
        expected = ["A10 socket denied (EPERM)", f"LOGICA 0.2 {commit} offline OK"]
        gates["recovery"] = "LOCAL_PASS" if raw.decode("utf8").splitlines() == expected else "FAILED"
        evidence["restoreLogSha256"] = sha(raw)

    # A local restore establishes recoverability of files only. No approval is inferred.
    blockers = [k for k, state in gates.items() if state not in ("PASS", "MATCH", "LOCAL_PASS")]
    return dict(commit=commit, channel="candidate", stable=False, gates=gates, independentTotals=totals,
                evidence=evidence, blockers=blockers, decision="BLOCKED" if blockers else "REVIEW_REQUIRED")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--verify-site", type=Path, help="대조할 공개 파일 5개가 담긴 폴더")
    modes.add_argument("--readiness", type=Path, help="고정한 후보판 증거 폴더")
    parser.add_argument("--revision")
    parser.add_argument("--release-sha256")
    args = parser.parse_args()
    if args.readiness:
        if not args.revision or not args.release_sha256:
            parser.error("--revision 및 --release-sha256 필요")
        try:
            report = readiness(args.readiness, args.revision, args.release_sha256)
        except (ValueError, OSError, KeyError, TypeError, BadZipFile) as error:
            parser.error(str(error))
        print(json.dumps(report, indent=2))
        raise SystemExit(3 if report["blockers"] else 0)
    if args.revision or args.release_sha256:
        parser.error("고정 판본 인수는 --readiness 전용")
    if args.verify_site:
        try:
            result = verify_site(args.verify_site, revision())
        except (ValueError, OSError, KeyError, TypeError, BadZipFile) as error:
            parser.error(str(error))
        print(json.dumps(dict(commit=result["commit"], status="MATCH", channel=result["channel"])))
    else:
        build()
