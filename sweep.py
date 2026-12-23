"""Balanced forward comparison of CUDA graphs on contiguous NCHW float32 tensors."""
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import sys, csv, random, json, hashlib
import torch
import torch.nn.functional as F
import numpy as np
from gensmax import Plan
from cudnn_ref import Cudnn,version
from test_fp32 import ref

# Cross window/stride and shape. Same values for each shape within a run.
shapes=[(8,64,56,56),(4,32,112,112),(2,16,224,224),(1,8,512,512)]
windows=[(2,2),(3,2),(3,1),(5,2),(5,1),(7,3),(7,2),(7,1),
         (11,5),(11,2),(15,5),(15,2),(19,5),(31,5),(39,10),(39,5)]
configs=[(*shape,*ns) for shape in shapes for ns in windows]
# Vary N, C and spatial dimensions separately around (2,16,224,224).
for shape in [(1,16,224,224),(4,16,224,224),(2,8,224,224),(2,32,224,224),
              (2,16,112,112),(2,16,320,320)]:
    configs.extend([(*shape,*ns) for ns in [(2,2),(7,1),(15,2),(39,5)]])
assert len(set(configs))==88
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('sweep_A')
out.mkdir(exist_ok=False)
seed=int(sys.argv[3]) if len(sys.argv)>3 else 2027
order_seed=int(sys.argv[2]) if len(sys.argv)>2 else seed
rng=random.Random(order_seed)
stream=torch.cuda.Stream()
meta=dict(gpu=torch.cuda.get_device_name(),torch=torch.__version__,cuda=torch.version.cuda,
          cudnn=version,order_seed=order_seed,seed=seed,batch=16,rounds=3,configs=configs)
print(meta["gpu"],version,len(configs),flush=True)
meta['sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.iterdir() if p.suffix in ('.cu','.py')}
(out/'meta.json').write_text(json.dumps(meta,indent=2))
start=torch.cuda.Event(enable_timing=True)
stop=torch.cuda.Event(enable_timing=True)

def capture(f):
    for _ in range(4):f()
    stream.synchronize()
    graph=torch.cuda.CUDAGraph()
    with torch.cuda.graph(graph,stream=stream):
        y=f()
    graph.replay()
    stream.synchronize()
    return graph,y

def bench(idx,w):
    b,c,h,width,n,s=configs[idx]
    shape=(b,c,h,width)
    a=np.random.default_rng([seed,*shape]).standard_normal(shape,dtype=np.float32)
    expected=ref(a,n,s)
    host=torch.from_numpy(a).pin_memory()
    x=host.cuda()
    plans={m:Plan(x,n,s,m) for m in ('Base','Plus') if m!='Plus' or n%s}
    d=Cudnn(x,n,s)
    funcs={m:obj.run for m,obj in plans.items()}
    funcs.update(cuDNN=d.run,PyTorch=lambda:F.max_pool2d(x,n,s))
    graphs={m:capture(f) for m,f in funcs.items()}
    for graph,y in graphs.values():
        np.testing.assert_array_equal(y.cpu().numpy(),expected)
    names=list(graphs)
    for r in range(meta['rounds']):
        rng.shuffle(names)
        for j in range(len(names)):
            for pos,m in enumerate(names[j:]+names[:j]):
                graph,y=graphs[m]
                for _ in range(3):graph.replay()
                start.record()
                for _ in range(meta['batch']):graph.replay()
                stop.record()
                stop.synchronize()
                us=start.elapsed_time(stop)*1000/meta['batch']
                w.writerow([idx,r,j,pos,m,us])
    stream.synchronize()
    for graph,y in graphs.values():
        np.testing.assert_array_equal(y.cpu().numpy(),expected)
    graphs.clear()
    d.close()


with torch.inference_mode(), torch.cuda.stream(stream), (out/'samples.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow('id round rep position method resident_us'.split())
    for iteration,idx in enumerate(rng.sample(range(len(configs)),len(configs)),1):
        bench(idx,w)
        f.flush()
        if iteration%8==0: print(iteration,'validated',flush=True)

