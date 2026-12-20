"""Cross-check every recorded prefix, phase, cap and length. Optional scalar control."""
from pathlib import Path
from collections import Counter
import sys
import re
if not __debug__:
    raise SystemExit('Run with Python assertions enabled')
def digit(a,b):
    if a==b:return '1'
    return '3' if a else '2'
def edge(p,d):
    bits=[]
    for i,c in reversed(list(enumerate(p))):
        bits.append(d==0 and c=='1')
        d=max(0,d+(c=='2')-(c=='1'))
        if i==28:assert d<=2
    assert d<=3
    h=['2','1','3','1323'][d]
    v=[d<=1]+bits[::-1]
    return (h+''.join(map(digit,v,v[1:])))[:33],d
def check():
    source=Path('Tape.lean').read_text(encoding='utf-8')
    limits=list(map(int,re.search(r'def ceiling .*? := \[(.*?)\]',source)[1].split(',')))
    assert len(limits)==89
    locks={3,4,21,22,37,39,42,50,55,58,59,79,80}
    states={(int(a),b.replace(',','')) for a,b in re.findall(r'\((\d+), \[([123,]+)\]\)',source)}
    assert len(states)==270
    seq=205
    counters=Counter()
    ref={}
    current='213213123231213111111112111111113'
    memory=None
    if '--scalar' in sys.argv:
        memory=Path('../lag.bin').read_bytes()
        assert len(memory)==125000000
    for start,end in [(1,230773),(230774,365590),(365591,440000),(440001,500000)]:
        with open(f'history{start}.tsv') as f:
            for row in f:
                t,n,p,d=row.split()
                t,n,d=map(int,(t,n,d))
                r=t%89
                assert t==seq and p==current and (r,p) in states
                assert 0<=d<=int(r not in locks)<=limits[r]
                assert n==418+2*(t-205)+3*((t+78)//89-3)
                current,g=edge(p,d)
                assert ref.setdefault(r,(p[:28],g))==(p[:28],g)
                if memory is not None and t<=100000:
                    k=(t-1)*1250
                    assert memory[k:k+66:2]==bytes(int(c) for c in p)
                    assert memory[k+67]==d
                counters[d]+=1
                seq+=1
        assert seq==end+1
        assert Path(f'word{seq}.txt').read_text()[:33]==current
        print(end,n,'cells',seq-205,'readings',dict(counters),flush=True)
    print('PASS',len(ref),'phases')
if __name__=='__main__':check()
