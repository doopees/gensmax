// One serial group. The caller supplies the spacing between successive pixels.
// Valid calls: q=floor(n/s)>=1, G=q+1; Plus requires r>0.
#ifdef __CUDACC__
#define INLINE __device__ __forceinline__
#else
#include <cstddef>
#define INLINE inline
#endif
using Pixel=unsigned char;
enum Method { Base, Plus };
#ifdef CHECK_COST
static int comparisons=0;
#endif
INLINE int larger(int a,int b) {
#ifdef CHECK_COST
    ++comparisons;
#endif
    return a>b?a:b;
}

template<Method A,int G>
INLINE void group1d(const Pixel* x,size_t pitch,int n,int s,int valid,int (&out)[G]) {
    const int q=G-1, edge=q*s, r=n-edge;
    int left,right;
    if(A==Plus) {
        // Algorithm 3.2, Eq. 3.23: one shared maximum in [qs,n).
        int common=x[edge*pitch];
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
    int z[G],w[G];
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

