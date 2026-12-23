// Windows x86-64, GCC. Complete groups, 1 <= s <= 5 and n <= 90.
#define NOMINMAX
#include <windows.h>
#include <x86intrin.h>
#include <iostream>
#include "dispatch.h"

__attribute__((noinline,noipa))
void generic(const Pixel* x,int* y,int n,int s,int m){
    const int q=n/s,g=q+1,e=q*s,r=n-e;
    int z[91],w[91];
    for(int j=0;j<m;j+=g){
        auto a=x+j*s;
        int l=a[n-1],h=a[e];
        for(int i=1;i<r;i++){
            l=larger(l,a[n-1-i]); h=larger(h,a[e+i]);
        }
        for(int k=1;k<=q;k++){
            for(int i=(k-1)*s+(!r && k==1);i<k*s;i++){
                l=larger(l,a[e-1-i]); h=larger(h,a[n+i]);
            }
            z[q-k]=l; w[k]=h;
        }
        y[j]=l; y[j+q]=h;
        for(int k=1;k<q;k++)y[j+k]=larger(z[k],w[k]);
    }
}
using Clock=chrono::steady_clock;
using U=unsigned long long;
inline U stamp(int timer){
    asm volatile("" ::: "memory");
    unsigned aux;
    _mm_mfence(); _mm_lfence();
    U t=timer==0?chrono::duration_cast<chrono::nanoseconds>(Clock::now().time_since_epoch()).count():
        timer==1?__rdtsc():__rdtscp(&aux);
    _mm_lfence();
    asm volatile("" ::: "memory");
    return t;
}
int main(int argc,char**argv){
    if(argc!=2||filesystem::exists(argv[1]))return 1;
    DWORD_PTR mask,sys;
    if(!GetProcessAffinityMask(GetCurrentProcess(),&mask,&sys))return 2;
    auto bit=mask & -mask;
    if(!SetThreadAffinityMask(GetCurrentThread(),bit))return 3;
    cout<<"Affinity mask "<<bit<<endl;
    ofstream out(argv[1]); out.exceptions(ios::badbit|ios::failbit);
    out<<"n,s,m,round,slot,impl,clock,elapsed\n";
    for(int t=0;t<3;t++){
        vector<U> v;
        for(int i=0;i<1000;i++){auto a=stamp(t);v.push_back(stamp(t)-a);}
        sort(v.begin(),v.end());
        cout<<"empty "<<t<<" "<<v[499]<<" "<<v[500]<<endl;
    }
    mt19937 rng(2027);
    vector<pair<int,int>> grid;
    for(int s=1;s<=5;s++)for(int n=s;n<=90;n++)grid.emplace_back(n,s);
    shuffle(grid.begin(),grid.end(),rng);
    int done=0;
    for(auto [n,s]:grid){
        int g=n/s+1,m=(8192/g)*g;
        vector<Pixel>x(n+(m-1)*s);
        for(auto &v:x)v=rng()%256;
        vector<int> ref(m),y(m);
        for(int i=0;i<m;i++)ref[i]=*max_element(x.data()+i*s,x.data()+i*s+n);
        Fn f[]={generic,select_line(g,false)};
        vector<int> ids={0,1,2,3,4,5};
        for(int r=-10;r<1000;r++){
            shuffle(ids.begin(),ids.end(),rng);
            int pos=0;
            for(int id:ids){
                int k=id/3,t=id%3;
                auto fn=f[k];
                auto a=stamp(t);
                fn(x.data(),y.data(),n,s,m);
                auto b=stamp(t);
                if(y!=ref || b<=a)throw runtime_error("incorrect result or timer");
                if(r>=0)out<<n<<','<<s<<','<<m<<','<<r<<','<<pos<<','<<k<<','<<t<<','<<b-a<<'\n';
                pos++;
            }
        }
        if(++done%40==0)cout<<done<<endl;
    }
}
