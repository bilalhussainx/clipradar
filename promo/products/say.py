import sys,json,os,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
import sherpa_onnx
T=os.environ.get('VOICE_TOOLS','voice-tools/')  # Kokoro and speech-recognition model files
d,voice,speed=sys.argv[1],sys.argv[2],float(sys.argv[3])
k=Kokoro(T+'kokoro-v1.0.onnx',T+'voices-v1.0.bin')
A=T+'asr/'
r=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=A+'encoder.int8.onnx',decoder=A+'decoder.int8.onnx',joiner=A+'joiner.int8.onnx',tokens=A+'tokens.txt',num_threads=4,model_type='nemo_transducer')
out=f'{d}/voice_{voice}';os.makedirs(out,exist_ok=True);tot=0;W={}
for l in json.load(open(f'{d}/lines.json')):
    x,sr=k.create(l.get('say',l['text']),voice=voice,speed=l.get('speed',speed),lang='en-gb' if voice[0]=='b' else 'en-us')
    e=np.abs(x)>.01;i=np.where(e)[0];x=x[max(0,i[0]-int(.02*sr)):i[-1]+int(.08*sr)]
    sf.write(f'{out}/{l["id"]}.wav',x,sr);s=r.create_stream();s.accept_waveform(sr,x);r.decode_stream(s);res=s.result
    words=[]
    for t,tk in zip(res.timestamps,res.tokens):
        if tk.startswith(' ') or not words: words.append([tk.strip(),round(float(t),2)])
        else: words[-1][0]+=tk
    W[l['id']]={'dur':round(len(x)/sr,2),'words':words};tot+=len(x)/sr
    print(l['id'],W[l['id']]['dur'],res.text)
json.dump(W,open(f'{out}/words.json','w'));print('total',round(tot,1))
