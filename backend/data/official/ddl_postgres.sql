-- Синтетическое кадровое хранилище (PostgreSQL 13+). Загрузка CSV: \copy <table> FROM 'csv/<table>.csv' CSV HEADER
CREATE TABLE d_ou_type   (ou_type TEXT PRIMARY KEY, ou_type_nm TEXT NOT NULL, descr TEXT);
CREATE TABLE d_org       (ou_id INTEGER PRIMARY KEY, ou_code TEXT NOT NULL, ou_name TEXT NOT NULL, ou_lvl INTEGER NOT NULL,
                          ou_type TEXT NOT NULL REFERENCES d_ou_type(ou_type), parent_ou_id INTEGER REFERENCES d_org(ou_id),
                          dt_beg DATE NOT NULL, dt_end DATE NOT NULL, is_actual INTEGER NOT NULL);
CREATE TABLE d_cat       (cat_cd TEXT PRIMARY KEY, cat_nm TEXT NOT NULL);
CREATE TABLE d_grade     (grade_cd INTEGER PRIMARY KEY, grade_nm TEXT NOT NULL, sal_min NUMERIC(12,2) NOT NULL, sal_max NUMERIC(12,2) NOT NULL,
                          cat_cd TEXT NOT NULL REFERENCES d_cat(cat_cd));
CREATE TABLE d_pos       (pos_id TEXT PRIMARY KEY, pos_nm TEXT NOT NULL, cat_cd TEXT NOT NULL REFERENCES d_cat(cat_cd));
CREATE TABLE d_term_reason (reason_cd TEXT PRIMARY KEY, reason_nm TEXT NOT NULL, is_vol INTEGER NOT NULL);
CREATE TABLE d_edu       (edu_cd TEXT PRIMARY KEY, edu_nm TEXT NOT NULL);
CREATE TABLE d_mv_type   (mv_type TEXT PRIMARY KEY, mv_type_nm TEXT NOT NULL);
CREATE TABLE d_emp_type  (emp_type TEXT PRIMARY KEY, emp_type_nm TEXT NOT NULL);
CREATE TABLE d_vac_status(status TEXT PRIMARY KEY, status_nm TEXT NOT NULL);
CREATE TABLE d_vac_src   (src TEXT PRIMARY KEY, src_nm TEXT NOT NULL);
CREATE TABLE d_emp       (emp_id INTEGER PRIMARY KEY, tab_num TEXT NOT NULL UNIQUE, fio TEXT NOT NULL, sex TEXT NOT NULL,
                          birth_dt DATE NOT NULL, hire_dt DATE NOT NULL, term_dt DATE, term_reason_cd TEXT REFERENCES d_term_reason(reason_cd),
                          edu_cd TEXT REFERENCES d_edu(edu_cd), city TEXT, email TEXT);
CREATE TABLE f_assign    (asg_id INTEGER PRIMARY KEY, emp_id INTEGER NOT NULL REFERENCES d_emp(emp_id), ou_id INTEGER NOT NULL REFERENCES d_org(ou_id),
                          pos_id TEXT NOT NULL REFERENCES d_pos(pos_id), grade_cd INTEGER NOT NULL REFERENCES d_grade(grade_cd),
                          emp_type TEXT NOT NULL REFERENCES d_emp_type(emp_type), rate NUMERIC(3,2) NOT NULL, salary NUMERIC(12,2) NOT NULL,
                          dt_beg DATE NOT NULL, dt_end DATE NOT NULL, is_actual INTEGER NOT NULL);
CREATE TABLE f_move      (mv_id INTEGER PRIMARY KEY, emp_id INTEGER NOT NULL REFERENCES d_emp(emp_id), mv_dt DATE NOT NULL,
                          mv_type TEXT NOT NULL REFERENCES d_mv_type(mv_type), ou_from INTEGER REFERENCES d_org(ou_id), ou_to INTEGER REFERENCES d_org(ou_id),
                          pos_from TEXT, pos_to TEXT, reason_cd TEXT REFERENCES d_term_reason(reason_cd));
CREATE TABLE f_hc_month  (rep_dt DATE NOT NULL, ou_id INTEGER NOT NULL REFERENCES d_org(ou_id), cat_cd TEXT NOT NULL REFERENCES d_cat(cat_cd),
                          grade_cd INTEGER NOT NULL REFERENCES d_grade(grade_cd), sex TEXT NOT NULL, hc INTEGER NOT NULL, fte NUMERIC(10,2) NOT NULL,
                          avg_sal NUMERIC(12,2), hired_cnt INTEGER NOT NULL, term_cnt INTEGER NOT NULL, term_vol_cnt INTEGER NOT NULL,
                          PRIMARY KEY (rep_dt, ou_id, cat_cd, grade_cd, sex));
CREATE TABLE f_vacancy   (vac_id INTEGER PRIMARY KEY, ou_id INTEGER NOT NULL REFERENCES d_org(ou_id), pos_id TEXT NOT NULL REFERENCES d_pos(pos_id),
                          grade_cd INTEGER NOT NULL REFERENCES d_grade(grade_cd), open_dt DATE NOT NULL, close_dt DATE,
                          status TEXT NOT NULL REFERENCES d_vac_status(status), src TEXT REFERENCES d_vac_src(src), days_to_close INTEGER);
CREATE INDEX ix_assign_emp ON f_assign(emp_id);
CREATE INDEX ix_assign_ou  ON f_assign(ou_id, dt_beg, dt_end);
CREATE INDEX ix_move_dt    ON f_move(mv_dt);
CREATE INDEX ix_hc_ou      ON f_hc_month(ou_id, rep_dt);
-- Представление: актуальная иерархия подразделений (путь до предприятия и дивизиона)
CREATE VIEW v_org_path AS
SELECT u.ou_id, u.ou_code, u.ou_name, u.ou_lvl, u.ou_type, u.dt_beg, u.dt_end, u.is_actual,
       s.ou_id AS shop_ou_id, s.ou_name AS shop_name,
       e.ou_id AS ent_ou_id, e.ou_name AS ent_name,
       d.ou_id AS div_ou_id, d.ou_name AS div_name
FROM d_org u
LEFT JOIN d_org s ON s.ou_id = CASE WHEN u.ou_lvl = 4 THEN u.parent_ou_id WHEN u.ou_lvl = 3 THEN u.ou_id END
LEFT JOIN d_org e ON e.ou_id = CASE WHEN u.ou_lvl = 4 THEN s.parent_ou_id WHEN u.ou_lvl = 3 THEN u.parent_ou_id WHEN u.ou_lvl = 2 THEN u.ou_id END
LEFT JOIN d_org d ON d.ou_id = CASE WHEN u.ou_lvl >= 2 THEN e.parent_ou_id WHEN u.ou_lvl = 1 THEN u.ou_id END;
