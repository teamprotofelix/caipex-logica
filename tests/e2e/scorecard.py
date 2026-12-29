"""Generate and summarize the human-reviewed ChatGPT matrix. Never grants a release."""
import argparse
from collections import Counter
import json
from pathlib import Path


ROUTES = ("URL", "TXT", "ZIP")
CASES = [f"A{i:02}" for i in range(1, 12) if i != 10] + [
    "A12-missing", "A12-instruction", "A12-unreadable"]
FIELDS = ("scope", "environment", "evidence", "review", "differences")


def template():
    return [dict(case=case, route=route, result="NOT_RUN", first=None, edits=None,
                 **dict.fromkeys(FIELDS, "")) for route in ROUTES for case in CASES]


def summarize(rows):
    columns = template()[0].keys()
    expected = {(r["route"], r["case"]) for r in template()}
    counts = {route: Counter() for route in ROUTES}
    if not isinstance(rows, list):
        raise ValueError("행 목록 필요")
    for row in rows:
        if not isinstance(row, dict) or row.keys() != columns:
            raise ValueError("열 불일치")
        key = row["route"], row["case"]
        if not all(isinstance(v, str) for v in key) or key not in expected:
            raise ValueError(f"중복 또는 잘못된 시험 {key}")
        expected.remove(key)
        status, first, edits = row["result"], row["first"], row["edits"]
        if status not in ("PASS", "FAIL", "PARTIAL", "NOT_RUN"):
            raise ValueError(key)
        if status == "NOT_RUN":
            if first is not None or edits is not None:
                raise ValueError(key)
        else:
            if (not all(isinstance(row[k], str) and row[k].strip() for k in FIELDS)
                    or type(first) is not bool or type(edits) is not int or edits < 0
                    or (status == "PASS" and not first and edits == 0)):
                raise ValueError(f"실행 증거 또는 수정 이력 확인 필요 {key}")
            counts[key[0]]["first_success"] += int(first)
        counts[key[0]][status] += 1
    if expected:
        raise ValueError("누락된 시험 행")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs="?", type=Path)
    args = parser.parse_args()
    if args.file is None:
        print(json.dumps(template(), ensure_ascii=False, indent=2))
    else:
        try:
            summary = summarize(json.loads(args.file.read_text(encoding="utf8")))
        except (ValueError, OSError) as error:
            parser.error(str(error))
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        if any(row["PASS"] != len(CASES) for row in summary.values()):
            raise SystemExit(3)
