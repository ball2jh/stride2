"""Make courses that change on the way: floor goes, a wall comes or opens.

Run from the repository root after ./stride bazel build //evaluation/plan. Some
cannot be finished. Drop those for which `pilot practice` prints ideal 0.
"""
import random,subprocess,struct,os,math,glob
f64=lambda b: struct.unpack('d',struct.pack('q',int(b)))[0]
random.seed(11); out='evaluation/challenges/changing'; os.makedirs(out,exist_ok=True)
fs=[f for k in ['routes/*','maps/*'] for f in sorted(glob.glob('evaluation/challenges/%s/*.course'%k))]
random.shuffle(fs); count={'gone':0,'wall':0,'open':0}
for f in fs:
    text=open(f).read(); best=''
    if 'shape' in text.split('# best')[0]: continue
    b=set(); body=[]
    for l in text.split('\n'):
        if l.startswith('# best'): best=l.split()[3] if len(l.split())>3 else ''
        if l and not l.startswith('#'): body.append(l)
        w=l.split('#')[0].split()
        if not w: continue
        n=list(map(int,w[1:])); a=n[:3]; c=n[3:6] or a
        if w[0]=='goal': g=tuple(n)
        for x in range(min(a[0],c[0]),max(a[0],c[0])+1):
            for y in range(min(a[1],c[1]),max(a[1],c[1])+1):
                for z in range(min(a[2],c[2]),max(a[2],c[2])+1): b.add((x,y,z))
    if not best: continue
    r=subprocess.run(['scratch/bazel-bin/evaluation/plan/plan',f,'--replay',best],capture_output=True,text=True).stdout.split('\n')
    path=[(f64(w[1]),f64(w[2]),f64(w[3]),w[7]) for w in (l.split() for l in r) if len(w)>8]
    if len(path)<45: continue
    mid=path[len(path)//3:2*len(path)//3]; kind=min(count,key=count.get)
    far=lambda q: math.hypot(q[0]+.5-.5,q[2]+.5-.5)>7 and math.hypot(q[0]-g[0],q[2]-g[2])>3
    ed=[]
    if kind=='gone':
        fl=[(math.floor(x),round(y)-1,math.floor(z)) for x,y,z,gr in mid if gr=='1']
        fl=[q for q in fl if q in b and far(q)]
        if not fl: continue
        q=random.choice(fl); ed=[('air',p) for p in b if p[1]==q[1] and abs(p[0]-q[0])+abs(p[2]-q[2])<=1 and p!=g]
    elif kind=='wall':
        x,y,z,gr=random.choice(mid); q=(math.floor(x),math.floor(y),math.floor(z))
        if not far(q): continue
        ed=[('stone',(q[0]+i,q[1]+j,q[2]+k)) for i in(-1,0,1) for j in(0,1,2) for k in (0,) if (q[0]+i,q[1]+j,q[2]+k) not in b]
    else:
        # Open a wall two high that stands beside the way.
        c=[(x,y,z) for (x,y,z) in b if (x,y+1,z) in b and (x,y-1,z) in b and far((x,y,z)) and min(math.hypot(x+.5-p[0],z+.5-p[2]) for p in mid if abs(p[1]-y)<1.1 or 1)<4 and ((x-1,y,z) not in b and (x+1,y,z) not in b or (x,y,z-1) not in b and (x,y,z+1) not in b)]
        if not c: continue
        x,y,z=random.choice(sorted(c)); ed=[('air',(x,y+j,z)) for j in (0,1,2) if (x,y+j,z) in b]
    count[kind]+=1; n=f'{kind}-{count[kind]}'
    src=f.split('challenges/')[1][:-7]
    say={'gone':'The floor ahead vanishes.','wall':'A wall appears across the way.','open':'A wall beside the way opens.'}[kind]
    open(f'{out}/{n}.course','w').write(f'# {say} After {src}.\n'+'\n'.join(body)+'\n'+''.join('later %s %d %d %d\n'%((k,)+p) for k,p in ed)+'# best unknown\n')
    if min(count.values())>=16: break
print(count)
