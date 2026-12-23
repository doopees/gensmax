"""Direct cuDNN pooling forward. Use the same cuDNN DLLs loaded by PyTorch."""
import ctypes as C
from pathlib import Path
import torch
from gensmax import P,ref,handle,check

lib=C.WinDLL(str(Path(torch.__file__).parent/'lib/cudnn64_9.dll'))
lib.cudnnGetVersion.restype=C.c_size_t
version=lib.cudnnGetVersion()

class Cudnn:
    def __init__(self,x,n,s):
        b,c,h,w=x.shape
        self.x=x
        self.y=x.new_empty((b,c,(h-n)//s+1,(w-n)//s+1))
        self.h=handle(lib.cudnnCreate)
        check(lib.cudnnSetStream,self.h,P(torch.cuda.current_stream().cuda_stream))
        def desc(a):
            d=handle(lib.cudnnCreateTensorDescriptor)
            check(lib.cudnnSetTensor4dDescriptor,d,0,0,*a.shape) # NCHW, FLOAT
            return d
        self.a,self.b=desc(x),desc(self.y)
        self.pool=handle(lib.cudnnCreatePoolingDescriptor)
        # MAX, PROPAGATE_NAN, no padding
        check(lib.cudnnSetPooling2dDescriptor,self.pool,0,1,n,n,0,0,s,s)
        self.params=(self.h,self.pool,ref(C.c_float(1)),self.a,P(x.data_ptr()),
                     ref(C.c_float(0)),self.b,P(self.y.data_ptr()))

    def run(self):
        check(lib.cudnnPoolingForward,*self.params)
        return self.y

    def close(self):
        check(lib.cudnnDestroyPoolingDescriptor,self.pool)
        for d in (self.a,self.b):check(lib.cudnnDestroyTensorDescriptor,d)
        check(lib.cudnnDestroy,self.h)

