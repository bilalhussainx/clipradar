# Generic bed: soft 100 BPM pulse, a whoosh on each scene cut, a pop on each line start. Reads cues.json from the film folder.
import json,os
C=json.load(open(os.path.join(FILM,'cues.json')))
B=.6; chords=[[57,60,64],[53,57,60],[48,52,55],[55,59,62]]
for i in range(int((DUR-1.2)/B*2)):
    t=i*B/2; bar=int(t//(B*4)); ch=chords[bar%4]; s=i%8
    if s==0: place(mus,bass(ch[0]-12,.5),t,.5)
    if s==4: place(mus,bass(ch[0]-12,.3),t,.35)
    if s%2==0: place(mus,marimba(ch[(i//2)%3]+12,.6),t,.22,(-.25 if (i//2)%2 else .25))
    if s%4==2: place(mus,hat(.02),t,.12,.2)
for c in C[1:]: place(fx,F.whoosh(.45),c['at']-.45,.55)
for c in C: place(fx,F.pop(),c['at'],.35)
place(fx,glock(84,1),C[-1]['at']+2,.35);place(fx,glock(88,1),C[-1]['at']+2.12,.3)
