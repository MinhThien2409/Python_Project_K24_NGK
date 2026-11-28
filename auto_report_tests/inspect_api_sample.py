# -*- coding: utf-8 -*-
"""Khao sat chi tiet cach chen anh trong Kiem_thu_API_dang_nhap_v4.docx."""
from docx import Document
from docx.oxml.ns import qn

PATH = r'D:\KiểmThửPhầnMềm\Kiem_thu_API_dang_nhap_v4.docx'
d = Document(PATH)
print('paragraphs', len(d.paragraphs), 'tables', len(d.tables), 'inline_shapes', len(d.inline_shapes))

for ti, t in enumerate(d.tables):
    print('\n=== TABLE %d: rows=%d cols=%d ===' % (ti, len(t.rows), len(t.columns)))
    for ri, row in enumerate(t.rows):
        for ci, cell in enumerate(row.cells):
            txt = ' | '.join(p.text for p in cell.paragraphs if p.text.strip())
            imgs = cell._tc.findall('.//' + qn('w:drawing'))
            sizes = []
            for dr in imgs:
                ext = dr.find('.//' + qn('wp:extent'))
                if ext is not None:
                    sizes.append('%.1fx%.1fcm' % (int(ext.get('cx')) / 360000,
                                                  int(ext.get('cy')) / 360000))
            if txt or imgs:
                align = cell.paragraphs[0].alignment if cell.paragraphs else None
                print('  r%dc%d img=%s align=%s %r' % (ri, ci, sizes, align, txt[:160]))
