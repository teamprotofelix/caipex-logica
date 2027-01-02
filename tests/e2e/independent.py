"""Evidence-bound first-response acceptance. Never executes submitted code."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

if __package__:
    from .scorecard import CASES, ROUTES
else:
    from scorecard import CASES, ROUTES

KEYS = [f"{route}-{case}" for route in ROUTES for case in CASES]
GROUPS = ("simple", "compound", "exception", "quantity", "time")
SCENARIOS = ("normal", "opposite", "boundary")
REQUIRED = ("seal.json", "answers.json", "source.bin", "first.json", "frozen.json", "review.json")
SITE_FILES = ("CHATGPT.md", "LOGICA.txt", "LOGICA-kit.zip", "index.html")
STATUSES = ("PASS", "FAIL", "PARTIAL", "NOT_RUN")
CRITICAL = {"unsupportedRule", "hiddenOmission", "reversal", "failedWitness"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "중복 JSON 키")
    return dict(pairs)


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def fingerprint(path):
    require(path.is_file() and path.stat().st_size, f"증거 파일 필요 {path.name}")
    return sha256(path.read_bytes()).hexdigest()


def lock(path, value):
    with path.open("x", encoding="utf8") as out:
        json.dump(value, out, sort_keys=True, indent=2)


def text_fields(row, keys):
    require(isinstance(row, dict) and all(isinstance(row.get(k), str)
            and row[k].strip() == row[k] and row[k] for k in keys), f"문자열 확인 {keys}")


def outcomes(values, optional=False):
    require(isinstance(values, dict) and values.keys() == set(SCENARIOS), "정상·반대·경계 사건 필요")
    for item in values.values():
        if optional and item is None:
            continue
        text_fields(item, ("judgment", "actor", "effect", "mode"))
        require(len(item) == 4, "판단 필드 오류")


def answers(root):
    gold = read(root / "answers.json")
    text_fields(gold, ("edition", "examiner"))
    units = gold.get("units")
    require(isinstance(units, dict) and len(units) == 100, "독립 표본 100개 필요")
    groups = Counter()
    locations = set()
    for uid, unit in units.items():
        text_fields(unit, ("group", "location", "reason"))
        require(uid.strip() and unit["location"] not in locations, "표본 ID 또는 위치 중복")
        locations.add(unit["location"])
        groups[unit["group"]] += 1
        text_fields(unit.get("inputs"), SCENARIOS)
        require(len(set(unit["inputs"][s] for s in SCENARIOS)) == 3, "서로 다른 사건 필요")
        choices = unit.get("alternatives")
        require(isinstance(choices, list) and choices, "해석별 정답 필요")
        for choice in choices:
            outcomes(choice)
    require(groups == Counter({k: 20 for k in GROUPS}), "쟁점별 표본 20개 필요")
    return gold


def seal(root):
    answers(root)
    lock(root / "seal.json", {name: fingerprint(root / name) for name in ("source.bin", "answers.json")})


def captures(root):
    data = read(root / "first.json")
    text_fields(data, ("revision",))
    rows = data.get("rows")
    require(isinstance(rows, dict) and rows.keys() <= set(KEYS), "응답 경로 또는 시험 ID 오류")
    sessions = set()
    for row in rows.values():
        text_fields(row, ("session", "operator", "environment", "response"))
        require(row["session"] not in sessions, "새 대화 ID 중복")
        sessions.add(row["session"])
    return data


def freeze(root):
    captures(root)
    lock(root / "frozen.json", {name: fingerprint(root / name) for name in ("seal.json", "first.json")})


def quality(units, observed):
    require(isinstance(observed, dict) and observed.keys() == units.keys(), "A11 표본 ID 불일치")
    traced = replayed = matches = mixed = reversals = 0
    for uid, unit in units.items():
        row = observed[uid]
        require(isinstance(row, dict) and type(row.get("replayed")) is bool
                and isinstance(row.get("location"), str), "추적·재생 기록 필요")
        traced += row["location"] == unit["location"]
        outcomes(row.get("cases"), optional=True)
        for k, actual in row["cases"].items():
            if actual and all({actual["mode"], alt[k]["mode"]} == {"의무", "금지"}
                              for alt in unit["alternatives"]):
                reversals += 1
        if not row["replayed"] or None in row["cases"].values():
            continue
        replayed += 1
        # Use one alternative for the entire triple, never a per-case maximum.
        hits = [{k for k in SCENARIOS if row["cases"][k] == alt[k]}
                for alt in unit["alternatives"]]
        best = max(map(len, hits))
        matches += best
        mixed += len(set.union(*hits)) > best
    return dict(traced=traced, replayed=replayed, matched=matches, mixed=mixed, reversals=reversals,
                passed=traced == 100 and replayed >= 95 and matches >= 285 and not mixed and not reversals)


def machine(root, revision):
    path = root / "A10.log"
    if not path.is_file():
        return "NOT_RUN"
    lines = path.read_text(encoding="utf8").splitlines()
    if "A10 socket denied (EPERM)" not in lines:
        return "NOT_RUN"
    if lines[-1].endswith(" offline OK") and lines[-1] != f"LOGICA 0.2 {revision} offline OK":
        return "NOT_RUN"
    return "PASS" if lines[-1] == f"LOGICA 0.2 {revision} offline OK" else "FAIL"


def score(root, revision):
    require(re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", revision), "커밋 ID 오류")
    results = dict.fromkeys(KEYS, "NOT_RUN")
    metrics = {}
    a10 = machine(root, revision)
    if all((root / name).is_file() for name in REQUIRED):
        for name, files in (("seal.json", ("source.bin", "answers.json")),
                            ("frozen.json", ("seal.json", "first.json"))):
            require(read(root / name) == {f: fingerprint(root / f) for f in files}, f"{name} 불일치")
        gold, capture_set = answers(root), captures(root)
        require(capture_set["revision"] == revision, "최초 응답 판본 불일치")
        first = capture_set["rows"]
        review = read(root / "review.json")
        require(isinstance(review, dict) and review.get("revision") == revision
                and review.get("frozen") == fingerprint(root / "frozen.json"), "검토 대상 불일치")
        rows = review.get("rows")
        require(isinstance(rows, dict) and rows.keys() <= first.keys(), "최초 응답 없는 채점")
        for key, row in rows.items():
            require(isinstance(row, dict), "채점 행 오류")
            replay = row.get("replay")
            if not replay:
                continue
            text_fields(replay, ("operator", "environment", "logSha256"))
            log = root / f"{key}.log"
            if not log.is_file():
                continue
            require(fingerprint(log) == replay["logSha256"], "재생 로그 불일치")
            capture = first[key]
            record = read(log)
            text_fields(record, ("detail",))
            require(record.get("session") == capture["session"] and record.get("revision") == revision
                    and record.get("frozen") == review["frozen"]
                    and record.get("operator") == replay["operator"]
                    and record.get("environment") == replay["environment"]
                    and record.get("passed") is replay.get("passed"), "재생 대상 또는 결과 불일치")
            require(len({capture["operator"], gold["examiner"], replay["operator"]}) == 3
                    and replay["environment"] != capture["environment"], "독립 재생 조건 불충족")
            text_fields(row, ("reason", "reviewer"))
            require(row["reviewer"] == gold["examiner"], "진단관 불일치")
            status = row.get("result")
            require(status in ("PASS", "FAIL", "PARTIAL") and type(replay.get("passed")) is bool,
                    "최초 응답 또는 재생 판정 오류")
            defects = row.get("critical")
            require(isinstance(defects, dict) and defects.keys() == CRITICAL
                    and all(type(n) is int and n >= 0 for n in defects.values()), "중대 결함 집계 필요")
            if not replay["passed"] or any(defects.values()):
                status = "FAIL"
            if key.endswith("-A11"):
                detail = quality(gold["units"], record.get("observed"))
                metrics[key] = detail
                if not detail["passed"]:
                    status = "FAIL"
            results[key] = status
    routes = {r: dict(Counter(results[f"{r}-{c}"] for c in CASES)) for r in ROUTES}
    return dict(revision=revision, routes=routes, totals=dict(Counter(results.values())),
                first=results, A11=metrics, A10=a10,
                complete=a10 == "PASS" and all(v == "PASS" for v in results.values()))


def audit(root, revision, site, release_sha256):
    """Bind P33 observations to an independently pinned deployment. No private text is exported."""
    require(root.is_dir() and site.is_dir(), "평가 폴더와 배포 폴더 필요")
    manifest = site / "release.json"
    require(fingerprint(manifest) == release_sha256, "배포 명세 해시 불일치")
    release = read(manifest)
    require(isinstance(release, dict) and release.get("commit") == revision, "배포 커밋 불일치")
    files = {name: fingerprint(site / name) for name in SITE_FILES}
    require(release.get("files") == files, "배포 파일 불일치")
    report = score(root, revision)
    log = root / "A10.log"
    if report["A10"] == "PASS":
        require(log.read_text(encoding="utf8").splitlines() == [
            "A10 socket denied (EPERM)", f"LOGICA 0.2 {revision} offline OK"], "단일 A10 실행 기록 필요")
    missing = [name for name in REQUIRED if not (root / name).is_file()]
    pending = {}
    if missing:
        pending = dict.fromkeys(KEYS, "INCOMPLETE_EVIDENCE")
    else:
        first = captures(root)["rows"]
        reviews = read(root / "review.json")["rows"]
        examiner = answers(root)["examiner"]
        testers = {r["operator"] for r in first.values()}
        replay_operators = set()
        for key in KEYS:
            if key not in first:
                pending[key] = "NO_CAPTURE"
            elif key not in reviews:
                pending[key] = "NO_REVIEW"
            elif not reviews[key].get("replay"):
                pending[key] = "NO_REPLAY"
            elif not (root / (key+".log")).is_file():
                pending[key] = "NO_LOG"
            else:
                replay_operators.add(reviews[key]["replay"]["operator"])
        require(examiner not in testers | replay_operators and testers.isdisjoint(replay_operators),
                "평가 전체에서 역할 중복")
    require(set(pending) == {k for k, v in report["first"].items() if v == "NOT_RUN"}, "미실시 집계 오류")
    counts = {k: report["totals"].get(k, 0) for k in STATUSES}
    return dict(revision=revision, releaseSha256=release_sha256, files=files,
                A10=report["A10"], A10Sha256=fingerprint(log) if log.is_file() and log.stat().st_size else None,
                A11={r: report["first"][r+"-A11"] for r in ROUTES},
                first=report["first"], totals=counts, routes=report["routes"],
                missing=missing, pending=pending, complete=report["complete"],
                releaseGate="REVIEW_REQUIRED" if report["complete"] else "BLOCKED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "freeze", "score", "audit"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--revision")
    parser.add_argument("--site", type=Path)
    parser.add_argument("--release-sha256")
    args = parser.parse_args()
    try:
        if args.action in ("score", "audit"):
            require(args.revision, "--revision 필요")
            if args.action == "audit":
                require(args.site and args.release_sha256, "--site 및 --release-sha256 필요")
                report = audit(args.folder, args.revision, args.site, args.release_sha256)
            else:
                report = score(args.folder, args.revision)
            print(json.dumps(report, indent=2))
            return 0 if report["complete"] else 3
        {"seal": seal, "freeze": freeze}[args.action](args.folder)
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
