"""Render the main 64-case timing grid as an SVG with no dependencies."""
import csv
from pathlib import Path

root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'data/summary.csv').open()))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="745" viewBox="0 0 960 745">',
     '<rect width="960" height="745" fill="#f7f8fa"/><g font-family="Arial,sans-serif">']
def label(x,y,t,size=17,color='#142d44',anchor='middle',weight='normal'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{t}</text>')
label(32,44,'GenSMax vs. the faster library',27,anchor='start',weight='bold')
label(32,75,'RTX 2060   /   FP32 forward   /   Lower of two speedup factors   /   Above 1.00 favors GenSMax',17,anchor='start')
label(104,119,'Window / stride',16)
shapes=[(8,64,56),(4,32,112),(2,16,224),(1,8,512)]
for j,(b,c,h) in enumerate(shapes):
    label(280+183*j,119,f'{b} × {c} × {h}²',16,weight='bold')
for i,(n,s) in enumerate(sorted({(int(r['n']),int(r['s'])) for r in rows})):
    y=132+35*i
    label(104,y+22,f'{n} / {s}')
    for j,shape in enumerate(shapes):
        row=next(r for r in rows if tuple(int(r[k]) for k in 'NCHns')==(*shape,n,s))
        v=min(float(row['min_base_cudnn']),float(row['min_base_torch']))
        color='#07574f' if v>=2 else '#10756b' if v>=1/.9 else '#d4ece7' if v>1 else '#f4dfd3'
        svg.append(f'<rect x="{191+183*j}" y="{y}" width="178" height="31" rx="3" fill="{color}"/>')
        label(280+183*j,y+22,f'{v:.3f}×',17,'white' if v>=1/.9 else '#142d44')
label(32,720,'Main grid · 64 configurations. Dark green indicates at least 10% less time than both libraries in both runs.',16,anchor='start')
(root/'docs/overview.svg').write_text(''.join(svg)+'</g></svg>',encoding='utf8')
