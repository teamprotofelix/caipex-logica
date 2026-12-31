"""Bounded exists query on a freshly compiled model. Z3 is optional."""
import argparse
from importlib import metadata
import json
from pathlib import Path
import subprocess
import sys

if __package__:
    from .compiler.migration import canonical, digest
    from .compiler.semantic import compile_source
    from .compiler.reference import evaluate, conflicts
    from .egl import unique_keys
else:
    from compiler.migration import canonical, digest
    from compiler.semantic import compile_source
    from compiler.reference import evaluate, conflicts
    from egl import unique_keys

PIN = "4.13.4.0"


def prepare(ir, rules, bounds, timeout, memory):
    if not rules or len(set(rules)) != len(rules) or set(rules) - {r["id"] for r in ir["rules"]}:
        raise ValueError("선언된 규칙 ID를 중복 없이 지정하세요")
    if not 1 <= timeout <= 60000 or not 128 <= memory <= 2048:
        raise ValueError("시간 1~60000 ms, 메모리 128~2048 MiB 필요")
    integers = {f["name"] for f in ir["facts"] if f["type"] == "integer"}
    if not isinstance(bounds, dict) or set(bounds) != integers:
        raise ValueError("모든 정수 사실에만 범위를 지정하세요")
    for pair in bounds.values():
        if (not isinstance(pair, list) or len(pair) != 2 or
                any(type(n) is not int for n in pair) or pair[0] > pair[1]):
            raise ValueError("정수 범위는 [하한,상한] 필요")
    return dict(kind="existsAllActive", rules=rules, bounds=bounds, timeoutMs=timeout,
                memoryMiB=memory, seed=0)


def backend(ir, query):
    if sys.platform != "linux" or sys.flags.no_site:
        return dict(status="NOT_RUN", reason="Linux와 site 패키지 활성화 필요")
    try:
        version = metadata.version("z3-solver")
    except metadata.PackageNotFoundError:
        return dict(status="NOT_RUN", reason="z3-solver 미설치")
    if version != PIN:
        return dict(status="NOT_RUN", reason=f"z3-solver 버전 불일치 {version}")
    try:
        proc = subprocess.run([sys.executable, "-I", Path(__file__).with_name("solver_worker.py")],
                              input=canonical([ir, query]), capture_output=True,
                              timeout=query["timeoutMs"]/1000)
    except subprocess.TimeoutExpired:
        return dict(status="UNKNOWN", reason="timeout")
    if proc.returncode:
        return dict(status="UNKNOWN", reason=f"worker exit {proc.returncode} (메모리 한도 또는 실행 오류)")
    result = json.loads(proc.stdout)
    if "solverVersion" in result and result["solverVersion"] != "4.13.4":
        return dict(status="NOT_RUN", reason="Z3 실행 버전 불일치", solverVersion=result["solverVersion"])
    return result


def certify(ir, query, result):
    if result["status"] != "SAT":
        return result
    case = result["witness"]
    expected = {f["name"]: bool if f["type"] == "boolean" else int for f in ir["facts"]}
    if set(case) != set(expected) or any(type(case[k]) is not typ for k, typ in expected.items()):
        raise ValueError("검증기 반례 타입 불일치")
    if any(not lo <= case[key] <= hi for key, (lo, hi) in query["bounds"].items()):
        raise ValueError("검증기 반례 범위 불일치")
    replay = evaluate(ir, case)
    if replay["status"] != "COMPATIBLE" or not all(replay["activation"][k] for k in query["rules"]):
        raise ValueError("검증기 반례 재생 실패")
    replay["conflicts"] = conflicts(ir, replay)
    return result | dict(replay=replay)


def run(source, rules, bounds, timeout=5000, memory=512):
    ir = compile_source(source.decode("utf-8-sig"))
    query = prepare(ir, rules, bounds, timeout, memory)
    record = dict(backend="z3-solver", requiredVersion=PIN, license="MIT", query=query,
                  sourceSha256=digest(source), irSha256=digest(canonical(ir)),
                  querySha256=digest(canonical(query)), irVersion=ir["irVersion"])
    if (ir["irVersion"] not in ("2", "2.1", "2.3") or ir.get("sets") or ir.get("calendars")
            or ir.get("deadlines") or any(f.get("expert") or f["type"] not in ("boolean", "integer")
                                          for f in ir["facts"])):
        return record | dict(status="NOT_RUN", reason="논리·유한 정수와 단순 규칙만 지원")
    return record | certify(ir, query, backend(ir, query))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--exists", nargs="+", required=True, metavar="RULE")
    parser.add_argument("--bounds", default="{}")
    parser.add_argument("--timeout-ms", type=int, default=5000)
    parser.add_argument("--memory-mib", type=int, default=512)
    args = parser.parse_args()
    try:
        bounds = json.loads(args.bounds, object_pairs_hook=unique_keys)
        result = run(args.model.read_bytes(), args.exists, bounds, args.timeout_ms, args.memory_mib)
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in ("SAT", "UNSAT") else 3


if __name__ == "__main__":
    sys.exit(main())
