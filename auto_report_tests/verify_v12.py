# -*- coding: utf-8 -*-
"""Kiem chung Bao_cao_kiem_thu_v12.docx sau khi bo 15 TC."""
import re
from collections import Counter

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table

DOC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v12.docx'
d = Document(DOC)

rows = []
for ch in d.element.body.iterchildren():
    if ch.tag == qn('w:tbl'):
        t = Table(ch, d)
        if t.rows and t.rows[0].cells[0].text.strip() == 'Mã TC':
            for r in t.rows[1:]:
                rows.append([x.text.strip() for x in r.cells])

ids = [r[0] for r in rows]
pf = Counter(r[-1] for r in rows)
print('TC rows:', len(rows), 'unique:', len(set(ids)))
print('first/last:', ids[0], ids[-1])
print('PF:', dict(pf))
bad_ids = [x for x in ids if not re.fullmatch(r'TC-\d{3}', x)
           or int(x.split('-')[1]) > 435]
print('TC ngoai dai 001..435:', bad_ids)
print('TC 436..450 con:', [x for x in ids if 436 <= int(x.split('-')[1]) <= 450])

# Bang tom tat 6.5
t = d.tables[128]
print('\nBang 6.5:')
for r in t.rows:
    print(' ', ' | '.join(c.text.strip() for c in r.cells))

# Bang ky thuat
t = d.tables[124]
print('\nBang so TC theo ky thuat:')
for r in t.rows:
    print(' ', ' | '.join(c.text.strip() for c in r.cells))

# R6
t = d.tables[126]
print('\nR6:', ' | '.join(c.text.strip() for c in t.rows[6].cells))

# Cum tu cam
all_text = [p.text for p in d.paragraphs]
for tb in d.tables:
    for r in tb.rows:
        all_text.extend(c.text for c in r.cells)
joined = '\n'.join(all_text)
bad = ['TC-436', 'TC-437', 'TC-438', 'TC-439', 'TC-440', 'TC-441',
       'TC-442', 'TC-443', 'TC-444', 'TC-445', 'TC-446', 'TC-447',
       'TC-448', 'TC-449', 'TC-450', 'Bổ sung v10', 'bổ sung v10',
       'chờ chạy', '15 TC', '450 test case']
hits = {k: joined.count(k) for k in bad if k in joined}
print('\nCum con lai:', hits)

# Heading cac bang
print('\nHeading bang danh sach TC:')
for p in d.paragraphs:
    if p.text.strip().startswith('Bảng 4.') and 'Danh sách test case' in p.text:
        print(' ', p.text.strip())
