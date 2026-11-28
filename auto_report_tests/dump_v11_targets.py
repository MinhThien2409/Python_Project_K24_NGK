# -*- coding: utf-8 -*-
"""Dump day du cac doan/bang can sua."""
from docx import Document

DOC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v11.docx'
d = Document(DOC)

for i in (29, 148, 156, 912, 921, 927):
    print('\nP%04d: %s' % (i, d.paragraphs[i].text))

for ti in (124, 125, 126, 128):
    t = d.tables[ti]
    print('\n===== TABLE %d (%d rows x %d cols) =====' % (
        ti, len(t.rows), len(t.columns)))
    for ri, row in enumerate(t.rows):
        print(' R%02d: %s' % (ri, ' || '.join(c.text.strip().replace('\n', ' ')
                                              for c in row.cells)))
