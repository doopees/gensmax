#define NOMINMAX
#include <windows.h>
#ifdef _MSC_VER
#include <intrin.h>
#define BARRIER() _ReadWriteBarrier()
#define ROUTINE __declspec(noinline)
#else
#include <x86intrin.h>
#define BARRIER() asm volatile("" ::: "memory")
#define ROUTINE __attribute__((noinline,noipa))
#endif
#include <algorithm>
#include <array>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <random>
#include <vector>
using namespace std;
using B=unsigned char;
#ifdef TERNARY
#define BIG(a,b) ((a)>(b)?(a):(b))
#else
#define BIG(a,b) std::max((a),(b))
#endif

// Store each running maximum by length minus one, including length one.
// Complete groups require neither clamping nor sentinel samples.
ROUTINE void full(const B*x,B*y,int n,int s,int m){
    const int q=n/s,e=q*s;
    B left[90],right[90];
    for(int j=0;j<m;j+=q+1){
        auto a=x+j*s;
        left[0]=a[n-1]; right[0]=a[e];
        for(int t=1;t<n;t++){
            left[t]=BIG(left[t-1],a[n-1-t]);
            right[t]=BIG(right[t-1],a[e+t]);
        }
        y[j]=left[n-1]; y[j+q]=right[n-1];
        for(int k=1;k<q;k++)
            y[j+k]=BIG(left[n-k*s-1],right[n-(q-k)*s-1]);
    }
}

inline unsigned long long stamp(){
    BARRIER();
    _mm_mfence(); _mm_lfence();
    auto t=__rdtsc();
    _mm_lfence();
    BARRIER();
    return t;
}

constexpr int L=100000;
int main(int argc,char**argv){
    if(argc!=2||filesystem::exists(argv[1]))return 1;
    DWORD_PTR mask,sys;
    if(!GetProcessAffinityMask(GetCurrentProcess(),&mask,&sys))return 3;
    DWORD_PTR bit=mask & -mask;
    if(!SetThreadAffinityMask(GetCurrentThread(),bit))return 4;
    cout<<"serial"<<" mask "<<bit<<" above normal "<<SetPriorityClass(GetCurrentProcess(),ABOVE_NORMAL_PRIORITY_CLASS)<<endl;
    mt19937 rng(2027);
    vector<B>x(L);
    for(auto &v:x)v=rng()%256;
    struct Record{int n,s,m,rep;unsigned long long ticks;};
    vector<Record> results; results.reserve(440000);
    for(int s=1;s<=5;s++){
        for(int n=s;n<=(s==1?90:30);n++){
            int g=n/s+1,valid=(L-n)/s+1;
            int m=(valid/g)*g;
            if((m-g)*s>=L)throw runtime_error("start");
            vector<B>y(m),ref(m);
            vector<B>extended=x;
            extended.resize(max(L,(m-1)*s+n),x.back());
            for(int i=0;i<m;i++){
                ref[i]=*max_element(extended.data()+i*s,extended.data()+i*s+n);
                y[i]=ref[i]^255;
            }
            full(x.data(),y.data(),n,s,m);
            if(y!=ref)throw runtime_error("pre");
            for(int i=1;i<10;i++)full(x.data(),y.data(),n,s,m);
            for(int rep=0;rep<100;rep++){
                auto start=stamp();
                full(x.data(),y.data(),n,s,m);
                auto end=stamp();
                if(end<=start)throw runtime_error("counter");
                results.push_back({n,s,m,rep,end-start});
            }
            if(y!=ref)throw runtime_error("post");
        }
        cout<<"serial"<<" stride "<<s<<" complete"<<endl;
    }
    ofstream out(argv[1]);out.exceptions(ios::badbit|ios::failbit);
    out<<"n,s,m,rep,ticks\n";
    for(auto &v:results)out<<v.n<<','<<v.s<<','<<v.m<<','<<v.rep<<','<<v.ticks<<'\n';
    out.close();
}
