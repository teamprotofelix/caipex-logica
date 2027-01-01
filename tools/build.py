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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-site", type=Path, help="대조할 공개 파일 5개가 담긴 폴더")
    args = parser.parse_args()
    if args.verify_site:
        try:
            result = verify_site(args.verify_site, revision())
        except (ValueError, OSError, KeyError, TypeError, BadZipFile) as error:
            parser.error(str(error))
        print(json.dumps(dict(commit=result["commit"], status="MATCH", channel=result["channel"])))
    else:
        build()
