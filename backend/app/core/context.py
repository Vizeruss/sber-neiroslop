from dataclasses import replace

from .models import FILTERS, Period, QuerySpec


class ContextManager:
    def __init__(self, initial: QuerySpec, domains: dict[str,tuple[str,...]]):
        self.current = initial
        self.domains = {k:tuple(v) for k,v in domains.items()}
        self.history = []
        self.result_members = {}
    def remember_result(self, members):
        self.result_members = {k:tuple(v) for k,v in members.items() if k in FILTERS}
    def apply(self, operations):
        """Atomic patch: commit only after all operations validate."""
        s = self.current
        for op in operations:
            kind = op['op']; value = op.get('value')
            if kind in {'add','remove','replace','clear','freeze_result'}:
                key = op['field']
                if key not in FILTERS or key not in self.domains: raise ValueError('Unknown filter')
                domain = self.domains[key]
                old = getattr(s.filters,key)
                if kind == 'clear': new = None
                else:
                    if kind == 'freeze_result':
                        if key not in self.result_members: raise ValueError('No previous result members')
                        vals = self.result_members[key]
                    else:
                        if not isinstance(value,(list,tuple)) or isinstance(value,str): raise ValueError('Expected list')
                        vals = tuple(dict.fromkeys(value))
                    if not set(vals)<=set(domain): raise ValueError('Unknown filter value')
                    if kind in {'replace','freeze_result'}: new = vals
                    elif kind == 'add': new = None if old is None else tuple(dict.fromkeys(old+vals))
                    else: new = tuple(x for x in (domain if old is None else old) if x not in vals)
                s = replace(s,filters=replace(s.filters,**{key:new}))
                if kind == 'freeze_result': s = replace(s,limit=None)
            elif kind == 'set_period':
                if not isinstance(value,Period): raise ValueError('Expected Period')
                s = replace(s,period=value)
            elif kind == 'set_metrics':
                if not isinstance(value,(list,tuple)): raise ValueError('Expected metrics list')
                metrics=tuple(value)
                s=replace(s,metrics=metrics,sort_metric=s.sort_metric if s.sort_metric in metrics else None)
            elif kind == 'set_group_by': s=replace(s,group_by=tuple(value))
            elif kind == 'set_sort': s=replace(s,sort_metric=value,descending=op.get('descending',True))
            elif kind in {'set_format','set_limit','set_summary'}:
                s=replace(s,**{{'set_format':'format','set_limit':'limit','set_summary':'include_summary'}[kind]:value})
            else: raise ValueError('Unknown operation')
        if s != self.current:
            self.history.append((self.current,self.result_members.copy()))
            self.current=s
            # Format-only changes retain previous result membership.
            if any(op['op']!='set_format' for op in operations): self.result_members={}
        return s
    def undo(self):
        if self.history: self.current,self.result_members=self.history.pop()
        return self.current
