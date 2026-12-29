"""EGL 0.1 CLI and compatibility imports for existing callers."""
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ir", action="store_true")
    mode.add_argument("--compare")
    mode.add_argument("--facts", help="JSON boolean/null object")
    mode.add_argument("--target", help="scope/actor/action (exploration only)")
    mode.add_argument("--checks", help="checks.json for this model")
    args = parser.parse_args()
    model = load(args.file)
    if args.ir:
        result = model
    elif args.facts is not None:
        result = partial(model, json.loads(args.facts, object_pairs_hook=unique_keys))
    elif args.checks is not None:
        result = run_questions(model, args.file, args.checks)
    else:
        result = check(model, load(args.compare) if args.compare is not None else None, args.target)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ImportError) as error:
        print(json.dumps({"status": "FAILED", "reason": str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
