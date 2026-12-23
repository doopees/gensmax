"""Summarize clock trials and generate the serial plots. Standard library only."""
import csv, gzip, statistics as st, math, sys
from pathlib import Path
root=Path(__file__).resolve().parent
data=Path(sys.argv[1]) if len(sys.argv)>1 else root/'data'
dest=data if len(sys.argv)>1 else root/'article'
f=open(data/'clocks.csv') if (data/'clocks.csv').exists() else gzip.open(data/'clocks.csv.gz','rt')
stats={}
with f, (data/'clock_summary.csv').open('w',newline='') as out:
    w=csv.writer(out)
    w.writerow('n s m impl clock mean median q25 q75'.split())
    next(f)
    for _ in range(440):
        a=[[] for _ in range(6)]
        for i in range(6000):
            n,s,m,r,pos,k,t,v=map(int,next(f).split(','))
            if i==0:case=n,s,m
            assert case==(n,s,m) and (r,pos)==divmod(i,6) and v>0
            assert len(a[k*3+t])==r
            a[k*3+t].append(v/m)
        for j,y in enumerate(a):
            key=n,s,j//3,j%3
            assert key not in stats and len(y)==1000
            q=st.quantiles(y,n=4)
            stats[key]=(st.mean(y),q[1],q[0],q[2])
            w.writerow([n,s,m,j//3,j%3,*stats[key]])
    assert not f.readline()
def cost(n,s):return (2*n+n//s-3)/(n//s+1)
tab=[]
for k in range(2):
    for t,clock in enumerate(['Steady','RDTSC','RDTSCP']):
        for metric in (0,1):
            val=[]
            for s in range(1,6):
                x=[cost(n,s) for n in range(s,91)]
                y=[stats[n,s,k,t][metric] for n in range(s,91)]
                slope,intercept=st.linear_regression(x,y)
                val.append(st.correlation(x,y))
                if metric==1 and t==1: print('fit',k,s,round(slope,3),round(intercept,3),round(max(y),3))
            print(k,clock,metric,[round(z,3) for z in val])
            if metric==1:tab.append(('Generic' if k==0 else 'Specialized')+'&'+clock+'&'+'&'.join('%.2f'%z for z in val)+r'\\')
(dest/'clocktable.tex').write_text('\n'.join(tab)+'\n')
styles=['black','red!70!black,dashed','blueblack,densely dotted,thick','green!45!black,dash dot','blueblack,thick']
for k in [0,1]:
    top=math.ceil(max(v[1] for key,v in stats.items() if key[2]==k and key[3]==1)/5)*5
    lines=[r'\begin{tikzpicture}[font=\scriptsize,x=.078cm,y=%.6fcm]'%(3.5/top)]
    for j in range(6):
        y=j*top//5
        lines.append(r'\draw[black!20](0,%d)--(90,%d);\node[left] at (0,%d){%d};'%(y,y,y,y))
    lines+=[r'\foreach \x in {0,15,...,90}{\node[below] at (\x,0){\x};}',r'\draw(0,%d)--(0,0)--(90,0);\node[below=10pt] at (45,0){Window length};\node[rotate=90] at (-11,%g){TSC ticks / output};'%(top,top/2)]
    for s,opt in enumerate(styles,1):
        lines.append(r'\draw[%s] plot coordinates {'%opt+' '.join('(%d,%.5f)'%(n,stats[n,s,k,1][1]) for n in range(s,91))+'};')
        x=4+17*(s-1)
        lines.append(r'\draw[%s](%d,%g)--++(6,0);\node[right] at (%d,%g){$%d$};'%(opt,x,top*1.08,x+6,top*1.08,s))
    (dest/('generic.tex' if k==0 else 'specialized.tex')).write_text('\n'.join(lines+[r'\end{tikzpicture}']))

