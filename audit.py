"""Recompute the report from frozen runs or two new sweep folders. Standard library only."""
import csv, json, statistics, sys
from collections import defaultdict
from pathlib import Path

data = Path(__file__).resolve().parent / 'data'
fresh = sys.argv[1:]
if len(fresh) not in (0, 2):
    raise SystemExit('Usage: python audit.py [runA runB]')
summary = {tuple(int(r[k]) for k in 'NCHWns'): r for r in csv.DictReader((data/'summary.csv').open())}
runs = []
for i, label in enumerate('AB'):
    def file(name):
        return Path(fresh[i])/name if fresh else data/(label+'_'+name)
    cases = json.loads(file('meta.json').read_text())['configs']
    assert len(cases) == 88 and set(map(tuple,cases)) == summary.keys()
    samples = defaultdict(list)
    with file('samples.csv').open() as f:
        for r in csv.DictReader(f):
            samples[tuple(cases[int(r['id'])]), r['method']].append(float(r['resident_us']))
    times = {}
    for case, row in summary.items():
        methods = ['Base','cuDNN','PyTorch']
        if case[-2]%case[-1]:
            methods.append('Plus')
        if not fresh:
            methods.append('V2')
        times[case] = {}
        for method in methods:
            v = samples[case, method]
            assert len(v) == 3*len(methods)
            t = statistics.median(v)
            assert t > 0
            if not fresh:
                assert abs(t-float(row[f'{label}_{method}_us'])) < 1e-8
            times[case][method] = t
    print(label, sum(map(len,samples.values())), 'observations')
    runs.append(times)

def ratio(case, refs=('cuDNN','PyTorch')):
    return min(run[case][m]/run[case]['Base'] for run in runs for m in refs)

for refs in [('cuDNN',), ('PyTorch',), ('cuDNN','PyTorch')]:
    print(refs, sum(ratio(c,refs)>1 for c in summary), 'wins in both runs')
for group in [list(summary), [c for c in summary if c[-2]/c[-1]>=5], [c for c in summary if c[-2]/c[-1]<5]]:
    print(sum(ratio(c)>=1/0.9 for c in group), 'of',len(group),'with at least 10% less time')
