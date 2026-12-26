import sherpa_onnx,glob,json,soundfile as sf,numpy as np
d='asr/sherpa-onnx-whisper-small/small-'
r=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',tokens=d+'tokens.txt',language='id',num_threads=4)
v,sr=sf.read('voice.wav',dtype='float32')
for l in json.load(open('tl.json'))['lines']:
  s=r.create_stream(); s.accept_waveform(sr,v[int(l['start']*sr):int(l['end']*sr)]); r.decode_stream(s); print(l['who'],s.result.text)
