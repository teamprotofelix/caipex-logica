"""EGL 0.1 reference checker. Python 3.10+, no dependencies, no eval."""
import argparse, itertools, json, re, sys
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

def truth(e,x):
    if isinstance(e,str):
        return x.get(e)
    op,children=next(iter(e.items()))
    a=[truth(v,x) for v in children]
    if op=='NOT':
        return None if a[0] is None else not a[0]
    decisive=op=='ANY'
    return decisive if decisive in a else None if None in a else not decisive

def active(r,x):
    guard=truth(r['when'],x)
    exc=truth(r['unless'],x) if r['unless'] else False
    if guard is False or exc is True:
        return False
    return None if guard is None or exc is None else True

def observations(m,x):
    out={}
    for r in m['rules']:
        if active(r,x):
            key='/'.join(r[k] for k in ('scope','actor','action','mode'))
            out.setdefault(key,[]).append(r['id'])
    return {k:sorted(v) for k,v in out.items()}

def check(m,other=None,target=None):
    if other is not None and any(m[k]!=other[k] for k in ('facts','constraints')):
        raise ValueError('공통 사실 정의와 제약을 먼저 정렬하세요')
    if target and not any(target=='/'.join(r[k] for k in ('scope','actor','action')) for r in m['rules']):
        raise ValueError('판단 대상 오류')
    keys=list(m['facts'])
    if len(keys)>14:
        return dict(status='UNKNOWN',reason='14개 사실 한도')
    seen=set()
    hits={}
    count=0
    for bits in itertools.product((False,True),repeat=len(keys)):
        x=dict(zip(keys,bits))
        if not all(truth(e,x) for e in m['constraints']):
            continue
        count+=1
        o=observations(m,x)
        seen.update(i for group in o.values() for i in group)
        for k in o:
            prefix=k.rsplit('/',1)[0]
            if k.endswith('/금지') and any(prefix+'/'+v in o for v in ('의무','허용','재량')):
                hits.setdefault('LOG-001 '+prefix,dict(input=x,outputs=o))
        if target and not any(k.startswith(target+'/') for k in o):
            hits.setdefault('COM-001 candidate',dict(input=x))
        if other is not None:
            p=observations(other,x)
            if o!=p:
                kind='effect' if o.keys()!=p.keys() else 'basisOnly'
                hits.setdefault(kind,dict(input=x,before=o,after=p))
    if not count:
        return dict(status='UNKNOWN',reason='배경 제약 모순',cases=0)
    return dict(status='ENUMERATED',cases=count,firstWitness=hits,
                unreachable=[r['id'] for r in m['rules'] if r['id'] not in seen])

def load(path):
    return parse(Path(path).read_text(encoding='utf-8-sig'))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('file')
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument('--ir',action='store_true')
    mode.add_argument('--compare')
    mode.add_argument('--facts',help='JSON boolean/null object')
    mode.add_argument('--target',help='scope/actor/action')
    a=ap.parse_args()
    m=load(a.file)
    if a.ir:
        result=m
    elif a.facts is not None:
        x=json.loads(a.facts)
        if not isinstance(x,dict) or any(k not in m['facts'] or type(v) not in (bool,type(None)) for k,v in x.items()):
            raise ValueError('사실 입력 오류')
        cs=[truth(e,x) for e in m['constraints']]
        if False in cs:
            raise ValueError('허용 범위 밖')
        result=dict(constraints=cs,activation={r['id']:active(r,x) for r in m['rules']})
    else:
        result=check(m,load(a.compare) if a.compare else None,a.target)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError) as e:
        sys.exit(str(e))
