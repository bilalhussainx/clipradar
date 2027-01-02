# cue.py <film> <voice> [gap]: place each line after the previous one -> cues.json, prints total
import json,sys
d,v=sys.argv[1],sys.argv[2];gap=float(sys.argv[3]) if len(sys.argv)>3 else .4
L=json.load(open(f'{d}/lines.json'));W=json.load(open(f'{d}/voice_{v}/words.json'));t=.3;C=[]
for l in L:
    C.append({'id':l['id'],'at':round(t,2),'cap':l['cap']});t+=W[l['id']]['dur']+l.get('gap',gap)
json.dump(C,open(f'{d}/cues.json','w'),indent=0);print(d,'end',round(t+1.6,2))
