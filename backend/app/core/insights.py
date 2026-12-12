"""Deterministic facts from a bounded analytical result, not causal inference."""
from math import isfinite

from .catalog import CATALOG


def number(x):
    return type(x) in (int,float) and isfinite(x)

def analyze(spec, columns, rows):
    if len(set(columns)) != len(columns) or any(len(r)!=len(columns) for r in rows):
        raise ValueError('Некорректная структура результата')
    records=[dict(zip(columns,r)) for r in rows]
    facts=[]
    dims=spec.group_by
    def label(r): return ' / '.join(str(r[d]) for d in dims)
    for m in spec.metrics:
        valid=[r for r in records if number(r.get(m))]
        if not valid: continue
        unit=CATALOG[m][1]
        if len(valid)>1 and dims:
            for kind,fn in [('max',max),('min',min)]:
                v=fn(r[m] for r in valid)
                facts.append(dict(kind=kind,metric=m,value=v,groups=[label(r) for r in valid if r[m]==v],unit=unit))
        if len(records)==1 and not dims:
            facts.append(dict(kind='value',metric=m,value=valid[0][m],unit=unit))
        # Only additive event counts; no totals for snapshots or rates.
        if dims and unit=='events' and len(valid)==len(records):
            facts.append(dict(kind='sum',metric=m,value=sum(r[m] for r in valid),unit=unit))
        if len(dims)==1 and dims[0] in ('month','year') and spec.limit is None and len(valid)==len(records) and len(valid)>1:
            ordered=sorted(valid,key=lambda r:r[dims[0]])
            a,b=ordered[0],ordered[-1]
            delta=b[m]-a[m]
            facts.append(dict(kind='change',metric=m,unit=unit,first=label(a),last=label(b),delta=delta,relative=None if a[m]==0 else delta/abs(a[m])*100))
    return facts

def fmt(v): return f'{v:,.2f}'.rstrip('0').rstrip('.').replace(',',' ').replace('.',',')

def summarize(facts):
    lines=[]
    for f in facts:
        name,unit,_=CATALOG[f['metric']]; suffix='%' if unit=='percent' else ' чел.' if unit=='people' else ' событий'
        k=f['kind']
        if k in ('max','min'):
            lines.append(f'{name}: {"максимум" if k=="max" else "минимум"} среди показанных групп — {", ".join(f["groups"])} ({fmt(f["value"])}{suffix}).')
        elif k=='sum': lines.append(f'{name}: сумма по показанным строкам — {fmt(f["value"])}{suffix}.')
        elif k=='value': lines.append(f'{name}: {fmt(f["value"])}{suffix}.')
        elif k=='change':
            u=' п. п.' if unit=='percent' else suffix
            lines.append(f'{name}: изменение между {f["first"]} и {f["last"]} — {fmt(f["delta"])}{u}'+(f' ({fmt(f["relative"])}% относительно модуля исходного значения).' if f['relative'] is not None else '; относительное изменение не определено.'))
    return '\n'.join(lines) or 'Недостаточно данных для числового вывода.'
