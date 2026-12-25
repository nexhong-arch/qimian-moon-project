"""红蓝第 4 轮 C：放白噪音时，麦克风还听得见鼾声吗。只证明‘声学上分得开’，不等于鼾声识别已经验证"""
import json, math, numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, welch
fs=16000; T=60; n=fs*T; rng=np.random.default_rng(3); t=np.arange(n)/fs; pa=lambda db: 20e-6*10**(db/20); rms=lambda x: float(np.sqrt(np.mean(x**2))); R={}
def snore(f0=95,per=4.0,on=1.3):
    y=np.zeros(n)
    for k in range(int(T/per)):
        i=int((k*per+1.0)*fs); m=int(on*fs); tt=np.arange(m)/fs; f=f0*(1+.10*np.sin(2*np.pi*.7*tt+k)); ph=2*np.pi*np.cumsum(f)/fs; h=sum(np.exp(-((j*f0-380)/420)**2)*np.cos(j*ph+rng.uniform(0,6)) for j in range(1,18)); y[i:i+m]+=h*np.sin(np.pi*tt/on)**1.5
    return y
s=snore(); mk=np.convolve((np.abs(s)>0).astype(float),np.ones(80)/80,'same')>.5; s*=pa(55)/rms(s[mk])                             # 离人 0.6 m 的床头：鼾声 55 dB（中等）
room=sosfilt(butter(1,2000,'lp',fs=fs,output='sos'),rng.normal(size=n)); room*=pa(32)/rms(room)                                    # 夜里 32 dB 房间底噪
w=rng.normal(size=n); pink=sosfilt(butter(1,500,'lp',fs=fs,output='sos'),w)                                                      # 常见“白噪音”其实低频重
hp=sosfilt(butter(6,650,'hp',fs=fs,output='sos'),rng.normal(size=n)); hp=sosfilt(butter(1,2500,'lp',fs=fs,output='sos'),hp)        # 改过的：650 Hz 以下不放
def leak(x,db=62,thd=.02): x=x/rms(x); d=x+thd*(x**2-1)+thd*.5*x**3; return d/rms(d)*pa(db)                                         # 麦克风离喇叭约 35 mm，隔着底盖：62 dB（枕边约 42 dB）+ 喇叭失真
band=lambda x,a,b: sosfiltfilt(butter(4,[a,b],'bp',fs=fs,output='sos'),x)
def score(noise,a=70,b=420):
    x=band(s+room+noise,a,b); q=band(room+noise,a,b); fr=int(.1*fs); e=lambda z: 10*np.log10(np.add.reduceat(z**2,np.arange(0,n,fr))/fr+1e-18); E=e(x); M=np.add.reduceat(mk.astype(float),np.arange(0,n,fr))/fr>.6; q0=e(q); th=np.median(q0)+2*4.; return dict(snr=round(10*math.log10(np.mean(band(s,a,b)[mk]**2)/np.mean(q**2)),1),hit=round(float((E[M]>th).mean())*100),false=round(float((E[~M]>th).mean())*100,1))
R['none']=score(np.zeros(n)); R['lowheavy']=score(leak(pink)); R['shaped']=score(leak(hp)); R['shaped_loud']=score(leak(hp,70)); 
for nm,x in(('lowheavy',leak(pink)),('shaped',leak(hp)),('snore',s)): f,p=welch(x,fs,nperseg=2048); R['psd_'+nm]=[[round(float(a)),round(float(10*np.log10(b/4e-10+1e-12)),1)] for a,b in zip(f[4:400:6],p[4:400:6])]
# 手机/电机噪声：PWM 频率在不在耳朵能听到的范围
R['pwm']=dict(led_before=1000,led_after=20000,motor=25000,ear=16000)
json.dump(R,open('out/r4_audio.json','w'),ensure_ascii=False); print({k:v for k,v in R.items() if not k.startswith('psd')})
