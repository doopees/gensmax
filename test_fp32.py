import numpy as np
import torch
import torch.nn.functional as F
from gensmax import max_pool2d
from cudnn_ref import Cudnn,version

def ref(x,n,s):
    win=np.lib.stride_tricks.sliding_window_view
    tmp=win(x,n,axis=-1)[...,::s,:].max(-1)
    return win(tmp,n,axis=-2)[...,::s,:,:].max(-1)

def verify():
    print(torch.__version__,torch.cuda.get_device_name(),torch.version.cuda,version,flush=True)
    rng=np.random.default_rng(2027)
    counts={}
    configs=[(2,2),(3,2),(3,1),(5,1),(7,1),(8,1),(9,5),(11,5),(17,2),
             (19,10),(21,10),(29,5),(31,10),(39,5),(39,10),(39,20),(41,20),(51,50),(59,20),(99,50)]
    for n,s in configs:
        for i,shape in enumerate([(1,1,n,n),(3,5,n+3*s,n+5*s+1),(2,7,n+32,n+51),(1,3,n+9,n+10)]):
            x=rng.standard_normal(shape,dtype=np.float32)
            if i==0:x.fill(-17)
            if i==1:x=-np.abs(x)-np.float32(.5)
            if i==3:
                x[0,0,0,0]=np.nan
                x[0,1,1,1]=np.inf
                x[0,2,-1,-1]=-np.inf
            z=ref(x,n,s)
            t=torch.from_numpy(x).cuda()
            for name in ['Base']+(['Plus'] if n%s else []):
                y=max_pool2d(t,n,s,name)
                np.testing.assert_array_equal(y.cpu().numpy(),z)
                counts[name]=counts.get(name,0)+1
            np.testing.assert_array_equal(F.max_pool2d(t,n,s).cpu().numpy(),z)
            counts['torch']=counts.get('torch',0)+1
            d=Cudnn(t,n,s)
            try:
                np.testing.assert_array_equal(d.run().cpu().numpy(),z)
                counts['cudnn']=counts.get('cudnn',0)+1
            finally:d.close()
    print(counts)
if __name__=='__main__':verify()

