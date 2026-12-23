// Complete groups only. One dispatch per line, outside the measured interval.
#include "algorithms.h"
#include <algorithm>
#include <chrono>
#include <fstream>
#include <random>
#include <vector>
#include <stdexcept>
#include <filesystem>
using namespace std;
using Fn=void(*)(const Pixel*,int*,int,int,int);
template<Method M,int G>
__attribute__((noinline)) void line(const Pixel*x,int*y,int n,int s,int m){
    for(int i=0;i<m;i+=G){
        int a[G];
        group1d<M,G>(x+i*s,1,n,s,G,a);
        copy(a,a+G,y+i);
    }
}
template<int G=2> Fn select_line(int g,bool plus){
    if(g==G){
        if constexpr(G<=9) if(plus)return line<Plus,G>;
        return line<Base,G>;
    }
    if constexpr(G<91)return select_line<G+1>(g,plus);
    throw runtime_error("unsupported group");
}
struct Case {int n,s;bool paired;};
int main(int argc,char**argv){
    if(argc!=2||filesystem::exists(argv[1]))return 1;
    ofstream out(argv[1]);
    out.exceptions(ios::failbit|ios::badbit);
    out<<"run,study,n,s,m,rep,method,ns_per_output\n";
    vector<Case> cases;
    for(int s=1;s<=5;s++)for(int n=s;n<=90;n++)cases.push_back({n,s,false});
    for(int q:{1,2,3,5,7})for(int s:{10,20,50})for(int r:{1,s/2,s-1})
        cases.push_back({q*s+r,s,true});
    for(int seed:{2027,9041}){
        mt19937 rng(seed);
        shuffle(cases.begin(),cases.end(),rng);
        for(auto [n,s,pair]:cases){
            int g=n/s+1,m=(32768/g)*g;
            vector<Pixel>x(n+(m-1)*s);
            for(auto &v:x)v=rng()%256;
            vector<int> y(m),ref(m);
            for(int j=0;j<m;j++)ref[j]=*max_element(&x[j*s],x.data()+j*s+n);
            Fn f[]={select_line(g,false),pair?select_line(g,true):nullptr};
            for(int rep=-2;rep<12;rep++)for(int pos=0;pos<=int(pair);pos++){
                int k=pair?((rep+2+pos)%2):0;
                auto start=chrono::steady_clock::now();
                for(int i=0;i<4;i++){
                    f[k](x.data(),y.data(),n,s,m);
                    asm volatile("" ::: "memory");
                }
                double ns=chrono::duration<double,nano>(chrono::steady_clock::now()-start).count();
                if(y!=ref)throw runtime_error("value mismatch");
                if(rep>=0)out<<seed<<','<<(pair?"paired":"curve")<<','<<n<<','<<s<<','<<m<<','<<rep<<','<<(k?"Plus":"Base")<<','<<ns/(4*m)<<'\n';
            }
        }
    }
}
