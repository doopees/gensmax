#define CHECK_COST
#include "algorithms.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <random>
#include <algorithm>
std::mt19937 rng(2027);
int checks=0;
template<int G> void verify(){
    int q=G-1;
    for(int s=1;s<=50;++s) for(int r=0;r<s;++r){
        int n=q*s+r;
        for(int v=1;v<=G;++v){
            std::vector<Pixel>x(n+(v-1)*s);
            for(auto& a:x)a=rng()%256;
            int out[G],ref[G];
            for(int j=0;j<v;++j)
                ref[j]=*std::max_element(x.begin()+j*s,x.begin()+j*s+n);
            comparisons=0;
            group1d<Base,G>(x.data(),1,n,s,v,out);
            assert(std::equal(out,out+v,ref));
            ++checks;
            int base=comparisons;
            if(v==G)assert(base==2*(n-1)+q-1);
            if(r){
                comparisons=0;
                group1d<Plus,G>(x.data(),1,n,s,v,out);
                assert(std::equal(out,out+v,ref));
                ++checks;
                if(v==G)assert(base-comparisons==r-1);
            }
        }
    }
    if constexpr(G<9)verify<G+1>();
}
int main(){verify<2>();std::printf("%d 1D checks passed including exact full-group costs\n",checks);}

