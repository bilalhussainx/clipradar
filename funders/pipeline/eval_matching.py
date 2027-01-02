import sys,re,os,importlib.util,time
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
def load(path,name):
    sp=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
# old = the matcher before this change (git show 6fe3e49f:funders/pipeline/lib.py > /tmp/lib_old.py)
old=load(os.environ.get('OLD_LIB','/tmp/lib_old.py'),'lib_old'); new=load(os.path.join(HERE,'lib.py'),'lib_new')
ch,gifts,dirs=new.load(); old.YEARW.update(new.YEARW)
t=time.time(); ixo=old.Index(ch,gifts,dirs); ixn=new.Index(ch,gifts,dirs); print('index build s',round(time.time()-t,1))
W=re.compile(r'sanitation|clean water|safe water|drinking water|potable|\bwells?\b|\bwash\b',re.I)
water={b for b,c in ch.items() if W.search(c['name']+' '+c['program'])}
def wshare(ix,g):
    rows=ix.by_giver[g]; t=sum(a for _,_,a in rows) or 1
    return sum(a for _,d,a in rows if d in water)/t
def wrel(ix,res):
    top=[r['bn'] for r in res[:25]]
    return sum(1 for g in top if wshare(ix,g)>=0.05)/max(len(top),1)
def wmean(ix,res):
    top=[r['bn'] for r in res[:25]]
    return sum(wshare(ix,g) for g in top)/max(len(top),1)
# The private test case is passed by env (CASE_BN) and never written in this file.
cases=([('private test case',os.environ['CASE_BN'])] if os.environ.get('CASE_BN') else [])+[('Help 2 Overcome Society','837620996')]
for lab,b in cases:
    ro,_=ixo.match(b,100); t=time.time(); rn,_=ixn.match(b,100)
    print(f"{lab}: top-25 funders giving 5%+ of their money to water/sanitation charities: old {wrel(ixo,ro)*25:.0f} -> new {wrel(ixn,rn)*25:.0f}; mean share old {wmean(ixo,ro):.1%} -> new {wmean(ixn,rn):.1%}; alt cat {ixn.last_alt_cat}; category weight {ixn.last_cat_weight:.2f}; results old {len(ro)} new {len(rn)}; {time.time()-t:.1f}s")
    if b!=buyer:
        print('   new top 8:', '; '.join(ch[r['bn']]['name'][:40] for r in rn[:8]))
        print('   old top 8:', '; '.join(ch[r['bn']]['name'][:40] for r in ro[:8]))
# controls: category is right, ranking should stay close
import report
for name,city in [('Toronto Consort','Toronto'),('Daily Bread Food Bank','Toronto'),('Barrie Food Bank','Barrie')]:
    b=report.resolve(ixn,name,city); ro,_=ixo.match(b,100); rn,_=ixn.match(b,100)
    ov=len({r['bn'] for r in ro[:25]}&{r['bn'] for r in rn[:25]})
    print(f"control {name}: top-25 overlap old/new {ov}/25, category weight {ixn.last_cat_weight:.2f}")
def healthy(ix,res):
    n=0
    for r in res[:25]:
        st=ix.giver_stats(r['bn'])
        if st['cats'] and st['cats'][0][0] in ('0100','0110','0120'): n+=1
    return n
ro,_=ixo.match(buyer,100); rn,_=ixn.match(buyer,100)
print('test case: top-25 funders whose main cause is hospitals/health care: old',healthy(ixo,ro),'-> new',healthy(ixn,rn), '| top-25 overlap', len({r['bn'] for r in ro[:25]}&{r['bn'] for r in rn[:25]}))
