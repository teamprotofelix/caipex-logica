"""EGL syntax tree with one-based Unicode character positions."""
from dataclasses import dataclass
import re

if __package__ == "compiler":
    from egl_parser import NAME
else:
    from ..egl_parser import NAME


@dataclass(frozen=True)
class Token:
    text: str
    line: int
    column: int

    def loc(self):
        return dict(line=self.line, column=self.column)

    def fail(self, message):
        raise ValueError(f"{self.line}행 {self.column}열 {message}")


@dataclass(frozen=True)
class Expr:
    token: Token
    children: tuple = ()
    literal: Token | None = None
    binding: tuple = ()
    comparator: str = "="


def expression(field):
    tokens = [Token(m[0], field.line, field.column + m.start())
              for m in re.finditer(NAME + r"(?:\." + NAME + r")?|-?[0-9]+|>=|<=|\S", field.text)]
    end = Token("", field.line, field.column + len(field.text))
    stream = iter(tokens)
    current = next(stream, end)

    def take(expected=None):
        nonlocal current
        t = current
        if not t.text or (expected and t.text != expected):
            t.fail(f"{expected} 필요" if expected else "미완성 조건")
        current = next(stream, end)
        return t

    def read(depth):
        if depth > 40:
            current.fail("중첩 한도 초과")
        t = take()
        if t.text in ("FORALL", "EXISTS", "COUNT") and current.text == "(":
            take("(")
            group = take()
            take(",")
            variable = take()
            take(",")
            predicate = read(depth+1)
            take(")")
            binding = (group, variable)
            if t.text == "COUNT":
                if current.text not in ("=", "<", ">", "<=", ">="):
                    current.fail("COUNT 비교 연산자 필요")
                binding += (take(), take())
            return Expr(t, (predicate,), binding=binding)
        if t.text not in ("ALL", "ANY", "NOT"):
            if current.text in ("=", "<", "<=", ">", ">="):
                op = take()
                return Expr(t, literal=take(), comparator=op.text)
            return Expr(t)
        take("(")
        args = [read(depth+1)]
        while current.text == ",":
            take(",")
            args.append(read(depth+1))
        take(")")
        if (t.text == "NOT") != (len(args) == 1):
            t.fail("연산자 인수 개수 오류")
        return Expr(t, tuple(args))

    tree = read(0)
    if current.text:
        current.fail("SYN-003 잔여 토큰")
    return tree


def lines(src):
    for i, line in enumerate(src.splitlines(), 1):
        if line.strip() and not line.lstrip().startswith("#"):
            yield Token(line.strip(), i, len(line)-len(line.lstrip())+1)


def fields(t, n, message, rest=False):
    words = list(re.finditer(r"\S+", t.text))
    if len(words) < n or (not rest and len(words) > n):
        t.fail(message)
    return [Token(t.text[m.start():] if rest and i == n-1 else m[0], t.line, t.column+m.start())
            for i, m in enumerate(words[:n])]


def header(src):
    t = next(lines(src), Token("", 1, 1))
    keyword, version, edition = fields(t, 3, "EGL 버전 판본 필요", rest=True)
    if keyword.text != "EGL":
        keyword.fail("EGL 헤더 필요")
    if version.text not in ("0.1", "0.2"):
        version.fail("지원하지 않는 EGL 버전")
    return version.text, edition.text


def declarations(src, version):
    source = lines(src)
    next(source)
    for line in source:
        keyword, body = fields(line, 2, "선언 내용 필요", rest=True)
        ref = None
        if version == "0.2" and keyword.text in ("상태", "사건", "초기", "종료", "전이"):
            parts = []
            offset = body.column
            for raw in body.text.split("|"):
                parts.append(Token(raw.strip(), line.line, offset+len(raw)-len(raw.lstrip())))
                offset += len(raw)+1
            if keyword.text == "전이":
                if len(parts) != 3:
                    body.fail("전이 ID 출발 사건 도착 | 조건 | 근거 필요")
                head, guard, ref = parts
                yield keyword, (*fields(head, 4, "전이 ID 출발 사건 도착 필요"),
                                None if guard.text == "-" else expression(guard), ref)
            else:
                if len(parts) != 2:
                    body.fail("절차 식별자와 근거 필요")
                yield keyword, (parts[0], parts[1])
            continue
        if version == "0.2" and keyword.text in ("객체", "필드", "판단", "집합", "달력", "기한", "행위", "예외", "재예외"):
            parts = body.text.split("|")
            if len(parts) != 2:
                body.fail("선언과 근거를 |로 구분하세요")
            left, right = parts
            ref = Token(right.strip(), line.line, body.column+len(left)+1+len(right)-len(right.lstrip()))
            body = Token(left.strip(), line.line, body.column)
            if keyword.text in ("예외", "재예외"):
                yield keyword, (*fields(body, 2, "예외 규칙 ID와 대상 ID 필요"), ref)
                continue
            if keyword.text == "행위":
                yield keyword, (*fields(body, 4, "행위 사실명 범위 주체 행위명 필요"), ref)
                continue
            if keyword.text in ("달력", "기한"):
                count = 6 if keyword.text == "달력" else 9
                yield keyword, (fields(body, count, "선언 항목 수 오류. 미지정 정책은 - 사용"), ref)
                continue
            if keyword.text == "집합":
                yield keyword, (fields(body, 4, "집합 ID 출원 완전성 구성원 필요"), ref)
                continue
            if keyword.text == "객체":
                count = 3 if len(body.text.split()) == 3 else 2
                yield keyword, (fields(body, count, "객체 선언 오류"), ref)
                continue
        if keyword.text == "사실" or ref is not None:
            key, definition = fields(body, 2, "사실명과 정의 필요", rest=True)
            kind = None
            if version == "0.2" and definition.text.startswith(":"):
                sep, kind, definition = fields(definition, 3, ": 타입 정의 필요", rest=True)
                if sep.text != ":":
                    sep.fail("타입 구분자 오류")
            elif ref is not None:
                key.fail("필드 타입 필요")
            yield keyword, (key, kind, definition, ref)
        elif keyword.text == "제약":
            yield keyword, expression(body)
        elif keyword.text == "규칙" or (version == "0.2" and keyword.text == "도출"):
            parts = []
            offset = body.column
            for raw in body.text.split("|"):
                parts.append(Token(raw.strip(), line.line, offset+len(raw)-len(raw.lstrip())))
                offset += len(raw)+1
            if keyword.text == "도출":
                if len(parts) != 3:
                    body.fail("도출은 조건과 근거 포함 3개 필드 필요")
                head, guard, ref = parts
                yield keyword, (*fields(head, 4, "도출 ID 범위 사실명 참·거짓 필요"), expression(guard), ref)
                continue
            if len(parts) != 5:
                body.fail("규칙은 근거 포함 5개 필드 필요")
            head, guard, exc, effect, ref = parts
            rid, scope, actor = fields(head, 3, "규칙 ID 범위 주체 필요")
            context = None
            if version == "0.2" and len(effect.text.split()) > 2:
                mode, direction, action, target, time = fields(effect, 5, "양태 작위·부작위 행위 대상 시점 필요")
                context = (direction, target, time)
            else:
                mode, action = fields(effect, 2, "양태 행위 필요")
            yield keyword, (rid, scope, actor, expression(guard),
                            None if exc.text == "-" else expression(exc), mode, action, ref, context)
        else:
            keyword.fail("알 수 없는 선언")
