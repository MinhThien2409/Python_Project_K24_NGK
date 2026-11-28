# -*- coding: utf-8 -*-
"""Chi tiet 15 TC moi + cac bang tom tat Chuong 6 cua v11."""
from docx import Document
from docx.oxml.ns import qn
from docx.table import Table

DOC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v11.docx'
d = Document(DOC)

print('=== 15 TC moi ===')
for ch in d.element.body.iterchildren():
    if ch.tag == qn('w:tbl'):
        t = Table(ch, d)
        if t.rows and t.rows[0].cells[0].text.strip() == 'Mã TC':
            for r in t.rows[1:]:
                c = [x.text.strip().replace('\n', ' ') for x in r.cells]
                if c[0].startswith('TC-4') and int(c[0].split('-')[1]) >= 436:
                    print('\n', c[0], '|', c[3][:90])
                    print('   steps:', c[4][:160])
                    print('   exp  :', c[5][:160])

print('\n=== Bang tom tat / rang buoc Chuong 6 ===')
for ti, t in enumerate(d.tables):
    if not t.rows:
        continue
    h = [c.text.strip() for c in t.rows[0].cells]
    if h and h[0] in ('Mã', 'Mã KT') and ('Ràng buộc' in h or 'Kỹ thuật' in h):
        print('\nTABLE', ti, h)
        for r in t.rows[1:]:
            print('  ', [c.text.strip().replace('\n', ' ')[:60] for c in r.cells])
