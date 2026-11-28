# -*- coding: utf-8 -*-
"""Dump chi tiet cac TC/phan can sua."""
from pathlib import Path

from docx import Document

BASE = Path(r'D:\KiểmThửPhầnMềm')
V9 = BASE / 'Bao_cao_kiem_thu_v9.docx'
IDS = {
    'TC-026', 'TC-058', 'TC-059', 'TC-060', 'TC-066', 'TC-083',
    'TC-093', 'TC-096', 'TC-098', 'TC-350', 'TC-371', 'TC-372',
    'TC-373', 'TC-375', 'TC-387',
} | {f'TC-{n:03d}' for n in range(312, 335)}

doc = Document(str(V9))
print('=== TC ROWS ===')
for ti, tb in enumerate(doc.tables):
    for ri, row in enumerate(tb.rows):
        cells = [c.text.strip() for c in row.cells]
        tc = cells[0] if cells else ''
        if tc in IDS:
            print(f'\nT{ti:02d} R{ri:03d} {tc}')
            print('  mong doi :', cells[5][:500])
            print('  thuc te  :', cells[6][:700])
            print('  PF       :', cells[7])

print('\n=== SECTION 6 PARAGRAPHS ===')
for i in range(900, min(len(doc.paragraphs), 950)):
    t = doc.paragraphs[i].text.strip()
    if t:
        print(f'P{i:04d}: {t[:400]}')

print('\n=== TABLES 120-124 ===')
for ti in range(120, min(len(doc.tables), 125)):
    tb = doc.tables[ti]
    print(f'\nT{ti:02d} rows={len(tb.rows)} cols={len(tb.columns)}')
    for ri, row in enumerate(tb.rows):
        print(' R%03d: %s' % (ri, ' || '.join(c.text.strip()[:160] for c in row.cells)))

print('\n=== COVER ACROSS VERSIONS ===')
for name in ['Bao_cao_kiem_thu_v6 (1).docx', 'Bao_cao_kiem_thu_v7.docx',
             'Bao_cao_kiem_thu_v8.docx', 'Bao_cao_kiem_thu_v9.docx']:
    p = BASE / name
    if not p.exists():
        continue
    print('\n--', name)
    for i, para in enumerate(Document(str(p)).paragraphs[:14]):
        print(f' P{i:03d}: {para.text.strip()[:160]}')
