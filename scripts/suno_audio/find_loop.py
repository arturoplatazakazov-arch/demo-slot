import wave,numpy as np,sys
# usage: loop.py in.wav out.wav steady_from steady_to min_len max_len
p,out,a,b,lmin,lmax=sys.argv[1],sys.argv[2],*map(float,sys.argv[3:7])
bar=float(sys.argv[7]) if len(sys.argv)>7 else 0
w=wave.open(p); sr=w.getframerate()
X=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2).astype(float)/32768
x=X.mean(1)
h=int(sr*0.02); n=2048
fr=[]
for i in range(0,len(x)-n,h):
    s=np.abs(np.fft.rfft(x[i:i+n]*np.hanning(n)))[:600]
    fr.append(np.log1p(s.reshape(60,10).sum(1)))
F=np.array(fr); F=(F-F.mean(0)); Fn=F/ (np.linalg.norm(F,axis=1,keepdims=True)+1e-9)
W=int(4.0/0.02)  # 4 s context window on both sides of the seam
def sim(i,j):
    return (Fn[i-W:i+W]*Fn[j-W:j+W]).sum(1).mean()
best=None
for i in range(int((a+4)/0.02), int((a+20)/0.02), 5):
    js=range(i+int(lmin/0.02), min(i+int(lmax/0.02), int((b-4)/0.02)), 1)
    for j in js:
        if bar:
            L=(j-i)*0.02; k=round(L/bar)
            if abs(L-k*bar)>0.12: continue
        v=(Fn[i-W:i+W:4]*Fn[j-W:j+W:4]).sum(1).mean()
        if best is None or v>best[0]: best=(v,i,j)
v,i,j=best
s=i*h; e=j*h
# fine-align the end to the start on the waveform (±20 ms)
seg=x[s:s+int(0.2*sr)]; R=int(0.02*sr)
cands=[(np.dot(seg,x[e+d:e+d+len(seg)])/ (np.linalg.norm(seg)*np.linalg.norm(x[e+d:e+d+len(seg)])+1e-9),d) for d in range(-R,R)]
c,d=max(cands); e+=d
print(f'start {s/sr:.3f}s end {e/sr:.3f}s len {(e-s)/sr:.2f}s spec-sim {v:.3f} wave-corr {c:.3f}')
body=X[s:e].copy(); Fx=int(0.25*sr); t=np.linspace(0,np.pi/2,Fx)[:,None]
body[:Fx]=body[:Fx]*np.sin(t)+X[e:e+Fx]*np.cos(t)   # equal-power seam
o=wave.open(out,'wb'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(sr)
o.writeframes((np.clip(body,-1,1)*32767).astype(np.int16).tobytes()); o.close()
# seam check: jump across the wrap vs typical sample-to-sample step
step=np.abs(np.diff(body[:,0])).mean(); jump=abs(body[0,0]-body[-1,0])
print(f'wrap jump {jump:.4f} vs mean step {step:.4f}')
