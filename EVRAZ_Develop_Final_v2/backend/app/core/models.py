from dataclasses import dataclass, field
from datetime import date

METRICS = {'headcount','average_headcount','hires','dismissals','transfers','turnover','net_hiring','grade_changes'}
DIMENSIONS = {'site','department','grade','month','year'}
FORMATS = {'auto','text','table','bar','line','pie','horizontal_bar','grouped_bar'}
FILTERS = {'sites','departments','grades'}

@dataclass(frozen=True)
class Period:
    start: date
    end_exclusive: date
    def __post_init__(self):
        if type(self.start) is not date or type(self.end_exclusive) is not date or self.start >= self.end_exclusive:
            raise ValueError('Invalid period')
    @classmethod
    def year(cls, year):
        return cls(date(year,1,1),date(year+1,1,1))

@dataclass(frozen=True)
class Filters:
    # None means unrestricted; empty tuple means explicitly no matches.
    sites: tuple[str,...] | None = None
    departments: tuple[str,...] | None = None
    grades: tuple[str,...] | None = None
    def __post_init__(self):
        for key in FILTERS:
            values = getattr(self,key)
            if values is not None and (not isinstance(values,tuple) or any(not isinstance(x,str) or not x.strip() for x in values) or len(set(values)) != len(values)):
                raise ValueError('Invalid filter: '+key)

@dataclass(frozen=True)
class QuerySpec:
    metrics: tuple[str,...]
    period: Period
    filters: Filters = field(default_factory=Filters)
    group_by: tuple[str,...] = ()
    sort_metric: str | None = None
    descending: bool = True
    limit: int | None = None
    format: str = 'auto'
    include_summary: bool = False
    def __post_init__(self):
        if not isinstance(self.metrics,tuple) or not self.metrics or not set(self.metrics)<=METRICS or len(set(self.metrics))!=len(self.metrics): raise ValueError('Invalid metrics')
        if not isinstance(self.period,Period) or not isinstance(self.filters,Filters): raise ValueError('Invalid period or filters')
        if not isinstance(self.group_by,tuple) or not set(self.group_by)<=DIMENSIONS or len(set(self.group_by))!=len(self.group_by): raise ValueError('Invalid grouping')
        if self.sort_metric is not None and self.sort_metric not in self.metrics: raise ValueError('Invalid sort metric')
        if self.limit is not None and (type(self.limit) is not int or not 1<=self.limit<=1000): raise ValueError('Invalid limit')
        if self.format not in FORMATS: raise ValueError('Invalid format')
        if type(self.descending) is not bool or type(self.include_summary) is not bool: raise ValueError('Invalid boolean')
