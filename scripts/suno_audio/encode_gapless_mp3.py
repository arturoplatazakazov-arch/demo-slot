import wave,numpy as np,sys,lameenc,struct
BR={1:32,2:40,3:48,4:56,5:64,6:80,7:96,8:112,9:128,10:160,11:192,12:224,13:256,14:320}
SRT={0:44100,1:48000,2:32000}
def frames(buf):
    i=0; out=[]
    while i+4<=len(buf):
        h=buf[i:i+4]
        if h[0]!=0xFF or (h[1]&0xE0)!=0xE0: raise SystemExit(f'lost sync at {i}')
        br=BR[h[2]>>4]*1000; sr=SRT[(h[2]>>2)&3]; pad=(h[2]>>1)&1
        L=144*br//sr+pad; out.append((i,L)); i+=L
    return out
def crc16(data):  # LAME tag CRC (CRC-16/ARC)
    c=0
    for b in data:
        c^=b
        for _ in range(8): c=(c>>1)^0xA001 if c&1 else c>>1
    return c
def encode_gapless(pcm, sr, ch=2, kbps=128, delay=576):
    e=lameenc.Encoder(); e.set_bit_rate(kbps); e.set_in_sample_rate(sr); e.set_channels(ch); e.set_quality(2)
    audio=e.encode(pcm)+e.flush()
    fr=frames(audio); n=len(pcm)//(2*ch)
    padding=len(fr)*1152-delay-n
    assert 0<=padding<4096, padding
    h=bytearray(audio[0:4]); h[2]&=~0x02  # same header, no padding bit
    L=144*kbps*1000//sr
    f=bytearray(L); f[0:4]=h
    o=4+(32 if ch==2 else 17)
    f[o:o+4]=b'Info'; f[o+4:o+8]=struct.pack('>I',3)
    f[o+8:o+12]=struct.pack('>I',len(fr)); f[o+12:o+16]=struct.pack('>I',len(audio)+L)
    t=o+16
    f[t:t+9]=b'LAME3.100'; f[t+9]=0x01        # tag rev 0, CBR
    f[t+10]=0xC4 if sr>=44100 else 0x00         # lowpass /100 (≈19.6 kHz)
    f[t+19]=0x00; f[t+20]=min(kbps,255)
    d=(delay<<12)|padding; f[t+21:t+24]=d.to_bytes(3,'big')
    f[t+28:t+32]=struct.pack('>I',len(audio)+L)  # music length
    f[t+34:t+36]=struct.pack('>H',crc16(bytes(f[:t+34])))
    return bytes(f)+audio, n, padding
if __name__=='__main__':
    src,ref,out=sys.argv[1:4]
    def load(p):
        w=wave.open(p); return np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2).astype(float)/32768, w.getframerate()
    x,sr=load(src); r,_=load(ref)
    def loud(a):
        hop=4096; q=np.array([np.sqrt((a[i:i+hop]**2).mean()) for i in range(0,len(a)-hop,hop)])
        return 20*np.log10(np.sqrt((np.sort(q)[len(q)//2:]**2).mean()))
    g=loud(r)-loud(x); x=x*10**(g/20); pk=np.abs(x).max()
    if pk>0.97: x*=0.97/pk
    data,n,pad=encode_gapless((x*32767).astype(np.int16).tobytes(), sr)
    open(out,'wb').write(data)
    print(out.split('/')[-1], f'{n} samples @{sr} = {n/sr:.3f}s, padding {pad}, gain {g:+.1f} dB -> {loud(x):.1f} dB (ref {loud(r):.1f}), {len(data)//1024} KB')
