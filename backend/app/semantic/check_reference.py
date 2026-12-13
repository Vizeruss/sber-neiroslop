"""Run trusted organizer reference SQL only. Never accepts user/model SQL."""

import json
import math
import sqlite3

from .source import OFFICIAL, connect


def equal(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-6)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def main():
    cases = json.loads((OFFICIAL / 'typical_queries_open.json').read_text(encoding='utf-8-sig'))
    passed = failed = skipped = 0
    with connect() as con:
        for q in cases:
            if not q.get('sql') or q.get('rows') is None:
                skipped += 1
                print(q['id'], 'SKIP non-SQL')
                continue
            try:
                rows = con.execute(q['sql']).fetchall()
                ok = equal(rows, q['rows'])
                print(q['id'], 'PASS' if ok else 'FAIL')
                if ok:
                    passed += 1
                else:
                    failed += 1
            except sqlite3.Error as error:
                failed += 1
                print(q['id'], 'ERROR', error)
    print(f'PASS={passed} FAIL={failed} SKIP={skipped}')
    return bool(failed)


if __name__ == '__main__':
    raise SystemExit(main())
