import bpy,json,math,random,sys,os
from mathutils import Vector as V, Matrix, Euler
import numpy as np
D=json.load(open('tl.json')); FPS=D['fps']; ENV=D['env']; LN=D['lines']; NF=len(ENV)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; R=random.Random(5)
def lin(h):
  h=h.lstrip('#'); f=lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
  return tuple(f(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)
MC={}
def mat(h,rough=.55,emit=0,metal=0,sss=0,coat=0):
  k=(h,rough,emit,metal,sss,coat)
  if k in MC: return MC[k]
  m=bpy.data.materials.new(h); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; I=b.inputs
  I['Base Color'].default_value=lin(h); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal
  if sss: I['Subsurface Weight'].default_value=sss; I['Subsurface Radius'].default_value=(.1,.04,.02); I['Subsurface Scale'].default_value=.4
  if coat: I['Coat Weight'].default_value=coat
  if emit: I['Emission Color'].default_value=lin(h); I['Emission Strength'].default_value=emit
  MC[k]=m; return m
COL=None
def col(n):
  global COL; COL=bpy.data.collections.new(n); S.collection.children.link(COL); return COL
def reg(o,m,p=None,smooth=True):
  for c in list(o.users_collection): c.objects.unlink(o)
  COL.objects.link(o)
  if m: o.data.materials.append(m)
  if smooth and o.type=='MESH': o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
  if p: o.parent=p
  return o
def empty(loc=(0,0,0),p=None,rot=(0,0,0)):
  o=bpy.data.objects.new('e',None); COL.objects.link(o); o.location=loc; o.rotation_euler=rot; o.parent=p; return o
def sph(loc,sc,m,p=None,rot=(0,0,0),seg=40):
  bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2); o=bpy.context.object
  o.location=loc; o.scale=(sc,)*3 if not hasattr(sc,'__len__') else sc; o.rotation_euler=rot; return reg(o,m,p)
def box(loc,sc,m,p=None,rot=(0,0,0),bev=.02):
  bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.data.transform(Matrix.Diagonal((*sc,1)))
  o.location=loc; o.rotation_euler=rot; reg(o,m,p,False)
  if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3
  return o
def cyl(loc,r,h,m,p=None,rot=(0,0,0),r2=None,bev=.01,seg=48):
  bpy.ops.mesh.primitive_cone_add(vertices=seg,radius1=r,radius2=r if r2 is None else r2,depth=h); o=bpy.context.object
  o.location=loc; o.rotation_euler=rot; reg(o,m,p,False)
  if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3
  for f in o.data.polygons: f.use_smooth=len(f.vertices)==4
  return o
def tor(loc,R1,r,m,p=None,rot=(0,0,0),sc=(1,1,1)):
  bpy.ops.mesh.primitive_torus_add(major_radius=R1,minor_radius=r,major_segments=56,minor_segments=14); o=bpy.context.object
  o.location=loc; o.rotation_euler=rot; o.scale=sc; return reg(o,m,p)
def tube(pts,r,m,p=None):
  c=bpy.data.curves.new('c','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=4; c.use_fill_caps=True
  s=c.splines.new('NURBS'); s.points.add(len(pts)-1)
  for q,a in zip(s.points,pts): q.co=(*a,1)
  s.use_endpoint_u=True; s.order_u=3; return reg(bpy.data.objects.new('t',c),m,p,False)
FONT=bpy.data.fonts.load('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf')
def text(t,loc,size,m,p=None,rot=(math.pi/2,0,0),ex=.02):
  c=bpy.data.curves.new('x','FONT'); c.body=t; c.font=FONT; c.size=size; c.extrude=ex; c.bevel_depth=ex*.25; c.align_x='CENTER'; c.align_y='CENTER'
  o=reg(bpy.data.objects.new('x',c),m,p,False); o.location=loc; o.rotation_euler=rot; return o
def light(kind,loc,e,c,size=1,tgt=None,p=None):
  l=bpy.data.lights.new('l',kind); l.energy=e; l.color=lin(c)[:3]
  if kind=='AREA': l.size=size
  else: l.shadow_soft_size=size
  o=bpy.data.objects.new('l',l); COL.objects.link(o); o.location=loc; o.parent=p
  if tgt: o.rotation_euler=(V(tgt)-V(loc)).to_track_quat('-Z','Y').to_euler()
  return o
def link(o,a,b):  # letakkan silinder unit di antara a dan b
  a,b=V(a),V(b); d=b-a; o.location=(a+b)/2; o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y'); o.scale=(1,1,d.length)

# ================= KARAKTER =================
class Char:
  def __init__(s,x,yaw,fem):
    s.fem=fem; s.x=x; s.root=empty((x,.25,0),rot=(0,0,yaw)); r=s.root
    skin=mat('#E3A67C' if fem else '#C98A60',.5); s.skin=skin
    cl=mat('#2E8C83' if fem else '#E2673D',.85); s.cl=cl
    dark=mat('#23191A',.35)
    s.body=empty((0,0,1.0),r)
    b=s.body
    sph((0,.02,.18),(.40,.29,.52),cl,b)
    sph((0,.02,.45),(.43,.25,.21),cl,b)
    if not fem:
      cyl((0,0,.68),.13,.2,skin,b); tor((0,-.01,.64),.155,.05,mat('#B94A26',.85),b)
      tube([(-.05,-.2,.6),(-.06,-.285,.45),(-.06,-.30,.3)],.012,mat('#F6E7D2',.7),b); tube([(.05,-.2,.6),(.06,-.285,.45),(.06,-.30,.3)],.012,mat('#F6E7D2',.7),b)
    s.head=empty((0,0,.78),b); h=s.head
    c=(0,0,.36)
    sph(c,(.36,.345,.38),skin,h)
    # mata
    s.eye=[];s.lid=[];s.brow=[]
    for sx in(-1,1):
      e=empty((sx*.135,-.312,.40),h,rot=(0,0,sx*.30)); s.eye.append(e)
      sph((0,0,0),(.066,.035,.080),mat('#FFFFFF',.2,coat=.5),e)
      ir=empty((0,-.024,0),e); e['i']=1
      sph((0,0,0),(.040,.017,.050),mat('#4A2A1A' if fem else '#2F2320',.15,coat=1),ir); sph((.014,-.014,.018),.0115,mat('#FFFFFF',.2,emit=1.5),ir)
      s.lid.append(ir)
      if fem:
        tube([(-.07*1,-.012,.035),(-.045,-.034,.075),(0,-.04,.09),(.045,-.034,.075),(.07,-.012,.035)],.010,dark,e)
      bw=tube([(-.065,0,-.008),(0,-.014,.012),(.065,0,-.008)],.014 if fem else .019,mat('#3A241C',.7),h)
      bw.location=(sx*.14,-.318,.535); bw.rotation_euler=(-.35,sx*.30,sx*.32); s.brow.append(bw)
      sph((sx*.215,-.262,.285),(.055,.02,.036),mat('#E8876E' if fem else '#C97353',.7),h,rot=(0,0,sx*.65))
    sph((0,-.355,.325),(.042,.042,.036),skin,h)
    # mulut
    s.mouth=empty((0,-.325,.205),h,rot=(.28,0,0))
    sph((0,0,0),(.085,.03,.07),mat('#4A1216',.6),s.mouth); s.tongue=sph((0,-.012,-.030),(.052,.022,.028),mat('#D9626A',.5),s.mouth)
    s.teeth=sph((0,-.016,.042),(.056,.018,.016),mat('#FFFDF6',.3),s.mouth)
    s.smile=tube([(-.085,.022,.03),(-.045,-.006,-.004),(0,-.014,-.014),(.045,-.006,-.004),(.085,.022,.03)],.0105,mat('#8C3B34',.6),h); s.smile.location=(0,-.338,.205)
    if fem:
      hj=mat('#F2C14E',.9); hj2=mat('#E0A934',.9)
      o=sph((0,.075,.385),(.435,.40,.455),hj,h)                    # kerudung
      # bukaan wajah: potong elips
      cut=sph((0,-.42,.35),(.305,.50,.335),None,h); cut.hide_render=True; cut.display_type='WIRE'
      bo=o.modifiers.new('x','BOOLEAN'); bo.object=cut; bo.operation='DIFFERENCE'; bo.solver='EXACT'
      pts=[]
      for i in range(41):
        a=i/40*2*math.pi; x=.302*math.cos(a); z=.35+.333*math.sin(a)
        q=1-(x/.435)**2-((z-.385)/.455)**2; pts.append((x,.075-.40*math.sqrt(max(q,0))+.0,z))
      tube(pts,.026,hj2,h)
      cyl((0,.01,.02),.40,.36,hj,h,r2=.26,bev=.06); tor((0,-.02,-.02),.29,.075,hj2,h,rot=(.18,.1,0)); tor((0,0,-.10),.35,.07,hj,h,rot=(.05,-.12,0))
      sph((.17,-.29,-.06),.028,mat('#F5F0E6',.2,metal=.3),h)
    else:
      ha=mat('#2A1D1B',.75)
      for q,sc in [((0,.09,.44),(.385,.34,.375)),((-.12,-.17,.70),(.17,.15,.12)),((.08,-.19,.71),(.19,.15,.12)),((.23,-.08,.66),(.14,.17,.13)),((-.25,-.06,.64),(.12,.17,.14)),((0,.0,.76),(.24,.24,.11))]: sph(q,sc,ha,h)
      for sx in(-1,1):
        sph((sx*.355,.02,.34),(.05,.07,.09),skin,h)
        tor((sx*.138,-.372,.40),.105,.0125,mat('#1C1C22',.25,coat=.6),h,rot=(math.pi/2,0,sx*.22),sc=(1,.98,1)); tube([(sx*.238,-.35,.41),(sx*.33,-.2,.41),(sx*.36,0,.40)],.011,mat('#1C1C22',.25,coat=.6),h)
      tube([(-.036,-.385,.41),(0,-.40,.42),(.036,-.385,.41)],.011,mat('#1C1C22',.25,coat=.6),h)
    # headphone
    hp=mat('#2B2D3A',.35,coat=.4); ac=mat('#F3EDE2',.5); w=.455 if fem else .41
    t=[(w*math.cos(a),.05,.38+(.50 if fem else .485)*math.sin(a)) for a in np.linspace(0,math.pi,15)]; tube(t,.030,hp,h)
    for sx in(-1,1):
      cyl((sx*(w-.005),.04,.36),.125,.10,hp,h,rot=(0,math.pi/2,0),bev=.03); cyl((sx*(w+.05),.04,.36),.08,.02,mat('#E2673D' if fem else '#2E8C83',.4),h,rot=(0,math.pi/2,0))
    # lengan (ruang root)
    s.arm=[]
    for sx in(-1,1):
      up=cyl((0,0,0),.105,1,cl,r,bev=0); lo=cyl((0,0,0),.092,1,cl,r,r2=.078,bev=0); sh=sph((0,0,0),.125,cl,r,seg=24); el=sph((0,0,0),.105,cl,r,seg=24)
      ha=empty((0,0,0),r); sph((0,0,.05),(.075,.05,.085),skin,ha,seg=24)
      for k in range(4): sph(((k-1.5)*.036,-.004,.135-.012*abs(k-1.5)),(.021,.024,.055),skin,ha,seg=16)
      sph((-sx*.078,-.01,.06),(.024,.024,.05),skin,ha,rot=(0,-sx*.7,0),seg=16)
      cf=tor((0,0,-.02),.07,.024,mat('#F6E7D2',.8) if fem else mat('#B94A26',.85),ha)
      s.arm.append((sx,up,lo,sh,el,ha))
  def pose(s,f,talk,amp,bright,mood):
    t=f/FPS; ph=1.7 if s.fem else 4.1; n=lambda w,k=0:math.sin(t*w+ph+k)+.5*math.sin(t*w*1.83+ph*2+k)
    g=talk
    s.body.location=(0,0,1.0+.008*math.sin(t*2+ph)); s.body.rotation_euler=(.05+.05*g+.012*n(1.1),.018*n(.8),.05*n(.6))
    nod=0
    if g<.5: nod=.10*max(0,math.sin(t*2.6+ph))**3
    s.head.rotation_euler=(-.02+.05*n(2.1)*(.4+.6*g)+nod+.10*amp-.05*mood, .045*n(1.3), .10*n(.9)+(.07*n(1.9) if g>.5 else 0))
    # kedip
    per=3.1 if s.fem else 3.7; b=((t+ph)%per); bl=1-max(0,1-abs(b-.12)/.12)*.93
    gx=.012*max(-1,min(1,n(.7)))
    for e,ir,bw in zip(s.eye,s.lid,s.brow):
      e.scale=(1,1,bl*(1+.10*mood)); ir.location=(gx,-.024,.004*n(.5)); bw.location.z=.548+.022*mood+.020*amp+.006*n(1.5)
    o=min(1,amp*1.25); o=0 if o<.10 else o
    wd=1.05-.42*(1-bright)*o
    s.mouth.scale=(wd if o else .01,1 if o else .01,.18+.95*o if o else .01); s.smile.scale=(1,1,1.1) if not o else (.01,)*3
    # lengan
    for i,(sx,up,lo,sh,el,ha) in enumerate(s.arm):
      A=V((sx*.40,-.0,1.47)); rest=V((sx*.27,-.60,1.16))
      ges=V((sx*(.42+.07*n(2.3,i)),-.60+.05*n(1.7,i),1.42+.11*n(2.9,i*2)))
      k=g*(.5+.5*math.sin(t*.9+i*2.2+ph)); k=k*k*(3-2*k)
      if s.wave and sx==s.wave: ges=V((sx*(.84+.07*math.sin(t*9)),-.34,1.93)); k=1
      H=rest.lerp(ges,k); d=H-A; L=.40; m=(A+H)/2; h=math.sqrt(max(0,L*L-d.length**2/4)) if d.length<2*L else 0
      if d.length>2*L: H=A+d.normalized()*2*L; m=(A+H)/2
      pole=V((sx*.8,.25,-.75)); pole-=d.normalized()*pole.dot(d.normalized()); E=m+pole.normalized()*h
      link(up,A,E); link(lo,E,H); sh.location=A; el.location=E; ha.location=H
      di=(H-E).normalized().lerp(V((0,-.35,1)),k*.75); ha.rotation_mode='QUATERNION'; ha.rotation_quaternion=di.to_track_quat('Z','Y') @ Euler((0,0,sx*.5*(1-k))).to_quaternion()
  wave=0

# ================= STUDIO =================
studio=col('studio')
wood=mat('#8A5636',.45,coat=.2)
box((0,0,-.05),(14,10,.1),mat('#4A3140',.6),bev=0); box((0,2.3,2.5),(14,.2,6),mat('#27465A',.9),bev=0)
cyl((0,.1,.012),2.6,.03,mat('#C9803F',.95))
for i in range(22): # panel akustik kayu
  box((-4.4+i*.115,2.14,2.2),(.06,.12,4.4),mat('#9C6239',.6),bev=.01)
# ceruk lengkung bergaya geometris di tengah
def arch(x,w,hh,y,m):
  P=[(x-w,y,.9),(x-w,y,.9+hh*.6)]+[(x-w*math.cos(a)*(1),y,.9+hh*.6+w*1.25*math.sin(a)) for a in np.linspace(0.15,math.pi-.15,11)]+[(x+w,y,.9+hh*.6),(x+w,y,.9)]
  tube(P,.045,m)
neon=mat('#FFB25C',.5,emit=7)
arch(0,1.02,2.2,2.12,neon)
text('NGOBROL',(0,2.13,2.98),.36,mat('#FFF1DC',.5,emit=4)); text('ILMU',(0,2.13,2.60),.44,mat('#FF7A4D',.5,emit=5))
# rak buku kanan
sh=empty((3.0,1.95,0)); pal=['#E2673D','#F2C14E','#2E8C83','#F3EDE2','#B5485A','#5B84B1']
for z in(1.1,1.85,2.6,3.35):
  box((0,0,z),(2.5,.42,.06),wood,sh); x=-1.15
  while x<1.05:
    if R.random()<.14: x+=.16; continue
    w=R.uniform(.06,.12); hh=R.uniform(.38,.56); box((x+w/2,0,z+.03+hh/2),(w,.3,hh),mat(R.choice(pal),.7),sh,rot=(0,R.choice([0,0,0,.08]),0),bev=.01); x+=w+.012
box((-1.27,0,2.2),(.06,.42,2.5),wood,sh); box((1.27,0,2.2),(.06,.42,2.5),wood,sh)
# tanaman
cyl((-2.75,1.45,.75),.2,.4,mat('#F3EDE2',.6),r2=.26); cyl((-2.75,1.45,.28),.3,.56,wood)
for i in range(13):
  a=i*2.4; L=R.uniform(.5,.85); tube([(-2.75,1.45,.95),(-2.75+.18*math.cos(a),1.45+.12*math.sin(a),.95+L*.8),(-2.75+.5*math.cos(a),1.45+.3*math.sin(a),.95+L)],.012,mat('#3F7D4E',.6))
  sph((-2.75+.5*math.cos(a),1.45+.3*math.sin(a),.97+L),(.17,.075,.03),mat('#4F9A5E',.5),rot=(0,R.uniform(-.7,.1),a),seg=20)
# meja
cyl((0,-.72,1.0),1.0,.09,wood,bev=.03,seg=96).scale=(1.9,.62,1); cyl((0,-.6,.48),.32,.95,mat('#2B2D3A',.5))
def mic(x,s):
  m=mat('#2B2D3A',.35,metal=.4); cyl((x,-1.0,1.06),.13,.04,m); tube([(x,-1.0,1.06),(x+s*.03,-1.0,1.2),(x-s*.02,-.93,1.32)],.018,m)
  e=empty((x-s*.02,-.90,1.36),rot=(-.95,0,0)); cyl((0,0,0),.072,.17,m,e,bev=.02); sph((0,0,.11),(.085,.085,.095),mat('#4A4D5E',.9),e); tor((0,0,.06),.078,.012,mat('#F2C14E',.4),e)
mic(-1.0,-1); mic(1.0,1)
for x,c in((-1.52,'#F2C14E'),(1.52,'#2E8C83')):
  cyl((x,-.72,1.13),.075,.17,mat(c,.4,coat=.5)); tor((x+(-.08 if x<0 else .08),-.72,1.13),.045,.014,mat(c,.4,coat=.5),rot=(math.pi/2,0,0)); cyl((x,-.72,1.205),.064,.02,mat('#3A1E12',.2),bev=0)
box((0,-.82,1.075),(.5,.34,.05),mat('#B5485A',.7),rot=(0,0,.12)); box((.02,-.82,1.125),(.44,.32,.05),mat('#F3EDE2',.7),rot=(0,0,-.1))
nad=Char(-1.0,.36,True); rak=Char(1.0,-.36,False)
for x in(-1,1): # kursi
  box((x*1.04,.62,1.15),(.86,.14,1.1),mat('#3A3F58',.9),rot=(0,0,-x*.36),bev=.06)
light('AREA',(-3,-4,5),330,'#FFE2BF',2.2,(0,0,1.3)); light('AREA',(3.6,-3.4,3.2),130,'#BFD8FF',2.5,(0,0,1.3)); light('AREA',(0,1.9,4.6),160,'#FFB070',1.5,(0,-.3,1.4))
light('POINT',(0,1.8,2.2),45,'#FF9A4A',.3); light('POINT',(3,1.2,2.6),30,'#FFC98A',.3); light('POINT',(-3.3,1.3,2.6),35,'#3FB8AE',.3)
# ponsel melayang
phone=empty((0,-.6,1.95)); box((0,0,0),(.40,.05,.76),mat('#1C1C22',.25,coat=.6),phone,bev=.045); box((0,-.027,0),(.35,.01,.70),mat('#1E6E78',.3,emit=1.2),phone,bev=.02)
for i,wd in enumerate((.18,.24,.14,.22,.10)): box((-.14+wd/2,-.036,.25-i*.105),(wd,.008,.045),mat(['#F2C14E','#FFF1DC','#FF7A4D','#FFF1DC','#F2C14E'][i],.4,emit=2.5),phone,bev=.005)

# ================= PERPUSTAKAAN =================
lib=col('lib'); O=V((40,0,0)); lr=empty(O)
stone=mat('#D9B98A',.9); box((0,0,-.05),(12,9,.1),mat('#A5653F',.7),lr,bev=0); box((0,2.6,3),(12,.2,7),mat('#1F5560',.9),lr,bev=0)
for z in(.8,1.75,2.7):
  for bx in(-3.0,3.0):
    box((bx,2.25,z),(2.6,.5,.08),wood,lr); x=-1.2
    while x<1.1:
      w=R.uniform(.08,.16); hh=R.uniform(.5,.76); box((bx+x+w/2,2.2,z+.04+hh/2),(w,.36,hh),mat(R.choice(pal),.7),lr,bev=.012); x+=w+.014
def larch(x,w,z0,hh,y,m,r=.07):
  P=[(x-w,y,z0),(x-w,y,z0+hh)]+[(x-w*math.cos(a)*1.0,y,z0+hh+w*1.35*math.sin(a)) for a in np.linspace(.15,math.pi-.15,11)]+[(x+w,y,z0+hh),(x+w,y,z0)]
  tube(P,r,m,lr)
larch(0,1.35,0,2.0,2.4,stone,.14); 
for a in(-4.45,-1.55,1.55,4.45): cyl((a,2.1,1.9),.13,3.8,stone,lr,r2=.11); cyl((a,2.1,3.8),.24,.2,stone,lr,r2=.2)
box((0,2.48,1.6),(2.5,.05,3.2),mat('#FFC46E',.6,emit=.9),lr,bev=0)
for i in range(-3,4):
  box((i*.36,2.42,1.8),(.035,.05,3.6),mat('#6E4128',.7),lr,bev=0); box((0,2.42,1.8+i*.42),(2.6,.05,.035),mat('#6E4128',.7),lr,bev=0)
box((0,-.1,.80),(3.6,1.5,.1),wood,lr,bev=.03)
for sx in(-1.6,1.6): box((sx,-.1,.4),(.12,1.2,.8),wood,lr)
def book(m,p,sc=1):
  e=empty((0,0,0),p); 
  for sx in(-1,1):
    box((sx*.27*sc,0,.05*sc),(.54*sc,.74*sc,.03*sc),m,e,rot=(0,-sx*.18,0),bev=.01); box((sx*.25*sc,-.0,.085*sc),(.49*sc,.68*sc,.055*sc),mat('#FBF1DA',.85),e,rot=(0,-sx*.18,0),bev=.012)
    for k in range(5): box((sx*.25*sc,(.24-k*.11)*sc,.116*sc),((.34 if k%2 else .39)*sc,.022*sc,.004),mat('#6B4A3A',.8),e,rot=(0,-sx*.18,0),bev=0)
  return e
main=book(mat('#2E8C83',.6),lr,1.55); main.location=(0,-.25,.86)
bk=[];nm=['YUNANI','PERSIA','INDIA']
for i,c in enumerate(('#5B84B1','#B5485A','#E2673D')):
  e=empty((0,0,0),lr); box((0,0,0),(.62,.15,.84),mat(c,.6),e,bev=.03); box((.02,0,0),(.62,.10,.79),mat('#FBF1DA',.85),e,bev=.01); text(nm[i],(0,-.085,.02),.125,mat('#FFF1DC',.5,emit=.6),e,ex=.006); 
  for z in(.26,-.26): box((0,-.076,z),(.46,.008,.014),mat('#F2C14E',.4,emit=.3),e,bev=0)
  bk.append(e)
kh=empty((0,0,0),lr); box((0,.09,.02),(2.75,.08,.92),mat('#173F48',.6),kh,bev=.05); box((0,.10,.02),(2.87,.06,1.04),mat('#D9A441',.35,metal=.7),kh,bev=.05); text('AL-KHAWARIZMI',(0,0,.20),.27,mat('#FFE2A6',.4,emit=.7),kh); khA=text('algoritma',(0,0,-.17),.25,mat('#FF9A5C',.4,emit=1),kh)
# astrolab
al=empty((1.25,-.2,1.22),lr); br=mat('#D9A441',.28,metal=.9); cyl((0,0,0),.30,.035,br,al,rot=(math.pi/2,0,0)); tor((0,-.02,0),.28,.022,br,al,rot=(math.pi/2,0,0)); tor((0,-.035,-.05),.16,.014,br,al,rot=(math.pi/2,0,0)); arm=box((0,-.05,0),(.52,.015,.035),mat('#8A5A1E',.3,metal=.8),al); tor((0,0,.35),.05,.012,br,al,rot=(math.pi/2,0,0)); cyl((0,.03,-.34),.13,.05,wood,al)
for x,z in((-1.35,1.0),(-1.15,.93)): cyl((x,-.25,.90),.05,.62,mat('#F3E3BE',.8),lr,rot=(math.pi/2,0,.3 if x<-1.2 else -.15))
cyl((-1.3,.25,.95),.07,.2,mat('#F6EAD2',.6),lr); fl=sph((-1.3,.25,1.13),(.028,.028,.065),mat('#FFB347',.5,emit=18),lr)
light('AREA',O+V((-3,-4,4.5)),300,'#FFD9A6',2.5,O+V((0,0,1))); light('AREA',O+V((3.5,-3,3)),90,'#9FD6E0',2,O+V((0,0,1))); light('AREA',O+V((0,2.2,3)),150,'#FFB765',2,O+V((0,-1,.8)))

# ================= KOTA BUNDAR =================
city=col('city'); C=V((80,0,0)); cr=empty(C); sand=mat('#D8A867',.9); sand2=mat('#C48F55',.9); teal=mat('#2FA39A',.35,coat=.4); gold=mat('#F0B93A',.3,metal=.7)
cyl((0,0,-.1),9,.2,mat('#B98350',.95),cr,bev=0); tube([(-9,-2.6,.01),(-4,-3.1,.01),(0,-3.9,.01),(4,-3.2,.01),(9,-4.6,.01)],.32,mat('#2F8FA8',.15,coat=.6),cr).scale=(1,1,.12)
def ring(r,h,th,m):
  n=72
  for i in range(n):
    a=2*math.pi*(i+.5)/n
    if any(abs((a-q+math.pi)%(2*math.pi)-math.pi)<.05 for q in(math.pi/4,3*math.pi/4,5*math.pi/4,7*math.pi/4)): continue
    box((r*math.cos(a),r*math.sin(a),h/2),(th,2*math.pi*r/n*1.02,h),m,cr,rot=(0,0,a),bev=0)
    if i%2==0: box((r*math.cos(a),r*math.sin(a),h+.035),(th,.07,.07),m,cr,rot=(0,0,a),bev=0)
ring(2.9,.42,.16,sand); ring(2.25,.34,.10,sand2)
for q in range(4):
  a=math.pi/4+q*math.pi/2
  for d in(-.085,.085):
    cyl((2.9*math.cos(a+d),2.9*math.sin(a+d),.35),.15,.7,sand,cr); sph((2.9*math.cos(a+d),2.9*math.sin(a+d),.70),(.15,.15,.16),teal,cr,seg=20)
for i in range(150):
  a=R.uniform(0,2*math.pi); r=R.uniform(1.25,2.08); w=R.uniform(.12,.22); hh=R.uniform(.12,.32)
  if min(abs((a-(math.pi/4+q*math.pi/2)+math.pi)%(2*math.pi)-math.pi) for q in range(4))<.09: continue
  box((r*math.cos(a),r*math.sin(a),hh/2),(w,w*.9,hh),mat(R.choice(['#E3BD86','#D3A063','#EACB9A','#C98F58']),.9),cr,rot=(0,0,a),bev=.008)
  if R.random()<.12: sph((r*math.cos(a),r*math.sin(a),hh),(w*.42,)*3,teal,cr,seg=16)
for i in range(60):
  a=R.uniform(0,2*math.pi); r=R.uniform(3.3,6)
  x,y=r*math.cos(a),r*math.sin(a)
  if -5<y<-2.2: continue
  cyl((x,y,.16),.018,.32,mat('#7A4E2B',.8),cr,bev=0,seg=8); sph((x,y,.36),(.15,.15,.09),mat('#5E8F4A',.8),cr,seg=12)
box((0,0,.28),(1.0,1.0,.56),mat('#EACB9A',.85),cr); cyl((0,0,.62),.36,.16,sand,cr); sph((0,0,.72),(.36,.36,.42),teal,cr); cyl((0,0,1.22),.012,.2,gold,cr,bev=0); sph((0,0,1.18),.035,gold,cr,seg=16)
for sx in(-1,1):
  for sy in(-1,1): cyl((sx*.55,sy*.55,.5),.06,1.0,sand,cr); sph((sx*.55,sy*.55,1.02),(.075,.075,.1),teal,cr,seg=16)
ct=empty((0,0,0),cr); text('BAGHDAD',(0,0,0),.5,mat('#FFF1DC',.4,emit=1.4),ct)
pages=[]
for i in range(46):
  e=empty((0,0,0),cr); m=mat(R.choice(['#FFE9BE','#FFD27A','#FFF6E0']),.6,emit=3.2)
  for sx in(-1,1): box((sx*.05,0,0),(.10,.14,.012),m,e,rot=(0,-sx*.35,0),bev=0)
  pages.append((e,R.uniform(0,6.28),R.uniform(1.2,4.6),R.uniform(0,1),R.uniform(.7,1.5)))
sun=light('SUN',C+V((0,0,5)),3.2,'#FFD9A0',.05,C+V((2.5,3,0))); cfill=light('AREA',C+V((-4,-6,5)),260,'#8FC4E0',4,C)

# gabungkan semua benda diam agar render cepat
def optimize():
  bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
  roots={nad.root,rak.root,phone,kh,arm,fl,ct,*bk,*[p[0] for p in pages]}
  def anim(o):
    while o:
      if o in roots: return True
      o=o.parent
    return False
  new=[]
  for c in(studio,lib,city):
    st=[o for o in c.objects if o.type in('MESH','CURVE','FONT') and not anim(o)]
    dy=[o for o in c.objects if o.type in('MESH','CURVE','FONT') and anim(o) and not o.hide_render]
    done=[]
    for o in st:
      me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg); me.transform(o.matrix_world); done.append(bpy.data.objects.new('s',me))
    for o in dy:
      if o.type=='MESH' and not o.modifiers: continue
      new.append((o,bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg)))
    for o in st: bpy.data.objects.remove(o)
    for o in done: c.objects.link(o)
    bpy.context.view_layer.update()
    with bpy.context.temp_override(active_object=done[0],selected_editable_objects=done,selected_objects=done): bpy.ops.object.join()
  for o,me in new:
    if o.type=='MESH': o.modifiers.clear(); o.data=me
    else:
      q=bpy.data.objects.new(o.name,me)
      for c in o.users_collection: c.objects.link(q)
      q.parent=o.parent; q.location=o.location; q.rotation_euler=o.rotation_euler; q.scale=o.scale
      for ch in(nad,rak):
        if ch.smile==o: ch.smile=q
        ch.brow=[q if b==o else b for b in ch.brow]
      if o==khA: globals()['khA']=q
      bpy.data.objects.remove(o)
  for ch in(nad,rak):
    for o in list(ch.head.children):
      if o.hide_render: bpy.data.objects.remove(o)
optimize()
world=bpy.data.worlds.new('w'); S.world=world; world.use_nodes=True; BG=world.node_tree.nodes['Background']
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera=cam

# ================= SHOT =================
s0=lambda i:LN[i]['start']-.45
mid=lambda i,k:LN[i]['start']+(LN[i]['end']-LN[i]['start'])*k
SH=[(0,'wide'),(mid(0,.45),'phone'),(s0(1),'R'),(s0(2),'N'),(mid(2,.22),'khaw'),(mid(2,.62),'cityday'),(s0(3),'R'),(s0(4),'N'),(mid(4,.30),'books'),(s0(5),'R'),(s0(6),'wide'),(mid(6,.36),'N'),(s0(7),'R'),(s0(8),'N'),(mid(8,.27),'fall'),(s0(9),'R'),(s0(10),'N'),(mid(10,.45),'end')]
def shot(t):
  for i in range(len(SH)-1,-1,-1):
    if t>=SH[i][0]-1e-6: return i,SH[i][1],t-SH[i][0],(SH[i+1][0] if i+1<len(SH) else D['T'])-SH[i][0]
def look(o,loc,tg,lens): o.location=loc; o.rotation_euler=(V(tg)-V(loc)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
ease=lambda x:(lambda x:x*x*(3-2*x))(max(0,min(1,x)))
emax=np.percentile([e[0] for e in ENV if e[0]>.01],88)
def setup(f):
  t=f/FPS; i,k,u,d=shot(t+1e-4)
  who=None;tk=0
  for l in LN:
    if l['start']-.2<=t<=l['end']+.15: who=l['who']; tk=min(1,(t-l['start']+.25)/.4,(l['end']+.3-t)/.4)
  a=min(1,(ENV[f][0]/emax)); br=max(0,min(1,(ENV[f][1]-700)/2200))
  for ch,n in((nad,'N'),(rak,'R')):
    ch.wave=0
    if k=='end' and t>LN[10]['end']-1.3: ch.wave=-1 if n=='N' else 1
    sp=who==n; ch.pose(f,max(0,tk) if sp else 0,a if sp else 0,br,.9 if(n=='R' and who=='R' and i in(2,12,15)) else(.5 if sp else .15))
  st=k in('wide','phone','R','N','end'); lb=k in('khaw','books'); ci=k in('cityday','fall')
  studio.hide_render=not st; lib.hide_render=not lb; city.hide_render=not ci
  BG.inputs[0].default_value=lin('#6E7FA8' if st else '#8E7A5E' if lb else '#7FB6CC'); BG.inputs[1].default_value=.22 if st else .3 if lb else .75
  ps=k=='phone'
  for o in[phone,*phone.children]: o.hide_render=not ps
  phone.scale=(ease(u/.5+.02),)*3; phone.location=(0,-.75,1.86+.03*math.sin(t*2.2)); phone.rotation_euler=(-.08,0,.35*math.sin(t*1.3))
  if k in('wide','end'): look(cam,(0,-6.3,2.15),(0,0,1.72),44)
  elif k=='phone': look(cam,(0,-5.0,2.05),(0,0,1.78),44)
  elif k=='N': look(cam,(-.38,-3.75,1.98),(-.93,.1,1.93),50)
  elif k=='R': look(cam,(.38,-3.75,1.98),(.93,.1,1.93),50)
  elif lb:
    look(cam,O+V((0,-5.0,2.35)),O+V((0,0,1.45)),36); kh.location=(0,-.45,2.12)
    for j,e in enumerate(bk):
      q=ease((u-.25*j)/.5); w=ease((u-(d*.50+.22*j))/.7); p=V(((j-1)*1.15,-.45,2.15+.05*math.sin(t*2+j))).lerp(V((0,-.3,1.15)),w); e.location=p; e.scale=(max(.001,q*(1-w)),)*3; e.rotation_euler=(-.05,0,.12*math.sin(t*1.5+j)+w*2)
    for o in[x for e in bk for x in e.children]: o.hide_render=k!='books'
    kp=ease(u/.5); kh.scale=(max(.001,kp),)*3; 
    for o in kh.children: o.hide_render=k!='khaw'
    khA.scale=(max(.001,ease((u-.8)/.4)),)*3; arm.rotation_euler=(0,t*1.2,0); fl.scale=(.028,.028,.065*(1+.15*math.sin(t*17)))
  else:
    n=k=='fall'; g=ease(u/(d*.42)) if n else 0; ang=-.35
    look(cam,C+V((7.4*math.sin(ang),-7.4*math.cos(ang),4.3 if not n else 3.9)),C+V((0,0,.75)),40)
    ct.location=(0,0,2.0); ct.rotation_euler=(0,0,ang); [setattr(o,'hide_render',n) for o in ct.children]; ct.scale=(max(.001,ease(u/.5)),)*3
    sun.data.energy=3.2*(1-g*.93); sun.data.color=lin('#FFD9A0')[:3] if g<.5 else lin('#FF8A5A')[:3]; cfill.data.energy=260*(1-.6*g); cfill.data.color=lin('#8FC4E0')[:3] if g<.5 else lin('#5E6FC0')[:3]
    BG.inputs[0].default_value=tuple(np.array(lin('#7FB6CC'))*(1-g)+np.array(lin('#1B2350'))*g); BG.inputs[1].default_value=.75-.3*g
    for e,a0,rr,dl,hh in pages:
      for o in e.children: o.hide_render=not n
      q=ease((u-d*.40-dl*1.4)/2.6); r=rr*q; e.location=(r*math.cos(a0+q*1.4),r*math.sin(a0+q*1.4),.7+hh*2.1*math.sin(q*2.0)); e.scale=(max(.001,min(1,q*5))*1.5,)*3; e.rotation_euler=(.6+.3*math.sin(t*3+a0),.4*math.sin(t*4+a0),a0+q*3)
r=S.render; r.engine='CYCLES'; c=S.cycles; c.samples=int(os.environ.get('SPP',4)); c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=2; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=3; c.denoising_quality='FAST'; c.denoising_prefilter='FAST'
r.use_persistent_data=True; r.resolution_x,r.resolution_y=1280,720; r.image_settings.file_format='JPEG'; r.image_settings.quality=96
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.35
