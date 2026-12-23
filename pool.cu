// One serial group. The caller supplies the spacing between successive pixels.
// Valid calls: q=floor(n/s)>=1, G=q+1; Plus requires r>0.
#define INLINE __device__ __forceinline__
using Pixel=float;
enum Method { Base, Plus };
INLINE Pixel larger(Pixel a,Pixel b) {
    return isnan(a)?a:(a>b?a:b);
}

template<Method A,int G>
INLINE void group1d(const Pixel* x,size_t pitch,int n,int s,int valid,Pixel (&out)[G]) {
    const int q=G-1, edge=q*s, r=n-edge;
    Pixel left,right;
    if(A==Plus) {
        // Algorithm 3.2, Eq. 3.23: one shared maximum in [qs,n).
        Pixel common=x[edge*pitch];
        for(int i=edge+1;i<n;++i) common=larger(common,x[i*pitch]);
        left=right=common;
    } else if(r>0) {
        // Algorithm 3.1, Eqs. 3.10-11. Two independent scans:
        // the first window backwards and the last window forwards.
        left=x[(n-1)*pitch];
        right=x[edge*pitch];
        for(int i=1;i<r;++i) {
            left=larger(left,x[(n-1-i)*pitch]);
            right=larger(right,x[(edge+i)*pitch]);
        }
    } else {
        // Disjoint extreme windows: consume the first element of each scan.
        left=x[(n-1)*pitch];
        right=valid>1?x[edge*pitch]:0;
    }
    Pixel z[G],w[G];
    #pragma unroll
    for(int k=1;k<G;++k) {
        const int skip=(A==Base && r==0 && k==1)?1:0;
        for(int i=(k-1)*s+skip;i<k*s;++i) {
            left=larger(left,x[(edge-1-i)*pitch]);
            if(k<valid) right=larger(right,x[(n+i)*pitch]);
        }
        // z[j] is z^(js); w[k] is w^(r+ks) for Base, w^(1+ks) for Plus.
        z[q-k]=left;
        w[k]=right;
    }
    out[0]=left;
    if(valid==G) out[q]=right;
    #pragma unroll
    for(int j=1;j<q;++j) if(j<valid) out[j]=larger(z[j],w[j]);
}


// Filter along the height and transpose once per pass.
template<Method A,int G>
__device__ __forceinline__ void pass(const Pixel* __restrict__ src,Pixel* __restrict__ dst,
                                     int width,int height,int n,int s) {
    __shared__ Pixel tile[8*G][33];
    const int tx=threadIdx.x,ty=threadIdx.y;
    const int x=blockIdx.x*32+tx,first=blockIdx.y*(8*G);
    const int oh=(height-n)/s+1,oy=first+ty*G;
    // Each z plane is one independent (batch, channel) matrix.
    src+=(size_t)blockIdx.z*height*width;
    dst+=(size_t)blockIdx.z*oh*width;
    if(x<width && oy<oh) {
        const int valid=oh-oy<G?oh-oy:G;
        Pixel out[G];
        group1d<A,G>(src+(size_t)oy*s*width+x,width,n,s,valid,out);
        #pragma unroll
        for(int j=0;j<G;++j) if(j<valid) tile[ty*G+j][tx]=out[j];
    }
    __syncthreads();
    #pragma unroll
    for(int j=0;j<G;++j) {
        int k=ty*32+tx+j*256,lx=k/(8*G),ly=k%(8*G);
        int row=blockIdx.x*32+lx;
        if(row<width && first+ly<oh)
            dst[(size_t)row*oh+first+ly]=(Pixel)tile[ly][lx];
    }
}

#define KERNEL(A,G) extern "C" __global__ void A##G(const Pixel* x,Pixel* y,int w,int h,int n,int s) {pass<A,G>(x,y,w,h,n,s);}
#define PAIR(G) KERNEL(Base,G) KERNEL(Plus,G)

PAIR(2)
PAIR(3)
PAIR(4)
PAIR(5)
PAIR(6)
PAIR(7)
PAIR(8)
KERNEL(Base,9)
KERNEL(Plus,9)

