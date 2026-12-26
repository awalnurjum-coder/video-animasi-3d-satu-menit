import sys,os,time
exec(open('scene.py').read())
def go(fs,out,dl=1e9):
  os.makedirs(out,exist_ok=True); t0=time.time()
  for f in fs:
    p=f'{out}/{f:04d}.jpg'
    if os.path.exists(p): continue
    if time.time()-t0>dl: break
    setup(f); k=shot(f/FPS+1e-4)
    B={'N':(.2,.8),'R':(.2,.8)}.get(k[1]) if out=='fr' and f>0 and shot((f-1)/FPS+1e-4)[0]==k[0] else None
    r.use_border=bool(B)
    if B: r.border_min_x,r.border_max_x=B; r.border_min_y,r.border_max_y=0,1
    r.filepath=os.path.abspath(p)+'.tmp.jpg'; t=time.time(); bpy.ops.render.render(write_still=True); os.rename(p+'.tmp.jpg',p); print('F',f,round(time.time()-t,1),flush=True)
if __name__=='__main__':
  a=sys.argv
  if a[1]=='test':  go([int(x) for x in a[3:]],a[2])
  else:
     go(range(NF),'fr')
