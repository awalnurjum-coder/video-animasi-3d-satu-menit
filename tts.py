import sherpa_onnx,glob,json,numpy as np,soundfile as sf,sys
d=glob.glob('model/*')[0]+'/'
c=sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(supertonic=sherpa_onnx.OfflineTtsSupertonicModelConfig(
 duration_predictor=d+'duration_predictor.int8.onnx',text_encoder=d+'text_encoder.int8.onnx',vector_estimator=d+'vector_estimator.int8.onnx',
 vocoder=d+'vocoder.int8.onnx',tts_json=d+'tts.json',unicode_indexer=d+'unicode_indexer.bin',voice_style=d+'voice.bin'),num_threads=4))
tts=sherpa_onnx.OfflineTts(c)
def say(t,sid,sp=1.1,steps=16):
  g=sherpa_onnx.GenerationConfig(); g.sid=sid; g.num_steps=steps; g.speed=sp; g.extra["lang"]="id"
  a=tts.generate(t,g); return np.array(a.samples,dtype=np.float32),a.sample_rate
L=[l.rstrip('\n').split('|') for l in open('script.txt')]
if __name__=='__main__':
  def f0(x,sr):
    r=[]
    for i in range(0,len(x)-2048,2048):
      w=x[i:i+2048]
      if np.abs(w).max()<.1: continue
      a=np.correlate(w,w,'full')[2047:]; lo,hi=sr//350,sr//70
      r.append(sr/(lo+np.argmax(a[lo:hi])))
    return np.median(r)
  for s in range(10):
    x,sr=say(L[2][1],s,steps=6); print(s,round(len(x)/sr,1),round(f0(x,sr)),sr)
  tot=0
  for i,(w,t) in enumerate(L):
    x,sr=say(t,0 if w=='N' else 5,steps=6); tot+=len(x)/sr
  print('total',tot)
