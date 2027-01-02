"""P05 file boundary and structural checks. No commands from a bundle are executed."""
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import stat
import zipfile

if __package__:
    from .schema_support import Draft202012Validator, FormatChecker
else:
    from schema_support import Draft202012Validator, FormatChecker

if __package__:
    from .compiler.migration import mapped, canonical, compile_source, locations
    from .review import completion, VERSION, MODERN, legacy_version
    from .translation_audit import inspect_translation
    from .egl import check, unique_keys
    from .source_map import require, unique, validate as validate_links
else:
    from compiler.migration import mapped, canonical, compile_source, locations
    from review import completion, VERSION, MODERN, legacy_version
    from translation_audit import inspect_translation
    from egl import check, unique_keys
    from source_map import require, unique, validate as validate_links

ROOT = Path(__file__).resolve().parents[1]
INPUTS = {"source-map.jsonl", "facts.json", "checks.json", "progress.json"}
OUTPUTS = {"manifest.json", "diagnostics.json", "witnesses.jsonl", "run.json", "report.md"}
MODEL = re.compile(r"models/([A-Za-z0-9가-힣_-]+/[A-Za-z0-9가-힣_-]+)\.egl")
SCHEMA = json.loads((ROOT / "schema/bundle.schema.json").read_text(encoding="utf-8"))
IR = Draft202012Validator(json.loads((ROOT / "schema/ir.schema.json").read_text(encoding="utf-8")))


def checked_path(value):
    path = Path(value)
    win = PureWindowsPath(value)
    require(path.parts and not path.is_absolute() and not win.anchor and ".." not in path.parts
            and "\\" not in str(value) and ":" not in str(value), f"안전하지 않은 경로 {value}")
    current = Path(".")
    for part in path.parts:
        current /= part
        require(not current.is_symlink(), f"심볼릭 링크 금지 {current}")
    return path


def snapshot(root, bundle=False):
    """Read only recognized regular files. Reuse these bytes for hashing and packing."""
    root = checked_path(root)
    require(root.is_dir(), f"폴더 없음 {root}")
    data = {}
    seen = set()
    allowed = INPUTS | (OUTPUTS | {"translation-audit.json", "locations.json", "evidence.json"} if bundle else {"source.json"})

    def walk(directory):
        for file in sorted(directory.iterdir()):
            name = file.relative_to(root).as_posix()
            mode = file.lstat().st_mode
            require(not stat.S_ISLNK(mode), f"심볼릭 링크 금지 {name}")
            require(name.casefold() not in seen and not PureWindowsPath(name).is_reserved(),
                    f"경로 충돌 {name}")
            seen.add(name.casefold())
            if stat.S_ISDIR(mode):
                require(re.fullmatch(r"(models|ir)(/[A-Za-z0-9가-힣_-]+)?", name)
                        and (bundle or name.startswith("models")), f"허용되지 않은 폴더 {name}")
                walk(file)
                continue
            require(stat.S_ISREG(mode) and file.stat().st_nlink == 1, f"일반 파일 필요 {name}")
            is_ir = bundle and re.fullmatch(r"ir/[A-Za-z0-9가-힣_-]+/[A-Za-z0-9가-힣_-]+\.json", name)
            require(name in allowed or MODEL.fullmatch(name) or is_ir, f"허용되지 않은 파일 {name}")
            data[name] = file.read_bytes()
    walk(root)
    missing = (INPUTS | (OUTPUTS if bundle else set())) - data.keys()
    require(not missing, f"필수 파일 누락 {sorted(missing)}")
    return data


def encode(value, lines=False):
    if lines:
        text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in value)
    else:
        text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    return text.encode("utf-8")


def decode(data, name):
    try:
        text = data[name].decode("utf-8-sig")
        if name.endswith(".jsonl"):
            return [json.loads(line, object_pairs_hook=unique_keys) for line in text.splitlines()]
        return json.loads(text, object_pairs_hook=unique_keys)
    except ValueError as error:
        raise ValueError(f"{name} {error}") from error


def hashes(data):
    return {key: hashlib.sha256(data[key]).hexdigest() for key in sorted(data) if key != "manifest.json"}


def schema_check(validator, value):
    error = next(validator.iter_errors(value), None)
    if error:
        raise ValueError(f"{error.json_path} {error.message}")


def inputs(data):
    models = {}
    for path in sorted(data):
        match = MODEL.fullmatch(path)
        if match:
            try:
                models[match[1]] = mapped(data[path].decode("utf-8-sig"))
            except ValueError as error:
                raise ValueError(f"{path} {error}") from error
    require(models, "models/<해석>/<모듈>.egl 누락")
    require(len({m["version"] for m in models.values()}) == 1, "EGL 언어 버전 혼합")
    units, facts, checks, progress = [decode(data, f) for f in
                                      ("source-map.jsonl", "facts.json", "checks.json", "progress.json")]
    require(isinstance(units, list) and isinstance(facts, list), "원문·사실 배열 필요")
    validate_links(units, facts, progress, models)
    schema_check(Draft202012Validator({"$defs": SCHEMA["$defs"], **SCHEMA["properties"]["checks"]}), checks)
    unique(checks, "questionId")
    ids = unique(units, "unitId")
    for q in checks:
        key = q["model"]
        require(key in models and q["interpretationId"] == key.split("/")[0], "질문 모델 불일치")
        require(set(q["unitIds"] + q["constraintUnitIds"]) <= ids.keys(), "질문 원문 불일치")
        if q["compare"]:
            require("strategy" not in q, "독립 탐색은 단일 모델 질문만 지원")
            left, right = q["compare"]
            require(left == key and right in models and left != right, "비교 모델 불일치")
            require(q["requiredWhen"] is None and not q.get("expectedCases") and not q["exclusive"],
                    "비교와 단일 모델 질문을 분리하세요")
    return dict(sourceMap=units, facts=facts, checks=checks, progress=progress), models


def validate_manifest(manifest, progress):
    schema_check(Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/manifest"},
                                      format_checker=FormatChecker()), manifest)
    span = manifest["requested"]
    require(span["start"] <= span["end"] <= manifest["pageCount"], "요청 범위 오류")
    intervals = sorted((p["start"], p["end"])
                       for key in ("done", "partial", "blocked", "pending") for p in progress[key])
    cursor = span["start"]
    for start, end in intervals:
        require(start == cursor and start <= end, "진행 구간 누락 또는 중복")
        cursor = end + 1
    require(cursor == span["end"] + 1, "요청 범위와 진행표 불일치")


def validate(data):
    source, models = inputs(data)
    manifest = decode(data, "manifest.json")
    result = dict(source, manifest=manifest, run=decode(data, "run.json"),
                  witnesses=decode(data, "witnesses.jsonl"), diagnostics=decode(data, "diagnostics.json"))
    schema_check(Draft202012Validator(SCHEMA, format_checker=FormatChecker()), result)
    require(("evidenceVersion" in manifest) == ("evidence.json" in data), "반례 근거 파일 불일치")
    require(hashes(data) == manifest["files"], "파일 목록 또는 해시 불일치")
    require(manifest["irOrigin"] == "parser" and not manifest["missing"], "파생 IR 또는 파일 누락")
    require(manifest["sourceId"] == source["progress"]["sourceId"], "원본 식별값 불일치")
    require(manifest["edition"] == next(iter(models.values()))["edition"], "판본 불일치")
    require(all(result["run"][k] == manifest[k] for k in ("runId", "toolVersion")), "실행 정보 불일치")
    require({p for p in data if p.startswith("ir/")} == {f"ir/{k}.json" for k in models}, "IR 목록 불일치")
    modern = next(iter(models.values()))["version"] == "0.2"
    require((manifest["toolVersion"] == MODERN) == modern, "도구와 EGL 판본 불일치")
    require(("locations.json" in data) == modern, "위치 목록 판본 불일치")
    index = {}
    require(manifest["formatVersion"] == ("0.3" if modern else "0.2"), "묶음 판본 불일치")
    for key, model in models.items():
        path = f"ir/{key}.json"
        if modern:
            ir = compile_source(data[f"models/{key}.egl"].decode("utf-8-sig"))
            index[key] = locations(ir, data[f"models/{key}.egl"])
            require(data[path] == canonical(ir), f"정규 IR 불일치 {key}")
        else:
            ir = decode(data, path)
            schema_check(IR, ir)
            require(ir == model, f"IR 불일치 {key}")
    if modern:
        require(data["locations.json"] == encode(index), "원문 위치 또는 IR 해시 불일치")
    validate_manifest(manifest, source["progress"])
    questions = unique(source["checks"], "questionId")
    runs = unique(result["run"]["checks"], "questionId")
    require(questions.keys() == runs.keys(), "검사 실행 목록 불일치")
    translation = None
    if "translationChecks" in source["progress"]:
        require(manifest["toolVersion"] in (VERSION, MODERN, legacy_version(source)), "번역 감사 버전 불일치")
        translation = inspect_translation(source["sourceMap"], source["progress"], models)
        require(data.get("translation-audit.json") == encode(translation), "번역 대조 재현 불일치")
    else:
        require("translation-audit.json" not in data, "번역 가정 없는 대조 결과")
    require(manifest["status"] == completion(source, models, list(runs.values()), translation), "처리 상태 불일치")
    findings = unique(result["diagnostics"], "findingId")
    witnesses = unique(result["witnesses"], "witnessId")
    units = unique(source["sourceMap"], "unitId")
    report = data["report.md"].decode("utf-8")
    for key, run in runs.items():
        question = questions[key]
        if question.get("strategy") == "independent":
            model = models[question["model"]]
            expected = check(model, question=question)
            total = 2 ** len(model["facts"]) if "cases" in expected else 0
            require(manifest["toolVersion"] in (VERSION, MODERN, legacy_version(source))
                    and run.get("domain") == expected.get("domain")
                    and run["status"] == expected["status"]
                    and run["stopReason"] == expected.get("reason")
                    and run["attempted"] == total and run["allowed"] == expected.get("cases", 0)
                    and "activationSha256" not in run, "독립 탐색 재현 불일치")
        else:
            require("domain" not in run, "독립 탐색 질문 없음")
        count = sum(d["questionId"] == key for d in findings.values())
        require(run["allowed"] + run["excluded"] == run["attempted"], "사건 수 불일치")
        require(run["findingCount"] == (count if run["status"] == "ENUMERATED" else None),
                "진단 수 불일치")
    for row in [*findings.values(), *witnesses.values()]:
        qid = row["questionId"]
        require(qid in questions, "알 수 없는 질문")
        q = questions[qid]
        model = models[q["model"]]
        rule_ids = {r["id"] for r in model["rules"]}
        if "findingId" in row:
            require(row["interpretationId"] == q["interpretationId"] and set(row["unitIds"]) <= units.keys()
                    and set(row["ruleIds"]) <= rule_ids and row["findingId"] in report, "진단 참조 불일치")
            require(all(w in witnesses and witnesses[w]["questionId"] == qid for w in row["evidenceIds"]),
                    "증거 참조 불일치")
        else:
            require(row["input"].keys() == model["facts"].keys() and row["witnessId"] in report
                    and set(row["active"] + row["excluded"]) == rule_ids, "반례 참조 불일치")
    return manifest, source, models


def pack(data, destination):
    require(destination.suffix == ".zip", "ZIP 확장자 필요")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(data):
            archive.writestr(name, data[name])


TYPED_INPUTS = {"typed.json", "source-map.jsonl", "model.egl", "case.json"}
TYPED_OUTPUTS = OUTPUTS | {"ir.json", "trace.json"}
TYPED_SCHEMA = Draft202012Validator(json.loads((ROOT / "schema/typed.schema.json").read_bytes()))


def typed_snapshot(root, bundle=False):
    """Read a flat 0.4 folder once. Never follow links or ignore extra artifacts."""
    root = checked_path(root)
    names = {p.name for p in root.iterdir()}
    needed = TYPED_INPUTS | TYPED_OUTPUTS if bundle else TYPED_INPUTS
    optional = {"evidence.json"} if bundle else set()
    if bundle and "delivery.json" in names:
        needed = needed | {"delivery.json"}
        optional.add("candidate.egl")
    if "context.json" in names:
        needed = needed | {"context.json"}
        if bundle:
            needed = needed | {"context-review.json"}
    require(needed <= names <= needed | optional, "0.4 묶음 파일 목록 오류")
    data = {}
    for name in sorted(names):
        path = root / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"일반 파일 필요 {name}")
        data[name] = path.read_bytes()
    return data


def typed_inputs(data):
    if __package__:
        from .source_map import validate_schema
    else:
        from source_map import validate_schema
    meta = decode(data, "typed.json")
    schema_check(TYPED_SCHEMA, meta)
    require(meta["inputs"] == hashes({k: v for k, v in data.items() if k != "typed.json"}),
            "0.4 입력 해시 불일치")
    units = decode(data, "source-map.jsonl")
    validate_schema(units, "unit")
    index = unique(units, "unitId")
    require(index, "원문 대응표 필요")
    for uid, row in index.items():
        require(row["pages"]["start"] <= row["pages"]["end"], f"{uid} 원문 쪽 역전")
        expected = [] if row["excludedReason"] else [meta["interpretationId"]]
        require(row["interpretationIds"] == expected, f"{uid} 해석 불일치")
    case = decode(data, "case.json")
    require(isinstance(case, dict), "지정 사건 객체 필요")
    return meta, index, case
