"""An exploratory replay of the individual +1 challenges for the wider table."""
from pathlib import Path
import json,re
from collections import Counter
if not __debug__:
    raise SystemExit('Run with Python assertions enabled')
p0='213213123231213111111112111111113'
txt=Path('Tape.lean').read_text(encoding='utf-8')
limits=list(map(int,re.search(r'def ceiling .*? := \[(.*?)\]',txt)[1].split(',')))
rows=re.findall(r'\((\d+), \[([123,]+)\]\)',txt)
reference={int(k):v.replace(',','')[:28] for k,v in rows}
assert len(rows)==270 and len(reference)==89
tests=json.loads(Path('challenges.json').read_text())
assert len(tests)==89
def deficit(w):
    b=h=0
    for a in w:
        b+=(a=='2')-(a=='1')
        h=max(h,b)
    return h
def process(p,d):
    stack=[]
    guard=0
    for i,c in enumerate(p):
        if c=='1':stack.append(i)
        if c=='2':
            if stack:stack.pop()
            else:guard+=1
    guard+=max(0,d-len(stack))
    stack=stack[:max(0,len(stack)-d)]
    bits=[guard<2]+[i in stack for i in range(len(p))]
    out=['2','1','3','1323','1313','1331'][guard]
    return out+''.join('1' if a==b else '2' if b else '3' for a,b in zip(bits,bits[1:]))
outcomes=Counter()
for i,(r,ds,cause) in enumerate(tests):
    assert i==r
    p=p0
    floor=0
    used=False
    for j,d in enumerate(ds):
        k=(205+j)%89
        assert floor<=d<=limits[k]+(k==r)
        used|=d>limits[k]
        assert p[:28]==reference[k]
        s=p[28:]
        v=max(deficit(s),d+s.count('2')-s.count('1'))
        if v>2:
            assert j==len(ds)-1 and cause=='d28'
            break
        z=process(p,d)
        p=z[:33]
        floor=deficit(z[33:])
    else:assert cause=='prefix' and p[:28]!=reference[(205+len(ds))%89]
    assert used
    outcomes[cause]+=1
print('single-increment tests',dict(outcomes))
