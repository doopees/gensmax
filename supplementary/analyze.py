"""Audit consecutive CPU runs and generate Figure 5. Python 3.12, no dependencies."""
import csv
import gzip
import math
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scan import COLORS, cost, panel

ARCHIVE = ROOT / 'supplementary'
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ARCHIVE
DEST = ROOT / 'article' if len(sys.argv) == 1 else DATA
S = range(1, 6)
RUNS = {
    'padding': ('full', 'pad'),
    'vectorization': ('full', 'pad'),
    'optimization_levels': ('full', 'pad', 'full_repeat'),
    'compiler_comparison': ('baseline', 'ternary', 'trial'),
}
FIELDS = 'cost median p05 mean p10 p95 q25 q75 trimmed_mean maximum'.split()


def collect(folder, name, pilot):
    path = folder / (name + '.csv')
    raw = path.open() if path.is_file() else gzip.open(str(path)+'.gz', 'rt')
    reps = 100 if pilot else 1000
    data = {}
    with raw:
        assert next(raw).strip() == 'n,s,m,rep,ticks'
        for s in S:
            for n in range(s, 31 if pilot and s > 1 else 91):
                g = n//s+1
                m = ((100000-n)//s+1)//g*g
                if name == 'pad':
                    m = math.ceil((100000-n+s)/(s*g))*g
                values = []
                for j in range(reps):
                    a,b,c,r,t = map(int,next(raw).split(','))
                    assert (a,b,c,r) == (n,s,m,j) and t > 0
                    values.append(t/m)
                values.sort()
                q = st.quantiles(values,n=100,method='inclusive')
                k = reps//20
                data[s,n] = (cost(n,s),q[49],q[4],st.mean(values),q[9],q[94],
                             q[24],q[74],st.mean(values[k:-k]),values[-1])
        assert not raw.readline()
    return data


def svg(folder, runs, control=False):
    """One row per run. Both timing panels use a common scale within each row."""
    items = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 {335*len(runs)}">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<g font-family="Arial,sans-serif" fill="#183448" font-size="14">']
    for j,(name,data) in enumerate(runs.items()):
        # The pilot uses n <= 30 for the common grid.
        end = max(n for s,n in data if s == 5)
        unit = 'per output' if control else 'TSC ticks per output'
        top = 335*j
        step = math.ceil(max(max(v[1:3]) for (s,n),v in data.items() if n<=end)/5)
        items.append(f'<text x="30" y="{top+24}" font-size="18" font-weight="bold">{name} · {unit}</text>')
        for s,color in enumerate(COLORS,1):
            items.append(f'<text x="{470+100*s}" y="{top+24}" fill="#{color}">s = {s}</text>')
        for index,label in [(1,'Median'),(2,'Mean' if control else '5th percentile')]:
            x = 55+(index-1)*533
            y = top+280
            items.append(f'<text x="{x}" y="{top+54}">{label}</text>')
            for i in range(6):
                yy = y-i*42
                items.append(f'<path d="M{x} {yy}h460" stroke="#d5dce0"/><text x="{x-8}" text-anchor="end" y="{yy+4}">{step*i}</text>')
            for n in range(0,end+1,end//6):
                items.append(f'<text x="{x+460*n/end}" text-anchor="middle" y="{y+18}">{n}</text>')
            items.append(f'<text x="{x+160}" y="{y+40}">Window length n</text>')
            for s,color in enumerate(COLORS,1):
                pts = ' '.join(f'{x+460*n/end:.2f},{y-42*data[s,n][index]/step:.2f}' for n in range(s,end+1))
                items.append(f'<polyline points="{pts}" stroke="#{color}" stroke-width="2" fill="none"/>')
    (folder/'curves.svg').write_text('\n'.join(items+['</g></svg>']),encoding='utf8')


def report(folder, runs):
    with (folder/'summary.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow(['run','s','n',*FIELDS])
        for run,data in runs.items():
            for (s,n),v in data.items():
                w.writerow([run,s,n,*v])
    with (folder/'directions.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow('run statistic rises matched_rises drops matched_drops flat'.split())
        for run,data in runs.items():
            for i in (1,2,3):
                pairs = [(v[0]-data[s,n-1][0],v[i]-data[s,n-1][i]) for (s,n),v in data.items() if s<n]
                result = [sum(x>0 for x,y in pairs),sum(x>0 and y>0 for x,y in pairs),
                          sum(x<0 for x,y in pairs),sum(x<0 and y<0 for x,y in pairs),
                          sum(x==0 for x,y in pairs)]
                w.writerow([run,FIELDS[i],*result])
                if folder.name=='padding' and run=='full':
                    print(FIELDS[i],result)
    svg(folder,runs)


def figure(data):
    series = [{s:[data[s,n][i] for n in range(s,91)] for s in S} for i in range(3)]
    scale = math.ceil(max(max(map(max,r.values())) for r in series[1:])/6)
    for r,name,title,step in zip(series,['cost','median','p05'],
            ['(a) Comparisons per output','(b) Median ticks per output','(c) 5th percentile, ticks per output'],[2,scale,scale]):
        tex = panel(r,title,step).replace('font=\\small','font=\\normalsize')
        (DEST/f'fig5_{name}.tex').write_text(tex,encoding='utf8')
    for n in [14,15]:
        print('s=5', n, data[5,n][:3])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O to enable validation')
    for experiment,names in RUNS.items():
        folder = DATA/experiment
        if not folder.is_dir():
            continue
        runs = {n:collect(folder,n,experiment=='compiler_comparison') for n in names
                if any((folder/(n+ext)).is_file() for ext in ['.csv','.csv.gz'])}
        if DATA == ARCHIVE:
            assert len(runs)==len(names)
        if runs:
            report(folder,runs)
            if experiment=='padding' and 'full' in runs:
                figure(runs['full'])

    if DATA == ARCHIVE:
        # Existing interleaved controls have no archived fifth-percentile summary.
        # Plot medians and means separately and label each clock's native unit.
        for exp,source in [('timing_methods','clock_summary'),('storage_strategies','scan_summary')]:
            with (ROOT/'data'/(source+'.csv')).open() as f:
                groups = {}
                for row in csv.DictReader(f):
                    s,n = int(row['s']),int(row['n'])
                    if exp=='timing_methods':
                        clock = ['steady clock (ns)','RDTSC (ticks)','RDTSCP (ticks)'][int(row['clock'])]
                        label = ['runtime','fixed'][int(row['impl'])]+' / '+clock
                        values = row['median'],row['mean']
                    else:
                        label = row['impl']+' (TSC ticks)'
                        values = row['median_ticks'],row['mean_ticks']
                    groups.setdefault(label,{})[s,n] = (cost(n,s),*map(float,values))
            assert all(len(d)==440 for d in groups.values())
            svg(DATA/exp,groups,control=True)

