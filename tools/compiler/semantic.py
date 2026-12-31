"""Resolve the syntax tree into a typed, topologically ordered Boolean graph."""
import json
from pathlib import Path
import re
from .frontend import header, declarations

if __package__ == "compiler":
    from egl_parser import MODES, name
    from schema_support import Draft202012Validator
else:
    from ..egl_parser import MODES, name
    from ..schema_support import Draft202012Validator

SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "schema/ir-v2.schema.json").read_bytes())
VALIDATOR = Draft202012Validator(SCHEMA)


def identifier(t):
    try:
        return name(t.text)
    except ValueError as error:
        t.fail(str(error))


def compile_source(src):
    version, edition = header(src)
    facts, nodes, constraints, rules = [], [], [], []
    symbols, ids = {}, set()

    def bind(expr):
        t = expr.token
        node = dict(type="boolean", at=t.loc())
        if expr.children:
            node.update(op=t.text, args=[bind(a) for a in expr.children])
        else:
            if identifier(t) not in symbols:
                t.fail(f"COM-004 미정의 사실 {t.text}")
            node.update(op="FACT", fact=symbols[t.text])
        nodes.append(node)
        return len(nodes)-1

    for token, value in declarations(src, version):
        if token.text == "사실":
            key, definition = value
            if identifier(key) in symbols:
                key.fail("사실 중복")
            symbols[key.text] = len(facts)
            facts.append(dict(name=key.text, type="boolean", definition=definition.text, at=key.loc()))
        elif token.text == "제약":
            constraints.append(bind(value))
        else:
            rid, scope, actor, guard, exc, mode, action, ref = value
            if identifier(rid) in ids:
                rid.fail("규칙 ID 중복")
            ids.add(rid.text)
            if mode.text not in MODES:
                mode.fail("양태 오류")
            if mode.text == "필요" and action.text not in symbols:
                action.fail("필요 요건 사실 미선언")
            anchors = list(dict.fromkeys(re.findall(r"\bS[0-9]+\b", ref.text, re.ASCII)))
            if not ref.text or (version == "0.2" and not anchors):
                ref.fail("원문 근거 필요 (0.2는 S번호 필수)")
            rules.append(dict(id=rid.text, at=rid.loc(), scope=identifier(scope), actor=identifier(actor),
                              when=bind(guard), unless=bind(exc) if exc else None,
                              mode=mode.text, action=identifier(action), source=ref.text,
                              sourceAt=ref.loc(), unitIds=anchors))
    if not rules:
        raise ValueError(f"{max(1, len(src.splitlines()))}행 1열 SYN-002 규칙 없음")
    ir = dict(irVersion="2", languageVersion=version, edition=edition, facts=facts, nodes=nodes,
              constraints=constraints, rules=rules)
    error = next(VALIDATOR.iter_errors(ir), None)
    if error:
        raise ValueError(f"{error.json_path} {error.message}")
    return ir


def lower(ir):
    """Project the compiled Boolean graph onto the existing verification engine."""
    names = {f["name"]: f["definition"] for f in ir["facts"]}
    tree = []
    for node in ir["nodes"]:
        if node["op"] == "FACT":
            tree.append(ir["facts"][node["fact"]]["name"])
        else:
            tree.append({node["op"]: [tree[i] for i in node["args"]]})
    rules = []
    for r in ir["rules"]:
        fields = {k: r[k] for k in ("id", "scope", "actor", "mode", "action", "source")}
        rules.append(dict(fields, line=r["at"]["line"], when=tree[r["when"]],
                          unless=None if r["unless"] is None else tree[r["unless"]]))
    return dict(version=ir["languageVersion"], edition=ir["edition"], facts=names, rules=rules,
                constraints=[tree[i] for i in ir["constraints"]])
