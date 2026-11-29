import numpy as np, wave, sys
def rd(p):
    w=wave.open(p); n=w.getnframes(); ch=w.getnchannels(); a=np.frombuffer(w.readframes(n),np.int16).astype(np.float32)/32768
    return a.reshape(-1,ch), w.getframerate()
src,out,t0,L=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4])
a,sr=rd(src); m=a.mean(1)
s0=int(t0*sr); s1=int((t0+L)*sr)
# fine: align the waveform after s1 to the one after s0 (±12 ms), 60 ms window
win=int(0.06*sr); R=int(0.012*sr)
ref=m[s0:s0+win]
best=max(range(-R,R+1), key=lambda d: float(np.dot(ref, m[s1+d:s1+d+win]))/ (np.linalg.norm(m[s1+d:s1+d+win])+1e-9))
s1+=best
X=int(0.03*sr)
loop=a[s0:s1].copy()
r=np.linspace(0,1,X)[:,None]
loop[:X]=a[s1:s1+X]*np.sqrt(1-r)+a[s0:s0+X]*np.sqrt(r)
# seam check: correlation of the wrap
wrap=np.concatenate([loop[-win:],loop[:win]]).mean(1); cont=a[s1-win:s1+win].mean(1)
print('shift ms',round(best/sr*1000,2),'len',round(len(loop)/sr,3),'seam corr',round(float(np.corrcoef(wrap,cont)[0,1]),3))
np.save(out,loop)
