# mix.py <film> <voice> <dur>: score + foley + voice on the same clock as the picture -> out/mix.wav
import os,sys,json,numpy as np,soundfile as sf
sys.path.insert(0,os.environ.get('LEMO_AUDIO','lemo-opuscar/core/audio'))   # MIT code: procedural foley and mix helpers
import sfx as F
from scipy.signal import resample_poly
SR=48000; d,voice,DUR=sys.argv[1],sys.argv[2],float(sys.argv[3]); N=int(SR*DUR)
rng=np.random.default_rng(7)
def tt(n): return np.arange(int(n*SR))/SR
def place(b,x,at,g=1,pan=0): F.add(b,x,at,g,pan)
f=lambda m:440*2**((m-69)/12)
def kick(): t=tt(.32); return np.sin(2*np.pi*(48*t+ (150-48)*.028*(1-np.exp(-t/.028))))*np.exp(-t/.11)+.25*F.hp(rng.standard_normal(len(t)),2500)*np.exp(-t/.004)
def hat(d=.03): t=tt(.09); return F.hp(rng.standard_normal(len(t)),7500)*np.exp(-t/d)*.5
def rim(): t=tt(.09); return (np.sin(2*np.pi*1720*t)+.6*np.sin(2*np.pi*2310*t))*np.exp(-t/.012)
def marimba(m,v=1): t=tt(.7);q=f(m); return v*(np.sin(2*np.pi*q*t)*np.exp(-t/.22)+.32*np.sin(2*np.pi*q*3.93*t)*np.exp(-t/.05)+.1*np.sin(2*np.pi*q*9.2*t)*np.exp(-t/.018))
def bass(m,l=.22): t=tt(l);q=f(m); e=np.minimum(1,t/.004)*np.minimum(1,(l-t)/.03); return np.tanh(1.6*(np.sin(2*np.pi*q*t)+.45*np.sin(4*np.pi*q*t)+.22*np.sin(6*np.pi*q*t)))*e
def tuba(m,l=.26): t=tt(l);q=f(m); e=np.minimum(1,t/.015)*np.exp(-t/.2); return sum(np.sin(2*np.pi*q*k*t+.2*k)*(.9**k)/k for k in range(1,9))*e
def glock(m,v=1): t=tt(1.1);q=f(m); return v*(np.sin(2*np.pi*q*t)+.4*np.sin(2*np.pi*q*2.76*t)*np.exp(-t/.1)+.2*np.sin(2*np.pi*q*5.4*t)*np.exp(-t/.04))*np.exp(-t/.35)
def snick(): t=tt(.2); return F.bp(rng.standard_normal(len(t)),2500,9000)*(np.exp(-t/.02)+.5*np.exp(-np.abs(t-.09)/.012))
def slap(): t=tt(.2); return F.bp(rng.standard_normal(len(t)),300,3800)*np.exp(-t/.028)+.5*np.sin(2*np.pi*110*t)*np.exp(-t/.05)
def typ(): return F.clack(1.1+rng.random()*.4,.8)
mus=np.zeros((N,2));fx=np.zeros((N,2));vo=np.zeros((N,2))
G=dict(kick=kick,hat=hat,rim=rim,marimba=marimba,bass=bass,tuba=tuba,glock=glock,snick=snick,slap=slap,typ=typ,whoosh=lambda d=.35:F.whoosh(d),pop=F.pop,ding=F.ding,thump=F.thump,click=F.click,place=place,mus=mus,fx=fx,DUR=DUR,rng=rng,np=np,F=F,tt=tt,f=f)
G['FILM']=d;exec(open(f'{d}/score.py').read() if os.path.exists(f'{d}/score.py') else open('score.py').read(),G)
C=json.load(open(f'{d}/cues.json')); duck=np.ones(N)
for c in C:
    x,sr=sf.read(f'{d}/voice_{voice}/{c["id"]}.wav'); x=resample_poly(x,SR//sr,1); x=F.compress(F.hp(x,75)/np.abs(x).max()*.8); x=x/np.sqrt(np.mean(x[np.abs(x)>.02]**2))*.14
    place(vo,x,c['at']); a,b=int((c['at']-.08)*SR),int((c['at']+len(x)/SR+.1)*SR); duck[max(0,a):b]=.42
k=int(.09*SR); duck=np.convolve(np.pad(duck,(k,k),mode='edge'),np.ones(k)/k,'same')[k:-k][:N]
def rms(x): m=np.abs(x).max(1)>.003; return np.sqrt(np.mean(x[m]**2)) if m.any() else 1
mus*=.075/rms(mus); fx*=.075/max(rms(fx),1e-6)
m=vo+mus*duck[:,None]+np.clip(fx,-.5,.5)*(.55+.45*duck[:,None]); m=np.stack([F.limit(m[:,i],.89) for i in(0,1)],1)
m[:int(.004*SR)]*=np.linspace(0,1,int(.004*SR))[:,None]
sf.write(f'{d}/out/mix.wav',m,SR); print('ok',np.abs(m).max(), 'voice/music dB', round(20*np.log10(rms(vo)/(rms(mus)*.42)),1))
