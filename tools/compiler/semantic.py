"""Resolve the syntax tree into a typed, topologically ordered Boolean graph."""
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re
from .modalities import MODES as MODAL_MODES
from .deadlines import calendar_data, deadline_data
from .frontend import header, declarations, Token, Expr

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


def provenance(ref, version):
    anchors = list(dict.fromkeys(re.findall(r"\bS[0-9]+\b", ref.text, re.ASCII)))
    if not ref.text or (version == "0.2" and not anchors):
        ref.fail("원문 근거 필요 (0.2는 S번호 필수)")
    return dict(source=ref.text, sourceAt=ref.loc(), unitIds=anchors)


def datatype(kind):
    if kind is None or kind.text == "논리":
        return dict(type="boolean")
    if kind.text == "날짜":
        return dict(type="date")
    if kind.text == "정수":
        return dict(type="integer")
    if kind.text.startswith("열거(") and kind.text.endswith(")"):
        choices = kind.text[3:-1].split(",")
        if len(set(choices)) < 2 or len(set(choices)) != len(choices):
            kind.fail("서로 다른 열거값 2개 이상 필요")
        try:
            return dict(type="enum", choices=[name(x) for x in choices])
        except ValueError:
            kind.fail("열거값 식별자 오류")
    kind.fail("지원하지 않는 타입")


def equality(fact, literal):
    if fact["type"] == "integer" and re.fullmatch(r"-?[0-9]+", literal.text):
        try:
            return int(literal.text)
        except ValueError:
            literal.fail("정수 범위 오류")
    if literal.text in fact.get("choices", []):
        return literal.text
    literal.fail("비교값 타입 또는 열거 범위 오류")


def dependencies(expr):
    if not expr.children:
        yield expr.token.text
    elif not expr.binding:  # Quantifier bodies can only read bound fields.
        for child in expr.children:
            yield from dependencies(child)


def ordered(rows, inputs):
    """Resolve declarations first and compile one node per derived conclusion."""
    conclusions = {}
    consumers = []
    for token, value in rows:
        if token.text == "도출":
            target = identifier(value[2])
            conclusions.setdefault(target, []).append(value)
        elif token.text in ("규칙", "제약"):
            consumers.append((token, value))
        else:
            yield token, value
    graph = TopologicalSorter()
    for target in sorted(conclusions):
        clauses = conclusions[target]
        if target in inputs:
            clauses[0][2].fail("도출 사실과 입력 이름 충돌")
        clauses.sort(key=lambda c: c[0].text)
        refs = {key for clause in clauses for key in dependencies(clause[4])}
        graph.add(target, *sorted(refs & conclusions.keys()))
    try:
        order = list(graph.static_order())
    except CycleError as error:
        cycle = error.args[1]
        conclusions[cycle[0]][0][2].fail("순환 도출 " + " → ".join(cycle))
    for target in order:
        clauses = conclusions[target]
        rid = clauses[0][0]
        yield Token("도출", rid.line, rid.column), clauses
    yield from consumers


def exception_links(rows, rules):
    """Validate the target forest and emit parent edges before child edges."""
    by_id = {r["id"]: r for r in rules}
    links, locations = {}, {}
    graph = TopologicalSorter()
    for token, (child, parent, ref) in rows:
        for key in (child, parent):
            if identifier(key) not in by_id:
                key.fail("대상 규칙 미선언 " + key.text)
        c, p = child.text, parent.text
        if c in links:
            child.fail("예외 대상 중복")
        if any(by_id[c][k] != by_id[p][k] for k in ("scope", "actor", "action")):
            parent.fail("예외의 범위·주체·행위 불일치")
        if any(by_id[c].get(k) != by_id[p].get(k) for k in ("target", "time")):
            parent.fail("예외의 대상·시점 불일치")
        basis = (dict(source="-", sourceAt=ref.loc(), unitIds=[]) if ref.text == "-"
                 else provenance(ref, "0.2"))
        links[c] = dict(kind=token.text, rule=c, target=p, scope=by_id[p]["scope"],
                        actor=by_id[p]["actor"], action=by_id[p]["action"], at=child.loc(), **basis)
        locations[c] = child
    for c in sorted(links):
        graph.add(c, links[c]["target"])
    try:
        order = list(graph.static_order())
    except CycleError as error:
        cycle = error.args[1]
        locations[cycle[0]].fail("순환 우선관계 " + " → ".join(cycle))
    result = []
    for c in order:
        if c not in links:
            continue
        link = links[c]
        parent = links.get(link["target"])
        if link["kind"] == "예외" and parent:
            locations[c].fail("예외 대상은 원칙 규칙이어야 합니다")
        if link["kind"] == "재예외" and (not parent or parent["kind"] != "예외"):
            locations[c].fail("재예외 대상은 예외 규칙이어야 합니다")
        result.append(link)
    return result


PROCEDURE = {"상태": "states", "사건": "events", "초기": "initial", "종료": "finals", "전이": "transitions"}


def procedure_graph(rows, bind, ids):
    graph = {key: [] for key in PROCEDURE.values()}
    seen = {key: set() for key in graph}
    for token, parts in rows:
        kind = PROCEDURE[token.text]
        key, *rest, ref = parts
        label = identifier(key)
        if label in seen[kind] or (kind == "transitions" and label in ids):
            key.fail("절차 식별자 중복")
        seen[kind].add(label)
        item = dict(id=label, at=key.loc(), **provenance(ref, "0.2"))
        if kind == "transitions":
            start, event, end, guard = rest
            item.update(start=identifier(start), event=identifier(event), end=identifier(end),
                        when=bind(guard, None) if guard else None)
        graph[kind].append(item)
    if len(graph["initial"]) != 1 or not graph["finals"]:
        rows[0][0].fail("초기 상태 하나와 종료 상태 한 개 이상 필요")
    graph["initial"] = graph["initial"][0]
    for token, parts in rows:
        if token.text in ("초기", "종료") and parts[0].text not in seen["states"]:
            parts[0].fail("미선언 상태")
        if token.text == "전이":
            _, start, event, end, _, _ = parts
            for state in (start, end):
                if state.text not in seen["states"]:
                    state.fail("미선언 상태")
            if start.text in seen["finals"]:
                start.fail("종료 상태에서 전이할 수 없습니다")
            if event.text not in seen["events"]:
                event.fail("미선언 사건")
    return graph


def compile_source(src):
    version, edition = header(src)
    facts, nodes, constraints, rules = [], [], [], []
    symbols, ids = {}, set()

    objects = {}
    groups = {}
    calendars, deadlines = {}, {}
    temporal = set()
    derived, acts = {}, {}
    rows = list(declarations(src, version))
    procedure = [(t, v) for t, v in rows if t.text in PROCEDURE]
    rows = [(t, v) for t, v in rows if t.text not in PROCEDURE]
    modal = version == "0.2" and any(t.text == "규칙" and (v[-1] or v[5].text == "면제")
                                     for t, v in rows)
    explicit = modal and any(t.text == "규칙" and v[-1] for t, v in rows)
    exceptions = [(t, v) for t, v in rows if t.text in ("예외", "재예외")]
    rows = [(t, v) for t, v in rows if t.text not in ("예외", "재예외")]
    inference = any(t.text in ("도출", "행위") for t, _ in rows)
    targets = {v[2].text for t, v in rows if t.text == "도출"}

    def resolve(t, scope):
        if t.text not in symbols:
            t.fail(f"COM-004 미정의 사실 {t.text}")
        index = symbols[t.text]
        if t.text in acts and scope is not None and acts[t.text]["scope"] != scope:
            t.fail("규칙 범위 밖 실제 행위")
        owner = facts[index].get("objectId")
        if owner and scope is not None and owner not in (scope, objects.get(scope, {}).get("parent")):
            t.fail("규칙 범위 밖 객체 필드")
        return index

    def quantify(expr, scope, node):
        group, variable, *comparison = expr.binding
        if group.text not in groups:
            group.fail("미선언 집합")
        data = groups[group.text]
        if scope is not None and scope != data["owner"]:
            group.fail("규칙 범위 밖 집합")
        var = identifier(variable)
        if var in targets or var in temporal or var in objects or var in symbols or var in groups:
            variable.fail("변수와 기존 이름 충돌")
        node.update(op=expr.token.text, group=group.text, variable=var, args=[])
        if comparison:
            op, bound = comparison
            if not re.fullmatch(r"[0-9]+", bound.text):
                bound.fail("COUNT 경계는 음이 아닌 정수 필요")
            try:
                node.update(comparator=op.text, threshold=int(bound.text))
            except ValueError:
                bound.fail("COUNT 경계 범위 오류")

        # Only bound field paths are legal inside the predicate. Check the
        # path even for an empty set, where there is no concrete field type.
        signatures = {}

        def expand(term, member):
            t = term.token
            if len(nodes) >= 100000:
                t.fail("수량자 전개 노드 한도 초과")
            if term.binding:
                t.fail("중첩 수량자 미지원")
            if term.children:
                args = [expand(a, member) for a in term.children]
                if member is not None:
                    nodes.append(dict(op=t.text, type="boolean", at=t.loc(), args=args))
                    return len(nodes)-1
                return t.text + "(" + ",".join(args) + ")"
            prefix, _, field = t.text.partition(".")
            if prefix != var or not field:
                t.fail("수량자 변수의 필드만 허용")
            identifier(Token(field, t.line, t.column+len(var)+1))
            if member is None:
                if term.literal and not re.fullmatch(r"-?[0-9]+", term.literal.text):
                    identifier(term.literal)
                return t.text + (term.comparator + term.literal.text if term.literal else "")
            path = Token(member+"."+field, t.line, t.column)
            fact = facts[resolve(path, member)]
            signature = (fact["type"], fact.get("choices"), fact["expert"])
            if signatures.setdefault(field, signature) != signature:
                t.fail("집합 필드 타입 또는 판단 방식 불일치")
            return bind(Expr(path, literal=term.literal, comparator=term.comparator), member)

        predicate = expr.children[0]
        # Preserve the predicate for replay even when no member can be expanded.
        node["predicate"] = expand(predicate, None)
        for member in data["members"]:
            node["args"].append(expand(predicate, member))

    def premises(root):
        # Existing nodes are shared only at DERIVE boundaries.
        refs = set()
        pending = [root]
        while pending:
            item = nodes[pending.pop()]
            if item["op"] == "DERIVE":
                refs.add(item["name"])
            elif "fact" in item:
                refs.add(facts[item["fact"]]["name"])
                if item["op"] == "DUE":
                    refs.add(facts[deadlines[item["deadline"]]["start"]]["name"])
            else:
                pending.extend(item["args"])
        return sorted(refs)

    def bind(expr, scope=None):
        t = expr.token
        node = dict(type="boolean", at=t.loc())
        if expr.binding:
            quantify(expr, scope, node)
        elif t.text in derived and not expr.children:
            index = derived[t.text]
            if scope is not None and scope != nodes[index]["scope"]:
                t.fail("규칙 범위 밖 도출 사실")
            if expr.literal:
                t.fail("도출 사실은 논리값입니다")
            return index
        elif expr.children:
            node.update(op=t.text, args=[bind(a, scope) for a in expr.children])
        else:
            index = resolve(t, scope)
            fact = facts[index]
            if expr.literal:
                if version != "0.2":
                    t.fail("0.2 비교식 필요")
                if fact["type"] == "date":
                    deadline = deadlines.get(expr.literal.text)
                    if deadline is None:
                        expr.literal.fail("선언된 기한 필요")
                    origin = facts[deadline["start"]]
                    resolve(Token(origin["name"], t.line, t.column), scope)
                    node.update(op="DUE", fact=index, comparator=expr.comparator, deadline=deadline["id"])
                elif expr.comparator != "=":
                    if fact["type"] != "integer":
                        t.fail("대소 비교에는 정수 필요")
                    node.update(op="CMP", fact=index, comparator=expr.comparator,
                                value=equality(fact, expr.literal))
                else:
                    node.update(op="EQ", fact=index, value=equality(fact, expr.literal))
            elif fact["type"] != "boolean":
                t.fail("논리값 필요. 비논리 타입은 비교식 필요")
            else:
                node.update(op="FACT", fact=index)
        nodes.append(node)
        return len(nodes)-1

    for token, value in (ordered(rows, symbols) if inference else rows):
        if token.text == "행위":
            key, scope, actor, action, ref = value
            label = identifier(key)
            if label in symbols or label in objects or label in groups or label in temporal:
                key.fail("행위 사실 중복")
            acts[label] = dict(name=label, scope=identifier(scope), actor=identifier(actor),
                               action=identifier(action), at=key.loc(), **provenance(ref, version))
            symbols[label] = len(facts)
            facts.append(dict(name=label, type="boolean", definition=action.text, at=key.loc()))
        elif token.text == "도출":
            target = value[0][2]
            label = target.text
            if label in symbols or label in objects or label in groups or label in temporal:
                target.fail("도출 사실과 입력 또는 기존 이름 충돌")
            clauses = []
            owner = identifier(value[0][1])
            for rid, scope, key, sign, guard, ref in value:
                if identifier(rid) in ids:
                    rid.fail("도출 ID 중복")
                ids.add(rid.text)
                if scope.text != owner:
                    scope.fail("동일 도출 사실의 범위 불일치")
                if sign.text not in ("참", "거짓"):
                    sign.fail("참 또는 거짓 필요")
                root = bind(guard, owner)
                clauses.append(dict(id=rid.text, when=root, conclusion=sign.text == "참",
                                    dependencies=premises(root), at=rid.loc(),
                                    **provenance(ref, version)))
            derived[label] = len(nodes)
            nodes.append(dict(op="DERIVE", name=label, type="boolean", scope=owner,
                              clauses=clauses, at=target.loc()))
        elif token.text in ("달력", "기한"):
            parts, ref = value
            key = parts[0]
            ident = identifier(key)
            if ident in temporal or ident in groups or ident in objects or ident in symbols:
                key.fail("달력 또는 기한 ID 중복")
            temporal.add(ident)
            meta = dict(id=ident, at=key.loc(), **provenance(ref, version))
            if token.text == "달력":
                calendars[ident] = dict(meta, **calendar_data(parts[1:]))
            else:
                start = resolve(parts[1], None)
                if facts[start]["type"] != "date":
                    parts[1].fail("기산일은 날짜 타입 필요")
                deadlines[ident] = dict(meta, start=start, **deadline_data(parts[2:], calendars))
        elif token.text == "집합":
            (key, owner, flag, listing), ref = value
            gid = identifier(key)
            if gid in temporal or gid in groups or gid in objects or gid in symbols:
                key.fail("집합 ID 중복")
            if objects.get(owner.text, {}).get("kind") != "출원":
                owner.fail("집합의 소속 출원 필요")
            if flag.text not in ("완전", "불완전"):
                flag.fail("완전 또는 불완전 표시 필요")
            members = [] if listing.text == "-" else listing.text.split(",")
            if len(set(members)) != len(members):
                listing.fail("집합 원소 중복")
            for member in members:
                if objects.get(member, {}).get("parent") != owner.text:
                    listing.fail(f"소속 청구항 필요 {member}")
            groups[gid] = dict(id=gid, owner=owner.text, complete=flag.text == "완전",
                               members=members, at=key.loc(), **provenance(ref, version))
        elif token.text == "객체":
            parts, ref = value
            key, category = parts[:2]
            oid = identifier(key)
            if oid in temporal or oid in objects or oid in symbols or oid in groups:
                key.fail("객체 ID 중복")
            obj = dict(id=oid, kind=category.text, at=key.loc(), **provenance(ref, version))
            if category.text == "청구항" and len(parts) == 3:
                parent = parts[2]
                if objects.get(parent.text, {}).get("kind") != "출원":
                    parent.fail("선언된 소속 출원 필요")
                obj["parent"] = parent.text
            elif category.text != "출원" or len(parts) != 2:
                category.fail("출원 또는 청구항과 소속 출원 필요")
            objects[oid] = obj
        elif token.text in ("사실", "필드", "판단"):
            key, kind, definition, ref = value
            fact = dict(name=key.text, definition=definition.text, at=key.loc(), **datatype(kind))
            if ref:
                oid, _, field = key.text.partition(".")
                if oid not in objects:
                    key.fail("선언된 객체 필요")
                try:
                    name(field)
                except ValueError:
                    key.fail("객체.필드 형식 필요")
                fact.update(objectId=oid, field=field, expert=token.text == "판단",
                            **provenance(ref, version))
            else:
                identifier(key)
            if key.text in temporal or key.text in symbols or key.text in objects or key.text in groups:
                key.fail("사실 중복")
            symbols[key.text] = len(facts)
            facts.append(fact)
        elif token.text == "제약":
            constraints.append(bind(value))
        else:
            rid, scope, actor, guard, exc, mode, action, ref, context = value
            if identifier(rid) in ids:
                rid.fail("규칙 ID 중복")
            ids.add(rid.text)
            if mode.text not in MODES and not (modal and mode.text == "면제"):
                mode.fail("양태 오류")
            if mode.text == "필요":
                if action.text not in symbols:
                    action.fail("필요 요건 사실 미선언")
                if facts[resolve(action, scope.text)]["type"] != "boolean":
                    action.fail("필요 요건은 논리 타입이어야 합니다")
            else:
                identifier(action)
            extra = {}
            if context:
                direction, target, time = context
                if direction.text not in ("작위", "부작위"):
                    direction.fail("작위 또는 부작위 필요")
                if mode.text not in MODAL_MODES and direction.text == "부작위":
                    direction.fail("이 양태는 부작위 미지원")
                extra = dict(direction=direction.text, target=identifier(target), time=identifier(time))
            elif explicit and mode.text in MODAL_MODES:
                mode.fail("비교 양태의 대상·시점을 모두 명시하세요")
            elif modal:
                extra = dict(direction="작위", target=scope.text, time="-")
            rules.append(dict(id=rid.text, at=rid.loc(), scope=identifier(scope), actor=identifier(actor),
                              when=bind(guard, scope.text), unless=bind(exc, scope.text) if exc else None,
                              mode=mode.text, action=action.text, **extra, **provenance(ref, version)))
    if not rules and not procedure:
        raise ValueError(f"{max(1, len(src.splitlines()))}행 1열 SYN-002 규칙 없음")
    ir = dict(irVersion="2", languageVersion=version, edition=edition, facts=facts, nodes=nodes,
              constraints=constraints, rules=rules)
    if objects or any(f["type"] != "boolean" for f in facts):
        ir.update(irVersion="2.1", objects=list(objects.values()))
    if groups:
        ir.update(irVersion="2.2", sets=list(groups.values()))
    if (temporal or any(f["type"] == "date" for f in facts)
            or any(n["op"] == "CMP" for n in nodes)):
        ir.update(irVersion="2.3", sets=list(groups.values()), calendars=list(calendars.values()),
                  deadlines=list(deadlines.values()))
    if inference or exceptions or modal or procedure:
        ir.update(irVersion="2.4", objects=list(objects.values()), sets=list(groups.values()),
                  calendars=list(calendars.values()), deadlines=list(deadlines.values()),
                  acts=list(acts.values()))
    if exceptions:
        ir.update(irVersion="2.5", exceptions=exception_links(exceptions, rules))
    if modal:
        ir.update(irVersion="2.6", exceptions=ir.get("exceptions", []))
    if procedure:
        ir.update(irVersion="2.7", modal=modal, exceptions=ir.get("exceptions", []),
                  procedure=procedure_graph(procedure, bind, ids))
    error = next(VALIDATOR.iter_errors(ir), None)
    if error:
        raise ValueError(f"{error.json_path} {error.message}")
    return ir


def lower(ir):
    """Project the compiled Boolean graph onto the existing verification engine."""
    if ir["irVersion"] != "2":
        raise ValueError("타입 모델은 논리 전용 경로로 변환할 수 없습니다")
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
