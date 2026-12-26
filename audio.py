from tts import *
import json
SR=44100
def trim(x):
  e=np.convolve(np.abs(x),np.ones(441)/441,'same'); i=np.where(e>.012)[0]
  return x[max(0,i[0]-900):i[-1]+2500]
xs=[]
for w,t in L:
  x,_=say(t.replace('Baghdad','Bagdad').replace("Ma'mun",'Makmun'),3 if w=='N' else 8,.94,12); x=trim(x); x=x/np.sqrt(np.mean(x[np.abs(x)>.02]**2))*.13; xs.append(x)
speech=sum(map(len,xs))/SR
start,tail,T=0.9,1.6,60.0
gap=(T-start-tail-speech)/(len(xs)-1); print('speech',speech,'gap',gap)
v=np.zeros(int(T*SR)); t=start; tl=[]
for (w,s),x in zip(L,xs):
  i=int(t*SR); v[i:i+len(x)]+=x[:len(v)-i]; tl.append(dict(who=w,text=s,start=t,end=t+len(x)/SR)); t+=len(x)/SR+gap
# musik lembut: akor + petikan
rng=np.random.default_rng(3); m=np.zeros((len(v),2)); bpm=84; b=60/bpm
ch=[[57,60,64,67],[53,57,60,64],[60,64,67,71],[55,59,62,65]]
f=lambda n:440*2**((n-69)/12)
def add(s,d,fr,a,pan,k):
  i=int(s*SR); n=min(int(d*SR),len(v)-i)
  if n<=0:return
  q=np.arange(n)/SR; y=(np.sin(2*np.pi*fr*q)+.3*np.sin(4*np.pi*fr*q))*np.exp(-k*q)*np.minimum(1,q/.01)*np.minimum(1,(d-q)/.05)*a
  m[i:i+n,0]+=y*(1-pan); m[i:i+n,1]+=y*pan
for bar in range(int(T/(4*b))+1):
  c=ch[bar%4]; s=bar*4*b
  for j,n in enumerate(c): add(s,4*b,f(n),.05,.3+.13*j,.5)
  add(s,2*b,f(c[0]-12),.13,.5,1.2); add(s+2.5*b,1.5*b,f(c[0]-12),.09,.5,1.5)
  for e in range(8):
    if rng.random()<.6: add(s+e*b/2,1.0,f(rng.choice(c)+12),.045,rng.uniform(.25,.75),4)
q=np.arange(len(v))/SR
env=np.convolve(np.abs(v),np.ones(13230)/13230,'same'); duck=1-.62*np.clip(env/.03,0,1)
m*=(duck*np.minimum(1,(T-q)/1.6)*np.minimum(1,q/.2))[:,None]
out=v[:,None]*1.0+m*.9; out*=.89/np.abs(out).max()
sf.write('mix.wav',out,SR); sf.write('voice.wav',v,SR)
fps=12; N=int(T*fps); r=[]
for k in range(N):
  a=v[int(k*SR/fps):int((k+1)*SR/fps)]; sp=np.abs(np.fft.rfft(a*np.hanning(len(a)))); fr=np.fft.rfftfreq(len(a),1/SR)
  r.append([float(np.sqrt((a**2).mean())),float((sp*fr).sum()/(sp.sum()+1e-6))])
json.dump(dict(lines=tl,env=r,T=T,fps=fps),open('tl.json','w'),ensure_ascii=False,indent=0)
for l in tl: print(round(l['start'],2),round(l['end'],2),l['text'][:50])
