"""Reconstruct the CPU and paired figures from timing samples (Python 3.10+)."""
import math,csv,statistics as st,sys
from collections import defaultdict
from pathlib import Path
root=Path(__file__).resolve().parent
data=Path(sys.argv[1]) if len(sys.argv)>1 else root/'data'
dest=data if len(sys.argv)>1 else root/'article'
def save(name,lines):
    (dest/(name+'.tex')).write_text('\n'.join(lines)+'\n')
samples=defaultdict(dict)
for file,dev,col in [('serial','cpu','ns_per_output'),('paired','gpu','us')]:
    with (data/(file+'.csv')).open() as f:
        for row in csv.DictReader(f):
            n,s,m,seed,rep=(int(row[k]) for k in ('n','s','m','run','rep'))
            assert m%(1+n//s)==0
            if dev=='gpu': assert int(row['h'])==n+(m-1)*s
            key=(row.get('study','paired'),dev,n,s,seed,row['method'])
            assert rep not in samples[key]
            samples[key][rep]=float(row[col])
assert len(samples)==1240 and all(set(v)==set(range(12)) for v in samples.values())
def med(*k):return st.median(samples[k].values())
seeds=(2027,9041)
def curve(n,s):return st.mean(med('curve','cpu',n,s,i,'Base') for i in seeds)
def count(n,s):return 2*n+n//s-3
def cost(n,s):return count(n,s)/(1+n//s)
def eta(n,s):return 100*(n%s-1)/count(n,s)
def savings(n,s,dev):
    return list(100*(1-med('paired',dev,n,s,i,'Plus')/med('paired',dev,n,s,i,'Base')) for i in seeds)
def observed(n,s,dev):return min(savings(n,s,dev))
pairs=[(q*s+r,s) for q in (1,2,3,5,7) for s in (10,20,50) for r in (1,s//2,s-1)]
with (data/'study_summary.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['study','device','n','s','theory','observed'])
    for s in range(1,6):
        x=[cost(n,s) for n in range(s,91)]
        y=[curve(n,s) for n in range(s,91)]
        for n in range(s,91):w.writerow(['curve','cpu',n,s,cost(n,s),curve(n,s)])
        print(s,'Pearson',round(st.correlation(x,y),3),'max',round(max(y),2),'last',round(y[-1],2))
    for dev in ('cpu','gpu'):
        for n,s in pairs:w.writerow(['saving_pct',dev,n,s,eta(n,s),observed(n,s,dev)])
        for p in [pairs,[p for p in pairs if p[0]%p[1]>1],[p for p in pairs if p[0]%p[1]==1],[p for p in pairs if p[0]//p[1]==1 and p[0]%p[1]>1]]:
            v=[observed(n,s,dev) for n,s in p]
            print(dev,len(p),sum(t>0 for t in v),sum(t>=10 for t in v),[round(t,2) for t in (min(v),st.median(v),max(v))])
for n,s in [(19,10),(39,20),(99,50),(29,10),(59,20),(79,20)]:print(n,s,eta(n,s),observed(n,s,'cpu'),observed(n,s,'gpu'))

def plot(name,xmax,ymin,ymax,xticks,yticks,xlabel,ylabel,marks):
    lines=[r'\begin{tikzpicture}[font=\scriptsize,x=%.5fcm,y=%.5fcm]'%(7/xmax,3.8/(ymax-ymin))]
    for y in yticks:
        lines.append(r'\draw[black!20](0,%s)--(%s,%s);\node[left] at (0,%s){%s};'%(y,xmax,y,y,y))
    for x in xticks:
        lines.append(r'\node[below] at (%s,%s){%s};'%(x,ymin,x))
    lines.append(r'\draw(0,%s)--(0,%s)--(%s,%s);\node[below=10pt] at (%g,%s){%s};\node[rotate=90] at (%g,%g){%s};'%(ymax,ymin,xmax,ymin,xmax/2,ymin,xlabel,-.13*xmax,(ymin+ymax)/2,ylabel))
    save(name,lines+marks+[r'\end{tikzpicture}'])
def path(opt,p):
    return r'\draw[%s] plot coordinates {'%opt+' '.join('(%.4f,%.5f)'%(x,y) for x,y in p)+'};'
styles=['black','red!70!black,dashed','blueblack,densely dotted,thick','green!45!black,dash dot','blueblack,thick']
for fn,f,yl in [('predicted',cost,'Comparisons / output'),('measured',curve,'ns / output')]:
    marks=[]
    for s,opt in enumerate(styles,1):
        marks.append(path(opt,[(n,f(n,s)) for n in range(s,91)]))
        x=4+17*(s-1)
        marks.append(r'\draw[%s](%d,16)--++(6,0);\node[right] at (%d,16){$%d$};'%(opt,x,x+6,s))
    plot(fn,90,0,17,range(0,91,15),range(0,16,3),'Window length',yl,marks)
# Figure 6. Both devices use the same order. One point per pair shows the
# smaller time saving, consistent with the counts and the family table.
order=sorted(pairs,key=lambda p:(eta(*p),p[0]//p[1],p[1]))
with (data/'figure6.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow('index n s q r comparisons_pct cpu_A cpu_B cpu_lower gpu_A gpu_B gpu_lower'.split())
    for i,(n,s) in enumerate(order,1):
        w.writerow([i,n,s,n//s,n%s,eta(n,s),*savings(n,s,'cpu'),observed(n,s,'cpu'),
                    *savings(n,s,'gpu'),observed(n,s,'gpu')])
limit=max(30,10*math.ceil(max(abs(observed(n,s,d)) for n,s in order for d in ('cpu','gpu'))/10))
for dev in ['cpu','gpu']:
    lines=[r'\begin{tikzpicture}[x=1.82mm,y=0.74mm,font=\small]',
           r'\definecolor{obs}{HTML}{144F7D}',r'\definecolor{model}{HTML}{BC4815}',
           r'\node[anchor=west,inner sep=0] at (0,44) {\textbf{'+('Serial CPU' if dev=='cpu' else 'GPU')+r'}};',
           r'\fill[black!5](0.5,-'+str(limit)+') rectangle (15.5,'+str(limit)+');',
           r'\node at (8,35) {Controls};',r'\node at (30.5,35) {Fewer comparisons};']
    for y in range(-limit,limit+1,10):
        lines.append(fr'\draw[black!20](.5,{y})--(45.5,{y});\node[left] at (.5,{y}) {{{y}}};')
    lines+=[r'\draw[black!65](.5,0)--(45.5,0);',r'\draw[black!35,dashed](15.5,-30)--(15.5,30);',
            r'\node[rotate=90] at (-6,0) {Saving (\%)};']
    for i in [1,5,10,15,20,25,30,35,40,45]:
        lines.append(fr'\node[below] at ({i},-{limit}) {{{i}}};')
    lines.append(path('model,thick',[(i,eta(n,s)) for i,(n,s) in enumerate(order,1)]))
    for i,(n,s) in enumerate(order,1):
        lines.append(fr'\filldraw[fill=obs,draw=white,line width=.25pt]({i},{observed(n,s,dev):.5f}) circle (1.65pt);')
    lines.append(fr'\node at (23,{-limit-13}) {{Pairs ordered by comparison saving}};')
    save('paired_'+dev,lines+[r'\end{tikzpicture}'])
# n=15, s=4, N=16k+11, output length 4k. Exact ideal speedup.
from math import log10
marks=[]
for mode,opt in [('groups','blueblack,thick'),('lines','black,dashed')]:
    pts=[]
    for k in range(1,65):
        N=16*k+11
        pts.append((N,log10((N+4*k)/2*(k if mode=='groups' else 1))))
    marks.append(path(opt,pts))
plot('parallel',1050,1,5,range(0,1001,200),range(1,6),'Input side $N$',r'$\log_{10} S_\infty$',marks)

