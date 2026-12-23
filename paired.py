"""Compare Base and Plus on square planes with complete groups on each axis."""
import csv, random, sys
from pathlib import Path
import numpy as np
import torch
from gensmax import Plan
from test_fp32 import ref

def measure(writer,seed,n,s,stream):
    g=n//s+1
    m=g*(1024//(g*s))
    h=n+(m-1)*s
    a=np.random.default_rng([seed,n,s]).standard_normal((1,4,h,h),dtype=np.float32)
    expected=ref(a,n,s)
    x=torch.from_numpy(a).cuda()
    plans=[Plan(x,n,s,k) for k in ('Base','Plus')]
    graphs=[]
    for p in plans:
        for _ in range(4):p.run()
        stream.synchronize()
        graph=torch.cuda.CUDAGraph()
        with torch.cuda.graph(graph,stream=stream):p.run()
        graph.replay()
        np.testing.assert_array_equal(p.y.cpu().numpy(),expected)
        graphs.append(graph)
    start,stop=[torch.cuda.Event(enable_timing=True) for _ in range(2)]
    for rep in range(12):
        for pos in range(2):
            k=(rep+pos)%2
            for _ in range(3):graphs[k].replay()
            start.record()
            for _ in range(16):graphs[k].replay()
            stop.record()
            stop.synchronize()
            writer.writerow([seed,n,s,h,m,rep,('Base','Plus')[k],start.elapsed_time(stop)*1000/16])
    for p in plans:np.testing.assert_array_equal(p.y.cpu().numpy(),expected)

if __name__=='__main__':
    print(torch.cuda.get_device_name(),torch.__version__,np.__version__,sys.version,flush=True)
    stream=torch.cuda.Stream()
    with torch.inference_mode(),torch.cuda.stream(stream),Path(sys.argv[1]).open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('run n s h m rep method us'.split())
        for seed in (2027,9041):
            pairs=[(q*s+r,s) for q in (1,2,3,5,7) for s in (10,20,50) for r in (1,s//2,s-1)]
            random.Random(seed).shuffle(pairs)
            for n,s in pairs:measure(writer,seed,n,s,stream)
            f.flush()
            print(seed,'passed',flush=True)
