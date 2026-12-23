# Second cut: scene times are the first cut minus SH, except in the opening.
SH=3.6
# A works march, 120 BPM. One section per floor; the band stops when a job fails and when the shredder ends.
B=.5; silent=lambda t: 5.95<=t<6.5 or 14.5<=t<16.4 or 27.5<=t<28.0 or 31.3<=t<32.4 or 47.0<=t<47.9 or t>=52.75
ch=[0,5,0,7]; tune=[72,76,79,76,74,77,79,81,79,76,72,74,76,74,72,67]
for i in range(int(DUR/B*4)):
    t=i*B/4; bar=int(t//2); s=i%16; r=ch[bar%4]; at=t; t=t+SH
    if silent(t): continue
    lvl=2 if t<8.2 else 0 if t<16.4 else 2 if t<21.7 else 3 if t<24 else 4 if t<32.4 else 1 if t<40.4 else 4
    if s%8==0: place(mus,tuba((41 if s==0 else 36)+r),at,.55)
    if s%8==4 and lvl>=1: 
        for n in(60,64,67): place(mus,marimba(n+r,.5),at,.3,.15)
    if s%4==0 and lvl>=2: place(mus,kick(),at,.7)
    if s%8==4: place(mus,rim(),at,.45,.2)
    if lvl>=3 and s%2==1: place(mus,hat(.012),at,.2,-.25)
    if lvl>=1 and s%2==0: place(mus,marimba(tune[(i//2)%16]+(r if r<7 else -5),.9),at,.38,(-.3 if (i//2)%2 else .3))
    if lvl>=4 and s in(0,6,12): place(mus,glock(tune[(i//2)%16]+12,.5),at,.2,.3)
place(fx,F.thump(1,70),.02,1);place(fx,slap(),.04,1);place(fx,F.whoosh(1.4),.25,.9)      # hook sign, camera pulls back
for i in range(24): place(fx,typ(),.35+i*.06,.2,(i%5-2)*.2)
place(fx,F.thump(1,70),2.79,1.1);place(fx,slap(),2.8,1.1);[place(fx,F.clack(1,.8),2.85+i*.025,.3) for i in range(17)]
first=place; place=lambda b,x,at,g=1,pan=0: first(b,x,at-SH,g,pan)
place(fx,F.whoosh(.6),7.75,.9);place(fx,slap(),8.4,.6);place(fx,snick(),9.6,.8)
place(fx,F.thump(1,60),12.05,.9);place(fx,F.whoosh(.4),12.35,.5);place(fx,slap(),12.85,.8)
for i in range(3): place(fx,F.pop(),12.75+i*.35,.3)
place(fx,F.thump(1,70),14.62,1.2);place(fx,slap(),14.62,1.2)
place(fx,F.whoosh(1.6),16.6,.8);place(fx,F.thump(1,60),18.45,.8)
place(fx,F.pop(),19.05,.8,-.3);place(fx,F.pop(),20.25,.8,.3)
for a in(21.25,23.65,25.8,28.2,29.05): place(fx,F.whoosh(.45),a,.5);place(fx,F.thump(.8,65),a+.5,.7)
for i in range(16): place(fx,typ(),21.95+i*.085,.6)
for i in range(3): place(fx,slap(),24.4+i*.32,.7,(i-1)*.4)
for i in range(6): place(fx,F.clack(.7,.8),25.0+i*.25,.3,(i%3-1)*.4)
place(fx,F.thump(1,70),26.15,.9);place(fx,F.click(.8),26.75,.6)
place(fx,tuba(33,.5),27.56,1.3);place(fx,tuba(27,.6),27.8,1.3);place(fx,slap(),27.56,1)  # fails the check
place(fx,F.pop(),28.7,.7)
t=tt(1.95); place(fx,F.bp(rng.standard_normal(len(t)),500,3200)*(.6+.4*np.sin(2*np.pi*23*t))*np.minimum(1,t/.1)*np.minimum(1,(1.95-t)/.1)*.35,30.0,.9)
place(fx,F.thump(1,60),31.95,1.2)
place(fx,F.whoosh(.8),32.35,.9);place(fx,slap(),33.5,.9,-.3);place(fx,F.whoosh(.6),34.4,.8);place(fx,slap(),35.0,.9);place(fx,tuba(33,.4),36.02,1.1);place(fx,slap(),36.02,.8);place(fx,F.whoosh(.5),36.75,.5);place(fx,F.pop(),37.4,.6)
place(fx,F.whoosh(.35),37.3,.5);place(fx,slap(),37.9,1);place(fx,F.whoosh(.35),40.1,.6)
place(fx,F.thump(1,65),40.62,1);place(fx,slap(),40.62,.9);place(fx,F.whoosh(.4),40.8,.4);place(fx,F.whoosh(.35),41.9,.5)
for i in range(6): place(fx,slap(),42.2+i*.05,.4,(i%3-1)*.35)
for i in range(4): place(fx,F.pop(),43.6+i*.32,.5);place(fx,glock([76,79,81,84][i],.8),43.95+i*.32,.35)
place(fx,F.pop(),46.2,.9);place(fx,slap(),46.55,.6);place(fx,F.clack(.6,1),47.05,1.3)
for i in range(4): place(fx,F.whoosh(.2),47.35+i*.3,.35)
place(fx,glock(84,1),48.6,.5);place(fx,glock(88,1),48.72,.5)
place(fx,F.whoosh(.35),49.8,.6);place(fx,F.thump(1,60),50.05,.7);place(fx,slap(),50.55,1.1);place(fx,F.clack(.6,1),51.2,.9)
for i in range(8): place(fx,typ(),51.35+i*.08,.5)
place(fx,glock(84,1),52.75,.6);place(fx,glock(79,1),52.75,.5);place(fx,tuba(36,.5),52.75,1)
