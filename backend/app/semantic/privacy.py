"""Independent employee membership for published snapshot cells (read-only)."""
from functools import lru_cache
from .source import database_path, connect

@lru_cache(maxsize=64)
def _members(path, size, mtime, day):
    groups = {}
    with connect() as db:
        for ou,cat,grade,sex,emp in db.execute('''SELECT a.ou_id,p.cat_cd,a.grade_cd,e.sex,a.emp_id
          FROM f_assign a JOIN d_pos p ON p.pos_id=a.pos_id JOIN d_emp e ON e.emp_id=a.emp_id
          WHERE a.dt_beg<=? AND a.dt_end>=?''',(day,day)):
            groups.setdefault((ou,cat,grade,sex),set()).add(emp)
    return groups

class SnapshotK:
    def __init__(self):
        self.ids=set(); self.count=0; self.day=None; self.groups=None
    def step(self,day,ou,cat,grade,sex,hc):
        if day is None:return
        if self.day != day:
            path=database_path().resolve(); stat=path.stat()
            self.groups=_members(str(path),stat.st_size,stat.st_mtime_ns,day); self.day=day
        self.ids.update(self.groups.get((ou,cat,grade,sex),()))
        self.count += hc or 0
    def finalize(self): return min(self.count,len(self.ids))
