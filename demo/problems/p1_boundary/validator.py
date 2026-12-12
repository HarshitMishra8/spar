import sys
data=sys.stdin.read().split("\n")
try:
    assert len(data)>=2 and data[0].strip()==data[0] and data[0].isdigit()
    n=int(data[0]); assert 1<=n<=200000
    parts=data[1].split(" "); assert len(parts)==n
    for p in parts:
        assert p.isdigit() and not (len(p)>1 and p[0]=="0")
        assert 1<=int(p)<=10**9
    assert all(l=="" for l in data[2:])
except AssertionError:
    sys.exit(1)
sys.exit(0)