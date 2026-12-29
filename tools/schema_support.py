"""Prefer jsonschema. Offline mode accepts only the keywords used by our bundled schemas."""
from datetime import date
import json
import re
from typing import NamedTuple


class Problem(NamedTuple):
    json_path: str
    message: str


KEYWORDS = set("""
$schema $defs $ref title description type enum const format if then oneOf anyOf allOf not
properties required propertyNames additionalProperties minProperties
minItems maxItems items uniqueItems minimum minLength pattern
""".split())
TYPES = {"string": str, "object": dict, "array": list, "integer": int, "null": type(None), "boolean": bool}


class KitValidator:
    """Small fail-closed subset for trusted LOGICA schema files, not user schemas."""

    def __init__(self, schema, format_checker=None):
        self.schema = schema
        self.dates = format_checker is not None
        self._supported(schema)

    def _supported(self, node):
        unknown = node.keys() - KEYWORDS
        if unknown or node.get("format", "date") != "date" or node.get("type", "object") not in TYPES:
            raise ValueError(f"오프라인 미지원 스키마 {sorted(unknown)}")
        if "$ref" in node and not re.fullmatch(r"#/\$defs/\w+", node["$ref"]):
            raise ValueError("내부 정의 참조만 허용")
        for key in ("properties", "$defs"):
            for child in node.get(key, {}).values():
                self._supported(child)
        for key in ("propertyNames", "not", "if", "then", "items", "additionalProperties"):
            if isinstance(node.get(key), dict):
                self._supported(node[key])
        for key in ("oneOf", "anyOf", "allOf"):
            for child in node.get(key, []):
                self._supported(child)

    def iter_errors(self, value):
        error = self._error(self.schema, value, "$")
        if error:
            yield error

    def _error(self, node, value, path):
        def issue(reason):
            return Problem(path, reason)

        def valid(branch):
            return self._error(branch, value, path) is None

        if "$ref" in node:
            failure = self._error(self.schema["$defs"][node["$ref"].split("/")[-1]], value, path)
            if failure:
                return failure
        if "type" in node and type(value) is not TYPES[node["type"]]:
            return issue(node["type"] + " 필요")
        if "enum" in node and not any(type(v) is type(value) and v == value for v in node["enum"]):
            return issue("허용값 아님")
        if "const" in node and (type(value) is not type(node["const"]) or value != node["const"]):
            return issue("고정값 불일치")
        if "not" in node and valid(node["not"]):
            return issue("금지값")
        if "if" in node and valid(node["if"]) and not valid(node["then"]):
            return issue("조건부 필드 오류")
        if "oneOf" in node and sum(map(valid, node["oneOf"])) != 1:
            return issue("oneOf 불일치")
        if "anyOf" in node and not any(map(valid, node["anyOf"])):
            return issue("anyOf 불일치")
        if "allOf" in node and not all(map(valid, node["allOf"])):
            return issue("allOf 불일치")
        if isinstance(value, dict):
            missing = set(node.get("required", [])) - value.keys()
            if missing or len(value) < node.get("minProperties", 0):
                return issue(f"필수 항목 누락 {sorted(missing)}")
            for key, item in value.items():
                if "propertyNames" in node and self._error(node["propertyNames"], key, path) is not None:
                    return issue(f"잘못된 이름 {key}")
                field = node.get("properties", {}).get(key, node.get("additionalProperties", True))
                if field is False:
                    return issue(f"추가 항목 {key}")
                if field is not True:
                    failure = self._error(field, item, f"{path}.{key}")
                    if failure:
                        return failure
        elif isinstance(value, list):
            if not node.get("minItems", 0) <= len(value) <= node.get("maxItems", len(value)):
                return issue("배열 길이 오류")
            if node.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in value}) != len(value):
                return issue("배열 항목 중복")
            if "items" in node:
                for i, item in enumerate(value):
                    failure = self._error(node["items"], item, f"{path}[{i}]")
                    if failure:
                        return failure
        elif isinstance(value, str):
            if len(value) < node.get("minLength", 0) or ("pattern" in node and not re.search(node["pattern"], value)):
                return issue("문자열 형식 오류")
            if self.dates and node.get("format") == "date":
                try:
                    if date.fromisoformat(value).isoformat() != value:
                        return issue("날짜 형식 오류")
                except ValueError:
                    return issue("날짜 오류")
        elif type(value) is int and "minimum" in node and value < node["minimum"]:
            return issue("최솟값 미만")
        return None


try:
    from jsonschema import Draft202012Validator, FormatChecker
except ModuleNotFoundError as exc:
    if exc.name != "jsonschema":
        raise
    Draft202012Validator = KitValidator
    FormatChecker = object
