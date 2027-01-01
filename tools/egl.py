"""EGL 0.1 and experimental 0.2 CLI and compatibility imports for existing callers."""
import argparse
import json
import sys
from pathlib import Path

if __package__:
    from .egl_parser import MODES, NAME, load, name, parse, parse_expr
    from .egl_eval import active, observations, truth
    from .egl_checks import check, partial
else:
    from egl_parser import MODES, NAME, load, name, parse, parse_expr
    from egl_eval import active, observations, truth
    from egl_checks import check, partial


def unique_keys(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"중복 키 {key}")
        data[key] = value
    return data


def run_questions(model, file, path):
    # Keep plain EGL parsing independent of schema libraries.
    if __package__:
        from .schema_support import Draft202012Validator
    else:
        from schema_support import Draft202012Validator

    schema_path = Path(__file__).resolve().parents[1] / "schema/bundle.schema.json"
    defs = json.loads(schema_path.read_text(encoding="utf-8"))["$defs"]
    validator = Draft202012Validator({"$defs": defs, "type": "array", "minItems": 1,
                                      "items": {"$ref": "#/$defs/question"}})
    rows = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    error = next(validator.iter_errors(rows), None)
    if error:
        raise ValueError(f"{error.json_path} {error.message}")
    results = {}
    source = Path(file).with_suffix("")
    for row in rows:
        qid = row["questionId"]
        if qid in results:
            raise ValueError(f"중복 질문 {qid}")
        expected = f"{source.parent.name}/{source.name}"
        if row["model"] != expected and (row["model"] != source.name or source.parent.parent.name == "models"):
            raise ValueError(f"{qid} 대상 모델 불일치")
        if "/" in row["model"] and row["interpretationId"] != source.parent.name:
            raise ValueError(f"{qid} 해석 불일치")
        if row.get("expectedCases"):
            raise ValueError(f"{qid} 예상 사건표는 logica.py review로 실행하세요")
        if row["compare"] is not None:
            raise ValueError(f"{qid} 비교 질문은 --compare로 실행하세요")
        results[qid] = check(model, question=row)
    return {"questions": results}


def compile_file(path, force):
    if __package__:
        from .compiler.frontend import header
    else:
        from compiler.frontend import header
    src = Path(path).read_text(encoding="utf-8-sig")
    version, _ = header(src)
    if version == "0.1" and not force:
        return parse(src), None
    if __package__:
        from .compiler.semantic import compile_source, lower
    else:
        from compiler.semantic import compile_source, lower
    ir = compile_source(src)
    model = lower(ir) if ir["irVersion"] == "2" else None
    if version == "0.1" and model != parse(src):
        raise ValueError("0.1 구문 분석 결과와 IR v2 변환 결과 불일치")
    return model, ir


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--v2", action="store_true", help="compile EGL 0.1 via the Boolean IR v2 path")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify-ir", help="check saved IR against recompiled source")
    mode.add_argument("--temporal", type=Path, help="절차 경로 탐색 질문 JSON 파일")
    mode.add_argument("--trace", type=Path, help="절차 실행 JSON 파일")
    mode.add_argument("--ir", action="store_true")
    mode.add_argument("--compare")
    mode.add_argument("--facts", help="JSON facts by name or object.field")
    mode.add_argument("--target", help="scope/actor/action (exploration only)")
    mode.add_argument("--checks", help="checks.json for this model")
    parser.add_argument("--bundle", action="store_true", help="include IR, policy and inputs with --facts")
    args = parser.parse_args()
    model, ir = compile_file(args.file, args.v2)
    if args.bundle and (args.facts is None or not ir or ir["irVersion"] not in ("2.3", "2.4", "2.5", "2.6")):
        raise ValueError("--bundle은 IR 2.3·2.4·2.5·2.6과 --facts 필요")
    if args.verify_ir is not None:
        saved = json.loads(Path(args.verify_ir).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        if json.dumps(saved, sort_keys=True) != json.dumps(ir or model, sort_keys=True):
            raise ValueError("저장 IR과 원문 재컴파일 결과 불일치")
        result = {"status": "MATCH", "irVersion": ir["irVersion"] if ir else "legacy"}
        if ir:
            if __package__:
                from .compiler.migration import canonical, digest
            else:
                from compiler.migration import canonical, digest
            result.update(irSha256=digest(canonical(ir)), sourceSha256=digest(Path(args.file).read_bytes()))
    elif args.ir:
        result = ir or model
    elif args.temporal is not None:
        if __package__:
            from .compiler.temporal import search
        else:
            from compiler.temporal import search
        result = search(ir, json.loads(args.temporal.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys))
    elif args.trace is not None:
        if not ir:
            raise ValueError("EGL 0.2 절차 모델 필요")
        if __package__:
            from .compiler.procedure import execute
        else:
            from compiler.procedure import execute
        trace = json.loads(args.trace.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        result = execute(ir, trace)
    elif ir and ir["irVersion"] == "2.7":
        raise ValueError("절차 실행에는 --trace 파일 필요")
    elif args.facts is not None:
        case = json.loads(args.facts, object_pairs_hook=unique_keys)
        if ir:
            if __package__:
                from .compiler.reference import evaluate
            else:
                from compiler.reference import evaluate
            result = evaluate(ir, case)
            if args.bundle:
                result = dict(bundleVersion="egl-case-1", ir=ir, facts=case, result=result)
        else:
            result = partial(model, case)
    elif model is None:
        if any(x is not None for x in (args.checks, args.compare, args.target)):
            raise ValueError("타입·집합 모델은 비교·질문·대상 지정 미지원")
        if __package__:
            from .compiler.reference import check_typed
        else:
            from compiler.reference import check_typed
        result = check_typed(ir)
    elif args.checks is not None:
        result = run_questions(model, args.file, args.checks)
    else:
        other = compile_file(args.compare, args.v2)[0] if args.compare is not None else None
        if args.compare is not None and other is None:
            raise ValueError("타입·집합 모델 비교 미지원")
        result = check(model, other, args.target)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ImportError, RecursionError) as error:
        print(json.dumps({"status": "FAILED", "reason": str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
