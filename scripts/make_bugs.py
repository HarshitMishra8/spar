# Builds bugs.json for each demo problem: failing input + passing inputs per buggy file.
import subprocess, json, re, sys
from pathlib import Path
root=Path("demo/problems")
CAT={"buggy_n1.cpp":"boundary","buggy_overflow.cpp":"overflow","wrong_greedy.cpp":"wrong_greedy","buggy_cooldown.cpp":"other"}
def run(exe,inp): return subprocess.run([exe],input=inp,capture_output=True,text=True,timeout=5).stdout.strip()
for pdir in sorted(root.iterdir()):
    if not pdir.is_dir(): continue
    subprocess.run(["g++","-O2","-std=c++17","-w","-o","/tmp/_ref",str(pdir/"ref.cpp")],check=True)
    ins=[]
    for s in range(1,400):
        ins.append(subprocess.run(["python3",str(pdir/"gen.py"),str(s),"8"],capture_output=True,text=True).stdout)
    ins=sorted(set(ins),key=lambda x:(len(x),x))
    out={}
    for b in sorted(list(pdir.glob("buggy_*.cpp"))+list(pdir.glob("wrong_*.cpp"))):
        subprocess.run(["g++","-O2","-std=c++17","-w","-o","/tmp/_bug",str(b)],check=True)
        fail=[i for i in ins if run("/tmp/_bug",i)!=run("/tmp/_ref",i)]
        ok=[i for i in ins if run("/tmp/_bug",i)==run("/tmp/_ref",i) and len(i.split())>=4]
        assert fail and len(ok)>=3,(b,len(fail),len(ok))
        # failing input: smallest that is not trivially tiny only if n>=1; keep the shortest
        out[b.name]={"category":CAT.get(b.name,"other"),"failing_input":fail[0],
                     "passing_inputs":[ok[0],ok[len(ok)//2],ok[-1]]}
    (pdir/"bugs.json").write_text(json.dumps(out,indent=1))
    print(pdir.name,{k:(v["failing_input"].replace("\n"," | ")) for k,v in out.items()})