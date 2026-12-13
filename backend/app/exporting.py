"""Minimal standards-compliant OOXML workbook; no HTML disguised as Excel."""
import csv, io, zipfile
from xml.sax.saxutils import escape
import re

def cell_text(v):
    v='' if v is None else str(v)
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',v)

def csv_bytes(report):
    out=io.StringIO(); w=csv.writer(out,delimiter=';',lineterminator='\r\n')
    def safe(v):
        if isinstance(v,(int,float)) and not isinstance(v,bool):return v
        text=cell_text(v)
        return "'"+text if re.match(r'^\s*[=+@\-]|^[\t\r\n]',text) else text
    for row in [report['columns'],*report['rows']]:w.writerow([safe(v) for v in row])
    return out.getvalue().encode('utf-8-sig')

def col_name(i):
    r='';i+=1
    while i:i,rem=divmod(i-1,26);r=chr(65+rem)+r
    return r

def xlsx_bytes(report):
    data=[]
    for i,row in enumerate([report['columns'],*report['rows']],1):
        cells=[]
        for j,value in enumerate(row):
            name=f'{col_name(j)}{i}'
            if isinstance(value,(int,float)) and not isinstance(value,bool):cells.append(f'<c r="{name}"><v>{value}</v></c>')
            else:cells.append(f'<c r="{name}" t="inlineStr"><is><t xml:space="preserve">{escape(cell_text(value))}</t></is></c>')
        data.append(f'<row r="{i}">'+''.join(cells)+'</row>')
    ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'; rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships'; pkg='http://schemas.openxmlformats.org/package/2006/relationships'
    parts={
      '[Content_Types].xml':'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
      '_rels/.rels':f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
      'xl/workbook.xml':f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="Отчёт" sheetId="1" r:id="rId1"/></sheets></workbook>',
      'xl/_rels/workbook.xml.rels':f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
      'xl/worksheets/sheet1.xml':f'<worksheet xmlns="{ns}"><sheetData>'+''.join(data)+'</sheetData></worksheet>'}
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for path,xml in parts.items():z.writestr(path,'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'+xml)
    return out.getvalue()
