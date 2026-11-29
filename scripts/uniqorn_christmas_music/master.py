"""UNIQristmas music: user's tracks -> game files. loops (npy from render_loop) and fanfares."""
import numpy as np, wave, sys, os, lameenc
S=sys.argv[1]
def rd(p):
    w=wave.open(p); n=w.getnframes(); ch=w.getnchannels(); a=np.frombuffer(w.readframes(n),np.int16).astype(np.float32)/32768
    return a.reshape(-1,ch), w.getframerate()
def wr(p,a,sr=44100):
    w=wave.open(p,'wb'); w.setnchannels(a.shape[1]); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(a,-1,1)*32767).astype(np.int16).tobytes()); w.close()
def mp3(p,a,sr=44100,kbps=192):
    e=lameenc.Encoder(); e.set_bit_rate(kbps); e.set_in_sample_rate(sr); e.set_channels(a.shape[1]); e.set_quality(2)
    open(p,'wb').write(e.encode((np.clip(a,-1,1)*32767).astype(np.int16).tobytes())+e.flush())
def act_rms(a):
    m=a.mean(1); x=m[np.abs(m)>0.003]; return 20*np.log10(np.sqrt((x**2).mean())+1e-9)
def level(a,target):
    g=10**((target-act_rms(a))/20); a=a*g
    # soft limiter above -1.5 dBFS
    t=10**(-1.5/20); s=np.sign(a); x=np.abs(a)
    a=np.where(x>t, s*(t+(1-t)*np.tanh((x-t)/(1-t))), a)*0.97
    return a
# loops
for name,src,tgt in (('BG_Base','base_loop',-16.0),('BG_Bonus','bonus_loop',-15.0)):
    a=np.load(f'{S}/xs/{src}.npy'); a=level(a,tgt); wr(f'{S}/xs/out/{name}.wav',a)
    print(name, round(len(a)/44100,2),'s', round(act_rms(a),1))
# fanfares: drop the lead silence, 4 ms fade-in, 40 ms fade-out at the end
for name,src,tgt in (('WIN_Big','bigwin',-17),('WIN_Epic','epicwin',-16.5),('WIN_Mega','megawin',-16.8),('WIN_FsWin','fswin',-17),('WIN_TotalWin','totalwin',-17.5)):
    a,sr=rd(f'{S}/xs/wav/{src}.wav'); m=np.abs(a.mean(1))
    i0=max(0,np.argmax(m>0.006)-int(0.01*sr)); i1=len(m)-np.argmax(m[::-1]>0.002)
    a=a[i0:i1].copy(); f=int(0.004*sr); a[:f]*=np.linspace(0,1,f)[:,None]; g=int(0.04*sr); a[-g:]*=np.linspace(1,0,g)[:,None]
    a=level(a,tgt); mp3(f'{S}/xs/out/{name}.mp3',a)
    print(name, round(len(a)/sr,2),'s cut lead', round(i0/sr,2), round(act_rms(a),1))
