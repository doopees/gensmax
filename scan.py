"""Audit the matched byte experiment and regenerate the serial plots (Python 3.12)."""
import csv
import gzip
import math
from pathlib import Path
import statistics as st
import sys

ROOT = Path(__file__).resolve().parent
NAMES = ('full', 'runtime', 'fixed')
COLORS = ('204C95', 'C94613', '00806C', '7E4098', '996200')


def cost(n, s):
    return (2*n + n//s - 3)/(n//s + 1)


def read_trials(folder):
    src = folder/'scan.csv'
    handle = src.open() if src.exists() else gzip.open(folder/'scan.csv.gz', 'rt')
    points = {}
    with handle as f:
        assert next(f).strip() == 'n,s,m,round,slot,impl,ticks'
        for _ in range(440):
            values = [[], [], []]
            for j in range(3000):
                n, s, m, rep, pos, impl, elapsed = map(int, next(f).split(','))
                if j == 0:
                    assert 1 <= s <= 5 and s <= n <= 90
                    g = n//s + 1
                    case = n, s, ((100000-n)//s+1)//g*g
                assert (n,s,m) == case and (rep,pos) == divmod(j,3)
                assert 0 <= impl < 3 and len(values[impl]) == rep and elapsed > 0
                values[impl].append(elapsed/m)
            for k, v in enumerate(values):
                assert (s,n,k) not in points and len(v) == 1000
                lo, med, hi = st.quantiles(v,n=4)
                points[s,n,k] = (m,cost(n,s),med,st.mean(v),lo,hi)
        assert not f.readline()
    return points


def panel(series, heading, step):
    # One coordinate for every integer n. Linear segments with no smoothing.
    lines = [r'\begin{tikzpicture}[x=1mm,y=1mm,font=\small]',
             r'\path[use as bounding box] (-8,-11) rectangle (85,57);',
             r'\node[anchor=west,inner sep=0] at (0,54) {\textbf{'+heading+'}};']
    for i in range(7):
        y = i*8
        lines.append(fr'\draw[black!16,line width=.28pt] (0,{y}) -- (81,{y});')
        lines.append(fr'\node[left] at (0,{y}) {{{i*step}}};')
    for n in range(0,91,15):
        lines.append(fr'\draw[black!60] ({.9*n},0) -- ++(0,-1) node[below] {{{n}}};')
    lines += [r'\node at (40.5,-9) {Window length $n$};',
              r'\draw[black!55] (0,48) -- (0,0) -- (81,0);']
    for s, color in enumerate(COLORS,1):
        lines.append(fr'\definecolor{{trace}}{{HTML}}{{{color}}}')
        assert len(series[s]) == 91-s and max(series[s]) <= 6*step
        coords = ' '.join(f'({n*.9:.1f},{v*8/step:.4f})' for n,v in enumerate(series[s],s))
        lines.append(r'\draw[trace,line width=.78pt,line join=round] plot coordinates {' + coords + '};')
    return '\n'.join(lines+[r'\end{tikzpicture}'])+'\n'


def main():
    data = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'data'
    dest = data if len(sys.argv)>1 else ROOT/'article'
    p = read_trials(data)
    with (data/'scan_summary.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow('s n impl outputs comparisons_per_output median_ticks mean_ticks q25_ticks q75_ticks'.split())
        for (s,n,k), values in sorted(p.items()):
            w.writerow([s,n,NAMES[k],*values])
    theory = {s:[cost(n,s) for n in range(s,91)] for s in range(1,6)}
    (dest/'scan_cost.tex').write_text(panel(theory,'(a) Comparisons per output',2),encoding='utf8')
    legend = [r'\begin{tikzpicture}[x=1mm,font=\small]']
    for i,c in enumerate(COLORS):
        legend.append(fr'\definecolor{{trace}}{{HTML}}{{{c}}}')
        legend.append(fr'\draw[trace,line width=1pt] ({i*22},0) -- ++(7,0) node[right,black] {{$s={i+1}$}};')
    (dest/'scan_key.tex').write_text('\n'.join(legend+[r'\end{tikzpicture}'])+'\n',encoding='utf8')
    corr, wins = [], []
    for k,label in enumerate(('All partials','Selected, runtime $G$','Selected, fixed $G$')):
        rho, counts = [], []
        for s,x in theory.items():
            ns = range(s,91)
            y = [p[s,n,k][2] for n in ns]
            rho.append(f'{st.correlation(x,y):.3f}')
            counts.append(str(sum(p[s,n,k][2] == min(p[s,n,i][2] for i in range(3)) for n in ns)))
        corr.append(label+' & '+' & '.join(rho)+r'\\')
        wins.append(label+' & '+' & '.join(counts)+r'\\')
    middle = [r'\midrule',r'\multicolumn{6}{l}{\emph{Window lengths with the lowest median time}}\\']
    (dest/'scan_table.tex').write_text('\n'.join(corr+middle+wins)+'\n',encoding='utf8')
    for k,name in enumerate(NAMES):
        for j,metric in [(2,'median'),(3,'mean')]:
            y = {s:[p[s,n,k][j] for n in range(s,91)] for s in theory}
            print(name,metric,'Pearson',*[round(st.correlation(theory[s],y[s]),4) for s in theory])
            if j == 2:
                print('median by stride',*[round(st.median(v),3) for v in y.values()])
                step = math.ceil(max(map(max,y.values()))/6)
                (dest/f'scan_{name}.tex').write_text(panel(y,'(b) Median TSC ticks per output',step),encoding='utf8')
        print('fastest',sum(p[s,n,k][2]==min(p[s,n,i][2] for i in range(3)) for s in theory for n in range(s,91)))


if __name__ == '__main__':
    main()
