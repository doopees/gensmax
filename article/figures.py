import csv,statistics as st
from pathlib import Path
d=Path(__file__).resolve().parent
rows=list(csv.DictReader((d.parent/'data/summary.csv').open()))
def case(r):return tuple(int(r[k]) for k in 'NCHWns')
def time(r,m,i):return float(r[i+'_'+m+'_us'])
def factor(r,ref='cuDNN',m='Base'):return min(time(r,ref,i)/time(r,m,i) for i in 'AB')
def score(r):return min(factor(r),factor(r,'PyTorch'))
def cost(n,s):return 2*n+n//s-3
pairs=sorted({case(r)[4:] for r in rows})

from math import ceil
def save(name,lines):
 (d/(name+'.tex')).write_text('\n'.join(lines)+'\n',encoding='ascii')
shapes=[(8,64,56),(4,32,112),(2,16,224),(1,8,512)]
grid=[]
for n,s in pairs:
 z=[r for r in rows if case(r)[-2:]==(n,s)]
 a=[next(score(r) for r in z if case(r)[:3]==shape) for shape in shapes]
 grid.append(f'{n}&{s}&'+ '&'.join(('\\textbf{%.3f}' if v>=1/.9 else '%.3f')%v for v in a)+'&%d/%d'%(sum(score(r)>=1/.9 for r in z),len(z))+r'\\')
save('grid',grid)
# Cost curves. Plus is undefined for zero remainder.
def coords(points):
 return ' '.join('(%g,%.5f)'%(x,y) for x,y in points)
def line(opt,points):
 return r'\draw['+opt+'] plot coordinates {'+coords(points)+'};'
a=[r'\begin{tikzpicture}[x=.084cm,y=.147cm,font=\scriptsize]',
r'\foreach \y in {0,5,10,15,20,25}{\draw[black!20] (0,\y)--(90,\y);\node[left] at (0,\y){\y};}',
r'\foreach \x in {0,15,...,90}{\node[below] at (\x,0){\x};}',
r'\draw (0,25)--(0,0)--(90,0); \node[rotate=90] at (-8,12.5){Comparisons per output};\node at (45,-3.5){Window length $n$};']
for s,opt in [(1,'black'),(2,'black,dashed'),(5,'black,densely dotted,thick'),(10,'blueblack,thick')]:
 a.append(line(opt,[(n,cost(n,s)/(1+n//s)) for n in range(s,91)]))
 a.append(r'\node[fill=white,inner sep=1pt] at (80,%.3f){$s=%d$};'%(cost(80,s)/(1+80//s)+1.3,s))
a.append(r'\end{tikzpicture}')
save('cost',a)
# Direct comparison of predicted and observed ratios for the two variants.
a=[r'\begin{tikzpicture}[x=.50cm,y=5.9cm,font=\scriptsize]',
r'\foreach \y in {.7,.8,.9,1,1.1,1.2}{\draw[black!18](.5,\y)--(11.5,\y);\node[left] at (.5,\y){\y};}',
r'\draw (.5,.65)--(.5,1.23);\draw[dashed](.5,1)--(11.5,1);',
r'\node[rotate=90] at (-1.1,.94){Base / Plus};']
for j,(n,s) in enumerate([(n,s) for n,s in pairs if n%s],1):
 a.append(r'\node[rotate=60,anchor=east] at (%d,.65){%d/%d};'%(j,n,s))
 y=cost(n,s)/(cost(n,s)-(n%s-1))
 a.append(r'\draw[blueblack,very thick](%.2f,%.5f)--(%.2f,%.5f);'%(j-.34,y,j+.34,y))
 z=sorted(factor(r,'Base','Plus') for r in rows if case(r)[-2:]==(n,s))
 for k,v in enumerate(z):
  a.append(r'\fill (%.3f,%.5f) circle (.65pt);'%(j+(k-(len(z)-1)/2)*.048,v))
a+=[r'\node at (6,.50){Window / stride};\end{tikzpicture}']
save('variants',a)
# All 88 observations, two-run conservative factor, no jitter in either variable.
a=[r'\begin{tikzpicture}[x=.96cm,y=.76cm,font=\scriptsize]',
r'\foreach \y in {1,2,3,4,5}{\draw[black!18](.6,\y)--(8.2,\y);\node[left] at (.6,\y){\y};}',
r'\foreach \x in {1,...,8}{\node[below] at (\x,.4){\x};}',
r'\draw (.6,5.5)--(.6,.4)--(8.2,.4);\draw[dashed](.6,1)--(8.2,1);',
r'\node[rotate=90] at (-.15,2.5){Conservative factor $R$};\node at (4.4,-.25){Window-to-stride ratio $n/s$};']
for r in rows:
 n,s=case(r)[-2:]
 a.append(r'\draw[blueblack](%.5f,%.5f) circle (1.35pt);'%(n/s,score(r)))
save('scatter',a+[r'\end{tikzpicture}'])
for rem in [1,4,9]:
 z=[r for r in rows if case(r)[-2]%case(r)[-1]==rem]
 print(rem,len(z),sum(factor(r,'Base','Plus')>1 for r in z),sum(factor(r,'Plus')>1 for r in z))
assert len(rows)==88 and sum(score(r)>=1/.9 for r in rows)==37

table=[]
for r in sorted(rows,key=case):
 if case(r)[-2:]!=(39,5):continue
 vals=[str(x) for x in case(r)[:3]]+['%.2f'%time(r,m,i) for i in 'AB' for m in ('Base','cuDNN','PyTorch')]+['%.3f'%score(r)]
 table.append('&'.join(vals)+r'\\')
save('shape',table)

more=[]
for shape in [(1,16,224),(4,16,224),(2,8,224),(2,32,224),(2,16,112),(2,16,320)]:
 vals=[]
 for pair in [(2,2),(7,1),(15,2),(39,5)]:
  r=next(r for r in rows if case(r)[:3]==shape and case(r)[-2:]==pair)
  vals.append(('\\textbf{%.3f}' if score(r)>=1/.9 else '%.3f')%score(r))
 more.append('&'.join(map(str,shape))+'&'+'&'.join(vals)+r'\\')
save('extra',more)

