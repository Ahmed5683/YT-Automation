import json,sys,wave,os
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np, onnxruntime as rt
m,lines,out=sys.argv[1:4]; voice=sys.argv[4] if len(sys.argv)>4 else 'af_heart'
vocab=json.load(open(os.path.join(m,'config.json'),encoding='utf-8'))['vocab']
style=np.load(os.path.join(m,'voices-v1.0.bin'),allow_pickle=False)[voice]
s=rt.InferenceSession(os.path.join(m,'kokoro-v1.0.onnx'),providers=['CPUExecutionProvider'])
ins={i.name:i.type for i in s.get_inputs()}; first=next(iter(ins))
os.makedirs(out,exist_ok=True)
for n,l in enumerate(json.load(open(lines,encoding='utf-8'))):
    bad=[c for c in l if c not in vocab]
    if bad or len(l)>500: sys.exit(f'line {n}: unsupported {bad} or too long')
    t=[vocab[c] for c in l]
    a=s.run(None,{first:np.array([[0,*t,0]],np.int64),'style':style[len(t)].astype(np.float32).reshape(1,256),
      'speed':np.array([1],np.int32 if 'int' in ins['speed'] else np.float32)})[0].squeeze()
    with wave.open(os.path.join(out,f'n{n}.wav'),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
    print(n,round(len(a)/24000,2))
