import numpy as np, wave, sys
from scipy.signal import stft
def rd(p):
    w=wave.open(p); n=w.getnframes(); ch=w.getnchannels(); a=np.frombuffer(w.readframes(n),np.int16).astype(np.float32)/32768
    return a.reshape(-1,ch), w.getframerate()
a,sr=rd(sys.argv[1]); m=a.mean(1); dur=len(m)/sr
hop=256
f,t,Z=stft(m,sr,nperseg=4096,noverlap=4096-hop)
S=np.log1p(np.abs(Z[:600])*50).T   # frames x bins (<6.4kHz)
S=S/(np.linalg.norm(S,axis=1,keepdims=True)+1e-9)
fps=sr/hop; W=int(4*fps)
Lmin=float(sys.argv[2]) if len(sys.argv)>2 else 30
best=(0,0,0)
res=[]
for lag in range(int(Lmin*fps), int((dur-5)*fps)):
    d=(S[:-lag]*S[lag:]).sum(1)          # sim between frame i and i+lag
    c=np.convolve(d,np.ones(W)/W,'valid')
    lo,hi=int(0.8*fps), min(int(10*fps), len(c))
    if hi<=lo: continue
    i=lo+np.argmax(c[lo:hi]); res.append((c[i],i/fps,lag/fps))
res.sort(reverse=True)
for s,t0,L in res[:6]: print(round(s,4),'t0',round(t0,3),'L',round(L,3))
