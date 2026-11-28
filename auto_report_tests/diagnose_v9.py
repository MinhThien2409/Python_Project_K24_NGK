# -*- coding: utf-8 -*-
"""Tim cac doan/bang can sua trong Bao_cao_kiem_thu_v9.docx."""
from pathlib import Path

from docx import Document

PATH = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v9.docx')
KEYS = [
    'Sửa so với bản trước', 'Bản trước', 'KỲ VỌNG BÁO CÁO', 'Kỳ vọng gốc',
    'Pa****ss', 'Trang 1 / 1', 'Chưa thực thi', '435/435', 'R6',
    'Defect', 'PHIẾU', 'GVHD', 'MSSV', '6.7', '6.5',
]
doc = Document(str(PATH))

print('=== PARAGRAPHS ===')
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if any(k.lower() in t.lower() for k in KEYS):
        print(f'P{i:04d}: {t[:300]}')

print('\n=== TABLES ===')
for ti, tb in enumerate(doc.tables):
    for ri, row in enumerate(tb.rows):
        for ci, cell in enumerate(row.cells):
            t = cell.text.strip()
            if any(k.lower() in t.lower() for k in KEYS):
                print(f'T{ti:02d} R{ri:03d} C{ci}: {t[:220]}')

print('\n=== COVER (first 30 paragraphs) ===')
for i, p in enumerate(doc.paragraphs[:30]):
    print(f'P{i:04d}: {p.text.strip()[:200]}')
