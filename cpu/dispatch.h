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

