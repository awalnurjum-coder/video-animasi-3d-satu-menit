# gabung: latar diam + zoom halus 24fps + teks nama + subtitle + audio
import json,sys,subprocess,os,numpy as np
from PIL import Image,ImageDraw,ImageFont
from frames import *
F='/usr/share/fonts/opentype/inter/'; f1=ImageFont.truetype(F+'Inter-SemiBold.otf',44); f2=ImageFont.truetype(F+'InterDisplay-Bold.otf',52)
W,H=1920,1080; T=D['T']; N=720; out=sys.argv[1]; lim=int(sys.argv[2]) if len(sys.argv)>2 else N
first=[int(a*12)+(1 if a else 0) for a,k in SHOTS]
def si(f): return max(i for i,a in enumerate(first) if f>=a)
# subtitle: pecah kalimat jadi potongan pendek
subs=[]
for l in LN if 'LN' in globals() else D['lines']:
  ws=l['text'].split(); ch=[];cur=[]
  for w in ws:
    cur.append(w); s=' '.join(cur)
    if (w[-1] in '.!?' and len(s)>12) or (w[-1]==',' and len(s)>30) or len(s)>42: ch.append(s);cur=[]
  if cur:
    s=' '.join(cur)
    if ch and len(s)<12: ch[-1]+=' '+s
    else: ch.append(s)
  n=sum(map(len,ch)); t=l['start']
  for c in ch:
    d=(l['end']-l['start'])*len(c)/n; subs.append((t,t+d,c,l['who'])); t+=d
def layer(s,who):
  im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im); w=d.textlength(s,font=f1); x,y=W/2-w/2,960
  d.rounded_rectangle((x-30,y-14,x+w+30,y+66),22,fill=(16,20,30,205)); d.text((x,y),s,font=f1,fill=(255,214,110) if who=='N' else (255,255,255)); return im
def name(s,x,c):
  im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im); w=d.textlength(s,font=f2)
  d.rounded_rectangle((x-w/2-34,836,x+w/2+34,918),24,fill=c+(240,)); d.text((x-w/2,843),s,font=f2,fill=(255,255,255)); return im
SL=[(a,b,layer(s,w)) for a,b,s,w in subs]
r1=next(a for (a,k) in SHOTS if k=='R'); n1=next(a for (a,k) in SHOTS if k=='N')
NM=[(.3,3.0,name('Fatimah',520,(46,140,131))),(.3,3.0,name('Awal',1400,(226,103,61))),(r1+.2,r1+2.9,name('Awal',1500,(226,103,61))),(n1+.2,n1+2.2,name('Fatimah',420,(46,140,131)))]
mask=np.zeros((720,1280,1),np.float32); a,b=int(.2*1280),int(.8*1280); mask[:,a:b]=1
for i in range(24): mask[:,a+i]=mask[:,b-1-i]=(i+.5)/24
def frame(f):
  im=Image.open(f'fr/{f:04d}.jpg').convert('RGB'); i=si(f); k=SHOTS[i][1]
  if k in 'NR' and f!=first[i]:
    base=np.asarray(Image.open(f'fr/{first[i]:04d}.jpg').convert('RGB'),np.float32); im=Image.fromarray((base*(1-mask)+np.asarray(im,np.float32)*mask+.5).astype(np.uint8))
  return im,i
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-i','mix.wav','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-t',str(lim/12),'-movflags','+faststart',out],stdin=subprocess.PIPE)
for g in range(lim*2):
  t=g/24
  if g%2==0: im,i=frame(g//2)
  e=first[i+1]/12 if i+1<len(first) else T; s=first[i]/12; u=(t-s)/(e-s); k=SHOTS[i][1]
  z=1+.055*(u if i%2==0 else 1-u) if k not in('phone',) else 1+.03*u
  cw,chh=1280/z,720/z; cx,cy=640,360 if k not in 'NR' else 330
  x0=min(max(cx-cw/2,0),1280-cw); y0=min(max(cy-chh/2,0),720-chh)
  o=im.resize((W,H),Image.LANCZOS,box=(x0,y0,x0+cw,y0+chh)).convert('RGBA')
  for q in NM:
    if q[0]<=t<q[1]:
      al=min(1,(t-q[0])/.2,(q[1]-t)/.2); L=q[2]
      if al<1: L=L.copy(); L.putalpha(L.getchannel('A').point(lambda v:int(v*al)))
      o.alpha_composite(L)
  for q in SL:
    if q[0]<=t<q[1]: o.alpha_composite(q[2]); break
  o=o.convert('RGB')
  if t>T-.5: o=Image.blend(o,Image.new('RGB',(W,H)),min(1,(t-T+.5)/.45))
  p.stdin.write(o.tobytes())
p.stdin.close(); p.wait()
if __name__=='__main__': print([s[2] for s in subs])
