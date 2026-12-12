import sys, random
seed=int(sys.argv[1]); max_n=int(sys.argv[2])
random.seed(seed)
mode=seed%6
n=1 if mode==0 else random.randint(1,max_n)
if mode==1 and max_n>=2: n=2
if mode==2:
    a=[random.choice([1,10**9]) for _ in range(n)]      # extreme alternating -> overflow
elif mode==3:
    v=random.randint(1,10**9); a=[v]*n                   # all equal
elif mode==4:
    a=[random.randint(1,10) for _ in range(n)]           # small values
else:
    a=[random.randint(1,10**9) for _ in range(n)]
print(n); print(*a)