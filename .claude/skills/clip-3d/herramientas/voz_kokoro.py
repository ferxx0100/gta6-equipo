import sys, numpy as np, soundfile as sf
sys.path.insert(0, sys.argv[1]); from lineas import L
from kokoro_onnx import Kokoro
k = Kokoro(sys.argv[2]+"/kokoro-v1.0.onnx", sys.argv[2]+"/voices-v1.0.bin")
out = []; sr = 24000
for i,(v,t) in enumerate(L):
    a, sr = k.create(t.replace("Jason","Yéison"), voice=v, speed=1.05 if v=="ef_dora" else 1.0, lang="es")
    nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(nz[0]-240,0):nz[-1]+2400]   # quita silencio de orillas, deja cola
    out.append(a); out.append(np.zeros(int(sr*(.35 if i < len(L)-1 else 0)), dtype=a.dtype))
    print(i, v, round(len(a)/sr,2))
y = np.concatenate(out); sf.write(sys.argv[1]+"/voz-kokoro.wav", y, sr); print("total", round(len(y)/sr,2))
