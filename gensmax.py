"""GenSMax forward pooling for contiguous CUDA float32 NCHW tensors."""
import ctypes as C
import os
from functools import lru_cache
from pathlib import Path
import torch

P,I,ref=C.c_void_p,C.c_int,C.byref

def check(fn,*args):
    status=fn(*args)
    if status: raise RuntimeError(fn.__name__,status)

def handle(fn,*args):
    obj=P()
    check(fn,ref(obj),*args)
    return obj

@lru_cache(None)
def runtime(device):
    with torch.cuda.device(device):
        torch.cuda.current_stream()
        loc=Path(os.environ.get('GENSMAX_NVRTC', Path(torch.__file__).parent/'lib')).resolve()
        if not (loc/'nvrtc-builtins64_126.dll').exists():
            raise RuntimeError('Set GENSMAX_NVRTC to the CUDA 12.6 bin directory')
        directory=os.add_dll_directory(str(loc))
        builtins=C.WinDLL(str(loc/'nvrtc-builtins64_126.dll'))
        rt=C.WinDLL(str(loc/'nvrtc64_120_0.dll'))
        cu=C.WinDLL('nvcuda.dll')
        check(cu.cuInit,0)
        source=Path(__file__).with_name('pool.cu').read_bytes()
        prog=handle(rt.nvrtcCreateProgram,source,b'pool.cu',0,None,None)
        try:
            major,minor=torch.cuda.get_device_capability(device)
            options=(C.c_char_p*1)(f'--gpu-architecture=compute_{major}{minor}'.encode())
            size=C.c_size_t()
            if rt.nvrtcCompileProgram(prog,1,options):
                check(rt.nvrtcGetProgramLogSize,prog,ref(size))
                log=C.create_string_buffer(size.value)
                check(rt.nvrtcGetProgramLog,prog,log)
                raise RuntimeError(log.value.decode())
            check(rt.nvrtcGetPTXSize,prog,ref(size))
            ptx=C.create_string_buffer(size.value)
            check(rt.nvrtcGetPTX,prog,ptx)
            module=handle(cu.cuModuleLoadData,ptx)
        finally:
            check(rt.nvrtcDestroyProgram,ref(prog))
        return cu,module,directory,builtins,rt

class Plan:
    """Owns reusable workspace and output. Replay only on its creation stream."""
    def __init__(self,x,n,s,method):
        if x.ndim!=4 or not x.is_cuda or x.dtype!=torch.float32 or not x.is_contiguous():
            raise ValueError('Expected contiguous CUDA float32 NCHW')
        if x.requires_grad: raise ValueError('Forward inference only')
        b,c,h,w=x.shape
        if type(n)!=int or type(s)!=int or not (1<=s<=n<=min(h,w) and n//s<=8):
            raise ValueError('Need 1 <= stride <= window <= min(H,W), floor(window/stride) <= 8')
        if method not in ('Base','Plus') or (method=='Plus' and not n%s):
            raise ValueError('Invalid method or empty Plus core')
        if not (1<=b*c<=65535) or max(h,w)>1048576:
            raise ValueError('Dimensions exceed supported grid')
        self.x=x
        self.stream=torch.cuda.current_stream(x.device)
        stream=P(self.stream.cuda_stream)
        oh,ow=(h-n)//s+1,(w-n)//s+1
        self.tmp=x.new_empty((b,c,w,oh))
        self.y=x.new_empty((b,c,oh,ow))
        g=n//s+1
        with torch.cuda.device(x.device):
            cu,module,*_=runtime(x.device)
            f=handle(cu.cuModuleGetFunction,module,(method+str(g)).encode())
        def prepare(a,out):
            height,width=a.shape[-2:]
            gx=(width+31)//32
            gy=(out.shape[-1]+8*g-1)//(8*g)
            values=(P(a.data_ptr()),P(out.data_ptr()),I(width),I(height),I(n),I(s))
            args=(P*6)(*(C.addressof(v) for v in values))
            def launch(keep=values):
                check(cu.cuLaunchKernel,f,gx,gy,b*c,32,8,1,0,stream,args,None)
            return launch
        self.first=prepare(x,self.tmp)
        self.second=prepare(self.tmp,self.y)

    def run(self):
        if torch.cuda.current_stream(self.x.device)!=self.stream:
            raise RuntimeError('Create a plan on the current stream')
        with torch.cuda.device(self.x.device):
            self.first()
            self.second()
        return self.y

def max_pool2d(x,kernel_size,stride,method='Base'):
    """Forward only. Square valid windows, dilation=1, ceil_mode=False."""
    return Plan(x,kernel_size,stride,method).run()

