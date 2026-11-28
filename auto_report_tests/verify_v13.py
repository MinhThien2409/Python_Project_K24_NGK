# -*- coding: utf-8 -*-
"""Kiem chung cau truc va so lieu cua Bao_cao_kiem_thu_v13.docx."""
import re
from collections import Counter

from docx import Document

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13.docx'
d = Document(SRC)

print('=== HEADINGS ===')
for p in d.paragraphs:
    t = p.text.strip()
    if p.style.name == 'Heading 1':
        print('H1 |', t)
    elif p.style.name == 'Heading 2' and re.match(r'^\d+\.\d+\.', t):
        print('   H2 |', t)

print()
print('=== SECTIONS ===')
for i, s in enumerate(d.sections):
    print(i, s.start_type, s.orientation, s.page_width, s.page_height)

print()
print('=== TC ROWS ===')
tc_tables = 0
rows = []
for tb in d.tables:
    if len(tb.columns) == 8 and tb.rows[0].cells[0].text.strip() == 'Mã TC':
        tc_tables += 1
        for r in tb.rows[1:]:
            vals = [c.text.strip() for c in r.cells]
            if re.match(r'^TC-\d{3}$', vals[0]):
                rows.append(vals)
print('TC tables:', tc_tables, 'rows:', len(rows))
codes = [r[0] for r in rows]
print('unique:', len(set(codes)), 'first/last:', codes[0], codes[-1])
print('duplicates:', [c for c, n in Counter(codes).items() if n > 1])
print('PF:', Counter(r[7] for r in rows))
print('outside 001..435:', [c for c in codes if not (1 <= int(c[3:]) <= 435)])
print('436..450 present:', [c for c in codes if 436 <= int(c[3:]) <= 450])

print()
print('=== CAPTIONS 5.x / 6.x / 7.x ===')
for p in d.paragraphs:
    t = p.text.strip()
    if re.match(r'^(Bảng|Hình)\s+[4-7]\.', t):
        if re.match(r'^(Bảng|Hình)\s+[5-7]\.', t):
            print(' ', t[:110])

print()
print('=== MOVED TABLES ===')
for p in d.paragraphs:
    t = p.text.strip()
    if 'Danh sách test case — CN-10' in t or 'Danh sách test case — CN-15' in t:
        print(' ', t)

print()
print('=== TEXT CHECKS ===')
full = '\n'.join(p.text for p in d.paragraphs)
for k in ['Chương 5 trình bày kiểm thử hộp trắng',
          'Chương 6 trình bày kiểm thử hộp trắng',
          'Bảng 4.1.6.', 'Bảng 4.6.16.', 'Bảng 5.5.1', 'Bảng 5.5.2',
          'Selenium IDE', 'Postman', 'BUG-04', 'TC-371']:
    print('%-45s %d' % (k, full.count(k)))

bad = [t for t in ['Chưa thực thi', 'Bổ sung v10', 'chờ chạy', '450 test case'] if t in full]
print('bad strings:', bad)
