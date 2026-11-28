# -*- coding: utf-8 -*-
"""Quet cac chuoi so lieu can dong bo khi bo 15 TC (436..450)."""
import re

from docx import Document

DOC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v11.docx'
d = Document(DOC)

KEYS = ['450', '435', '15 TC', 'Chưa chạy', 'chờ chạy', 'Bổ sung v10',
        'bổ sung v10', '+ 1', '+ 2', '+ 4', '+ 5', 'Chưa thực thi']

print('=== PARAGRAPHS ===')
for i, p in enumerate(d.paragraphs):
    t = p.text.strip()
    if not t:
        continue
    if any(k in t for k in KEYS):
        print('P%04d: %s' % (i, t[:200]))

print('\n=== TABLE CELLS (khac bang TC) ===')
for ti, tb in enumerate(d.tables):
    if not tb.rows:
        continue
    if tb.rows[0].cells[0].text.strip() == 'Mã TC':
        continue
    for ri, row in enumerate(tb.rows):
        for ci, c in enumerate(row.cells):
            t = c.text.strip()
            if t and any(k in t for k in KEYS):
                print('T%d R%d C%d: %s' % (ti, ri, ci, t[:160]))
