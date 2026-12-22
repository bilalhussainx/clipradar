# 120 BPM. Each tool adds an instrument; the band stops where the film films itself and at the knife cut.
B=.5; silent=lambda t: 32.3<=t<33.0 or 41.25<=t<42.15 or t>=48.6
pat=[62,69,65,72,69,74,65,69]; ch=[0,0,-2,3]
for i in range(int(DUR/B*4)):
    t=i*B/4; bar=int(t//2); s=i%16; tr=ch[(bar//2)%4]
    if silent(t): continue
    lvl=0 if t<3.3 else 1 if t<6 else 2 if t<16.5 else 3 if t<25 else 4
    if s%4==0: place(mus,kick(),t,.9)
    if s%4==2 and lvl>=1: place(mus,hat(),t,.35,.2)
    if lvl>=3 and s%2==1: place(mus,hat(.012),t,.16,-.25)
    if lvl>=2 and s in(4,12): place(mus,rim(),t,.3,.1)
    if s in(0,3,6,10,11,14): place(mus,bass(38+tr,.17),t,.42)
    if lvl>=1 and s%2==0: place(mus,marimba(pat[(i//2)%8]+tr,.9 if s%4 else 1.1),t,.4,(-.35 if (i//2)%2 else .35))
    if lvl>=4 and s in(0,7,12): place(mus,glock(86+tr if s else 81+tr,.5),t,.16,.3)
for t in(.45,1.15,2.2): place(fx,snick(),t+.08,.8)
place(fx,F.whoosh(.5),3.35,.7);place(fx,slap(),3.95,.6)
for i in range(12): place(fx,typ(),4.0+i*.055,.18,.3)
place(fx,F.whoosh(.4),4.7,.7);place(fx,slap(),5.12,1)
for t in(7,7.75,8.5):
    place(fx,F.whoosh(.3),t-.33,.4);place(fx,slap(),t-.03,.8)
for a in(6,9.5,16.5,25,34.5,40.35,45.5): place(fx,F.whoosh(.36),a-.2,.45); place(fx,F.thump(1,80),a+.05,.6)
for i in range(6): place(fx,F.pop(),[12.05,12.5,12.65,12.75,13.3,13.6][i],.5)
for i in range(23): place(fx,F.click(1.3),11.4+i*2.5/23,.16)
place(fx,slap(),14.05,1);place(fx,snick(),15.2,1)
for i in range(13): place(fx,typ(),19.75+i*.1,.45)
place(fx,slap(),23.65,.8);place(fx,F.ding(),22.75,.35);place(fx,slap(),24.15,1)
place(fx,F.thump(1,65),25.45,.9);place(fx,slap(),27.0,.6);place(fx,slap(),27.35,.6);place(fx,slap(),27.6,.8)
for i in range(28): place(fx,F.click(.8),28.43+i/7,.4)
place(fx,F.whoosh(.6),32.4,.6);place(fx,glock(74,1),33.0,.5);place(fx,glock(86,1),33.12,.4)
for i in range(5): place(fx,slap(),38.25+i*.08,.45)
place(fx,snick(),41.35,1.2);place(fx,slap(),41.95,.9)
for i in range(6): place(fx,typ(),45.9+i*.1,.9)
place(fx,F.pop(),46.75,.9);place(fx,glock(81,1),46.9,.5);place(fx,glock(88,1),47.02,.5);place(fx,F.whoosh(.5),48.6,.8);place(fx,F.thump(1.2,60),49.15,1)
