"""EGL 0.1 parser. Preserve declaration order and physical line numbers."""
import re
from pathlib import Path

MODES = "의무 금지 허용 재량 간주 추정 원칙 필요 불가 권고".split()
NAME = r"[A-Za-z가-힣_][A-Za-z가-힣_0-9]*"

def name(s):
    if not re.fullmatch(NAME, s) or s in ('ALL','ANY','NOT'):
        raise ValueError(f"식별자 오류 {s}")
    return s

def parse_expr(s, facts):
    toks = re.findall(NAME+r"|[^\s]", s)
    def pop():
        if not toks:
            raise ValueError("미완성 조건")
        return toks.pop(0)
    def read(depth=0):
        if depth>40:
            raise ValueError("중첩 한도 초과")
        t=pop()
        if t not in ('ALL','ANY','NOT'):
            if t not in facts:
                raise ValueError(f"COM-004 미정의 사실 {t}")
            return t
        if pop()!='(':
            raise ValueError("여는 괄호 필요")
        args=[read(depth+1)]
        while toks and toks[0]==',':
            pop()
            args.append(read(depth+1))
        if pop()!=')' or (len(args)==1)!=(t=='NOT'):
            raise ValueError("연산자 인수 또는 괄호 오류")
        return {t:args}
    ast=read()
    if toks:
        raise ValueError("SYN-003 잔여 토큰 "+str(toks))
    return ast

def parse(src):
    m=dict(version="0.1",facts={},rules=[],constraints=[])
    ids=set()
    for i,line in enumerate(src.splitlines(),1):
        line=line.strip()
        if not line or line.startswith('#'):
            continue
        try:
            k,v=line.split(maxsplit=1)
            if 'edition' not in m:
                if k!='EGL' or not v.startswith('0.1 ') or not v[4:].strip():
                    raise ValueError('EGL 0.1 판본 필요')
                m['edition']=v[4:].strip()
            elif k=='사실':
                a,b=v.split(maxsplit=1)
                if name(a) in m['facts']:
                    raise ValueError('중복 사실')
                m['facts'][a]=b
            elif k=='제약':
                m['constraints'].append(parse_expr(v,m['facts']))
            elif k=='규칙':
                head,guard,exc,result,ref=map(str.strip,v.split('|'))
                rid,scope,actor=head.split()
                mode,action=result.split()
                if name(rid) in ids or mode not in MODES or not ref:
                    raise ValueError('규칙 ID 중복, 양태 오류 또는 근거 누락')
                if mode=='필요' and action not in m['facts']:
                    raise ValueError('필요 요건 사실 미선언')
                ids.add(rid)
                m['rules'].append(dict(id=rid,scope=name(scope),actor=name(actor),
                    when=parse_expr(guard,m['facts']),unless=None if exc=='-' else parse_expr(exc,m['facts']),
                    mode=mode,action=name(action),source=ref,line=i))
            else:
                raise ValueError('알 수 없는 선언 '+k)
        except ValueError as e:
            raise ValueError(f'{i}행 {e}') from e
    if not m['rules']:
        raise ValueError('SYN-002 규칙 없음')
    return m

def load(path):
    return parse(Path(path).read_text(encoding='utf-8-sig'))
