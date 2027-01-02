# caps.py <film>: line starts + words heard in the recording -> caption phrases with per-word times (caps.js)
import json,sys,re,difflib
d,voice=sys.argv[1],sys.argv[2]
C=json.load(open(f'{d}/cues.json'));W=json.load(open(f'{d}/voice_{voice}/words.json'))
n=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
out=[];lines={}
for c in C:
    w=W[c['id']];t0=c['at'];dur=w['dur'];lines[c['id']]=[t0,round(t0+dur,2)]
    if not c.get('cap'): continue
    ph=[p.split() for p in c['cap'].split('|')];flat=[x for p in ph for x in p];h=w['words']
    sm=difflib.SequenceMatcher(None,[n(x) for x in flat],[n(x[0]) for x in h],autojunk=False);T=[None]*len(flat)
    for a,b,k in sm.get_matching_blocks():
        for i in range(k): T[a+i]=h[b+i][1]
    miss=[x for x,t in zip(flat,T) if t is None]
    if miss: print(c['id'],'interpolated',miss)
    if T[0] is None: T[0]=0
    i=0
    while i<len(T):
        if T[i] is None:
            j=i
            while j<len(T) and T[j] is None: j+=1
            e=T[j] if j<len(T) else dur
            for k in range(i,j): T[k]=T[i-1]+(e-T[i-1])*(k-i+1)/(j-i+1)
            i=j
        i+=1
    i=0
    for pi,p in enumerate(ph):
        ts=T[i:i+len(p)];i+=len(p)
        out.append({'t0':round(t0+ts[0]-.06,2),'t1':None,'dark':c.get('dark',0),'words':[[x,round(t0+q-.06,2)] for x,q in zip(p,ts)],'end':round(t0+dur+.12,2)})
for a,b in zip(out,out[1:]+[None]):
    a['t1']=round(min(a['end'],b['t0']) if b else a['end'],2)
    if b and b['t0']-a['t1']<.35: a['t1']=b['t0']
    if a['t1']-a['t0']<.7: print('short',a['t1']-a['t0'],a['words'])
open(f'{d}/caps.js','w').write('const CAPS='+json.dumps(out)+';\nconst LINES='+json.dumps(lines)+';\n')
