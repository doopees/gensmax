// Windows x86-64, GCC. Matched complete-group experiment for Fig. 5.
#define NOMINMAX
#include <windows.h>
#include <x86intrin.h>
#include <algorithm>
#include <array>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <random>
#include <vector>
using namespace std;
using B=unsigned char;
using Fn=void(*)(const B*,B*,int,int,int);
#define ROUTINE __attribute__((noinline,noipa))

// Store each running maximum by length minus one, including length one.
// Complete groups require neither clamping nor sentinel samples.
ROUTINE void full(const B*x,B*y,int n,int s,int m){
    const int q=n/s,e=q*s;
    B left[90],right[90];
    for(int j=0;j<m;j+=q+1){
        auto a=x+j*s;
        left[0]=a[n-1]; right[0]=a[e];
        for(int t=1;t<n;t++){
            left[t]=max(left[t-1],a[n-1-t]);
            right[t]=max(right[t-1],a[e+t]);
        }
        y[j]=left[n-1]; y[j+q]=right[n-1];
        for(int k=1;k<q;k++)
            y[j+k]=max(left[n-k*s-1],right[n-(q-k)*s-1]);
    }
}

// Fixed=0 selects the runtime implementation. Only G is specialized.
template<int Fixed>
ROUTINE void checkpoints(const B*x,B*y,int n,int s,int m){
    const int g=Fixed?Fixed:n/s+1,q=g-1,e=q*s,r=n-e;
    B z[Fixed?Fixed:91],w[Fixed?Fixed:91];
    for(int j=0;j<m;j+=g){
        auto a=x+j*s;
        B l=a[n-1],h=a[e];
        for(int i=1;i<r;i++){
            l=max(l,a[n-1-i]); h=max(h,a[e+i]);
        }
        for(int k=1;k<=q;k++){
            for(int i=(k-1)*s+(!r && k==1);i<k*s;i++){
                l=max(l,a[e-1-i]); h=max(h,a[n+i]);
            }
            z[q-k]=l; w[k]=h;
        }
        y[j]=l; y[j+q]=h;
        for(int k=1;k<q;k++)y[j+k]=max(z[k],w[k]);
    }
}
template<int G=2> Fn select_group(int g){
    if(g==G)return checkpoints<G>;
    if constexpr(G<91)return select_group<G+1>(g);
    throw runtime_error("G out of range");
}
inline unsigned long long stamp(){
    asm volatile("" ::: "memory");
    _mm_mfence(); _mm_lfence();
    auto t=__rdtsc();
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
    out<<"n,s,m,round,slot,impl,ticks\n";
    mt19937 rng(2027);
    vector<B>x(100000);
    for(auto &v:x)v=rng()%256;
    vector<pair<int,int>> grid;
    for(int s=1;s<=5;s++)for(int n=s;n<=90;n++)grid.emplace_back(n,s);
    shuffle(grid.begin(),grid.end(),rng);
    int done=0;
    for(auto [n,s]:grid){
        int g=n/s+1,m=(((int(x.size())-n)/s+1)/g)*g;
        vector<B>ref(m),y(m);
        for(int i=0;i<m;i++)ref[i]=*max_element(x.data()+i*s,x.data()+i*s+n);
        Fn f[]={full,checkpoints<0>,select_group(g)};
        array<int,3> ids={0,1,2};
        for(int r=-10;r<1000;r++){
            shuffle(ids.begin(),ids.end(),rng);
            int pos=0;
            for(int id:ids){
                auto fn=f[id];
                for(int i=0;i<m;i++)y[i]=ref[i]^255;
                auto a=stamp();
                fn(x.data(),y.data(),n,s,m);
                auto b=stamp();
                if(y!=ref || b<=a)throw runtime_error("incorrect result or timer");
                if(r>=0)out<<n<<','<<s<<','<<m<<','<<r<<','<<pos<<','<<id<<','<<b-a<<'\n';
                pos++;
            }
        }
        if(++done%40==0)cout<<done<<endl;
    }
}
