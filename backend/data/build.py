import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.reference import DEPARTMENTS, GRADES, SITES
from app.settings import REPORT_END, REPORT_START

random.seed(42)
p=Path(__file__).resolve().parent/'hr.db'; p.unlink(missing_ok=True)
c=sqlite3.connect(p); c.executescript(f'''PRAGMA foreign_keys=ON;
CREATE TABLE sites(id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE);
CREATE TABLE departments(id INTEGER PRIMARY KEY,site_id INTEGER REFERENCES sites(id),name TEXT NOT NULL, UNIQUE(site_id,name));
CREATE TABLE grades(id INTEGER PRIMARY KEY);
CREATE TABLE employees(id INTEGER PRIMARY KEY);
CREATE TABLE employment_periods(id INTEGER PRIMARY KEY,employee_id INTEGER NOT NULL REFERENCES employees(id),department_id INTEGER NOT NULL REFERENCES departments(id),grade_id INTEGER NOT NULL REFERENCES grades(id),valid_from TEXT NOT NULL,valid_to TEXT, CHECK(valid_to IS NULL OR valid_to>valid_from));
CREATE TABLE events(id INTEGER PRIMARY KEY,employee_id INTEGER NOT NULL REFERENCES employees(id),event_date TEXT NOT NULL,event_type TEXT NOT NULL CHECK(event_type IN ('hire','dismissal','transfer','grade_change')),department_id INTEGER NOT NULL REFERENCES departments(id),grade_id INTEGER NOT NULL REFERENCES grades(id));
CREATE INDEX periods_dates ON employment_periods(valid_from,valid_to);
CREATE INDEX events_dates ON events(event_type,event_date);
CREATE VIEW workforce AS SELECT p.employee_id,s.name AS site,d.name AS department,p.grade_id AS grade,p.valid_from,p.valid_to FROM employment_periods p JOIN departments d ON d.id=p.department_id JOIN sites s ON s.id=d.site_id;
CREATE VIEW hr_events AS SELECT e.employee_id,e.event_date,e.event_type,s.name AS site,d.name AS department,e.grade_id AS grade FROM events e JOIN departments d ON d.id=e.department_id JOIN sites s ON s.id=d.site_id WHERE e.event_date >= '{REPORT_START.isoformat()}' AND e.event_date <= '{REPORT_END.isoformat()}';
''')
c.executemany('INSERT INTO sites VALUES (?,?)',enumerate(SITES,1)); c.executemany('INSERT INTO departments VALUES (?,?,?)',[(i*len(DEPARTMENTS)+j+1,i+1,n) for i in range(len(SITES)) for j,n in enumerate(DEPARTMENTS)]); c.executemany('INSERT INTO grades VALUES (?)',[(i,) for i in GRADES])
start=date(2015,1,1); end=REPORT_END
for i in range(1,10001):
 h=start+timedelta(days=random.randrange((end-start).days+1)); d=random.randrange(len(SITES)*len(DEPARTMENTS))+1; g=random.randrange(len(GRADES))+1; c.execute('INSERT INTO employees VALUES (?)',(i,)); c.execute('INSERT INTO events(employee_id,event_date,event_type,department_id,grade_id) VALUES (?,?,?,?,?)',(i,h.isoformat(),'hire',d,g)); cur=h; dismissed=False
 for _ in range(random.choices([0,1,2,3],[50,30,15,5])[0]):
  t=cur+timedelta(days=random.randint(90,1000))
  if t>end: break
  typ=random.choices(['dismissal','transfer','grade_change'],[35,35,30])[0]; c.execute('INSERT INTO employment_periods(employee_id,department_id,grade_id,valid_from,valid_to) VALUES (?,?,?,?,?)',(i,d,g,cur.isoformat(),t.isoformat()))
  if typ=='transfer': d=random.choice([x for x in range(1,len(SITES)*len(DEPARTMENTS)+1) if x!=d])
  if typ=='grade_change': g=random.choice([x for x in range(1,len(GRADES)+1) if x!=g])
  c.execute('INSERT INTO events(employee_id,event_date,event_type,department_id,grade_id) VALUES (?,?,?,?,?)',(i,t.isoformat(),typ,d,g)); cur=t
  if typ=='dismissal': dismissed=True; break
 if not dismissed: c.execute('INSERT INTO employment_periods(employee_id,department_id,grade_id,valid_from) VALUES (?,?,?,?)',(i,d,g,cur.isoformat()))
c.commit(); print(c.execute('SELECT event_type,count(*) FROM events GROUP BY event_type').fetchall()); print(c.execute('SELECT count(*) FROM workforce WHERE valid_from<=? AND (valid_to IS NULL OR valid_to>?)',(end.isoformat(),end.isoformat())).fetchone()); print(c.execute('PRAGMA integrity_check').fetchone()); c.close()
