"""Projection at HTTP boundaries; never mutate internal context or stored SQL."""
import re
from app.access import scope_label

FIELDS = frozenset(('answer','clarification','columns','rows','title','format','mode','text_summary','show_summary','chart_type','synthetic','scope_note','usage_id','resolved_template','question','created','refreshed'))

def localized_title(value):
    return re.sub(r'(направление)\s*:?\s*(REPAIR|SERV|PROD|LOG|ADM|CORP)\b', lambda m: m[1]+': '+scope_label(m[2].upper()), str(value), flags=re.I) if value else value

def public_result(result):
    output = {key: value for key, value in result.items() if key in FIELDS}
    for key in ('title','scope_note'):
        if key in output: output[key] = localized_title(output[key])
    return output
