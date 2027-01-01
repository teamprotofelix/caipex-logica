"""Lossless Boolean migration and deterministic, source-bound IR artifacts."""
import hashlib
from itertools import product
import json
import re

from .semantic import compile_source, lower
from .reference import evaluate
from .frontend import header
if __package__ == "compiler":
    from egl_parser import parse
    from egl_checks import LIMIT, partial
    from egl_eval import observations
else:
    from ..egl_parser import parse
    from ..egl_checks import LIMIT, partial
    from ..egl_eval import observations


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def mapped(text):
    if header(text)[0] == "0.1":
        return parse(text)
    ir = compile_source(text)
    if ir["irVersion"] != "2":
        raise ValueError("확장 모델은 logica.py review --input 모델.egl로 실행하세요")
    return lower(ir)


def compare(old, ir):
    if ir["languageVersion"] != "0.2" or ir["irVersion"] != "2":
        raise ValueError("변환 대상은 EGL 0.2 논리 모델이어야 합니다")
    new = lower(ir)
    for key in ("edition", "facts", "constraints", "rules"):
        if old[key] != new[key]:
            if key == "rules":
                for a, b in zip(old[key], new[key]):
                    if a != b:
                        fields = sorted(k for k in a if a[k] != b[k])
                        raise ValueError(f"{a['line']}행 규칙 {a['id']} 변환 차이 {fields}")
            raise ValueError(f"변환 구조 차이 {key}")
    names = list(old["facts"])
    if len(names) > LIMIT:
        raise ValueError(f"{LIMIT}개 사실 한도 초과로 전수 대조 보류")
    allowed = 0
    for bits in product((False, True), repeat=len(names)):
        case = dict(zip(names, bits))
        before, after = partial(old, case), evaluate(ir, case)
        if before != {k: after[k] for k in before}:
            raise ValueError(f"허용 사건·제약·발동 차이 {case}")
        valid = before["status"] == "COMPATIBLE"
        allowed += valid
        outputs = observations(old, case) if valid else {}
        sources = {r["id"]: r["source"] for r in old["rules"] if before["activation"].get(r["id"])}
        if outputs != after["outputs"] or sources != {k: v["source"] for k, v in after["evidence"].items()}:
            raise ValueError(f"출력 또는 근거 차이 {case}")
    if not allowed:
        raise ValueError("허용 사건 0건. 제약 모순으로 이관 보류")
    return dict(attempted=2**len(names), allowed=allowed)


def convert(data):
    text = data.decode("utf-8-sig")
    old = parse(text)
    lines = text.splitlines(keepends=True)
    changed = False
    for i, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not changed:
            lines[i] = re.sub(r"^(\s*EGL\s+)0\.1(?=\s)", r"\g<1>0.2", line)
            changed = True
        elif re.match(r"^\s*사실\s+\S+\s+:", line):
            # A leading colon in a legacy definition is data, not a type tag.
            lines[i] = re.sub(r"^(\s*사실\s+\S+\s+)", r"\g<1>: 논리 ", line)
    converted = "".join(lines).encode("utf8")
    ir = compile_source(converted.decode("utf8"))
    counts = compare(old, ir)
    return converted, dict(counts, originalSha256=digest(data), sourceSha256=digest(converted),
                           irSha256=digest(canonical(ir)))


def locations(ir, source):
    entries = [*ir["rules"], *ir.get("exceptions", []), *ir.get("acts", []),
               *ir.get("objects", []), *ir.get("sets", []), *ir.get("deadlines", []),
               *ir.get("calendars", []), *ir["facts"]]
    if "procedure" in ir:
        graph = ir["procedure"]
        entries.append(graph["initial"])
        for key in ("states", "events", "finals", "transitions"):
            entries.extend(graph[key])
    for node in ir["nodes"]:
        entries.extend(node.get("clauses", []))
    return dict(sourceSha256=digest(source), irSha256=digest(canonical(ir)),
                entries=[{k: item[k] for k in ("id", "name", "rule", "target", "at", "sourceAt", "unitIds")
                          if k in item} for item in entries])
