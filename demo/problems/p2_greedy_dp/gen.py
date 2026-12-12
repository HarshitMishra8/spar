import sys, random
seed=int(sys.argv[1]); max_n=int(sys.argv[2])
random.seed(seed)
mode=seed%5
n=1 if seed%11==0 else random.randint(1,max_n)
if mode==0:   a=[random.randint(1,10) for _ in range(n)]
elif mode==1: a=[random.randint(1,10**9) for _ in range(n)]
elif mode==2: a=[random.choice([1,10**9]) for _ in range(n)]
elif mode==3: v=random.randint(1,10**9); a=[v]*n
else:         a=[random.randint(1,6) for _ in range(n)]
print(n); print(*a)