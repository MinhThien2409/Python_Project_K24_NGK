# -*- coding: utf-8 -*-
"""Liet ke thanh phan Chuong 5 de chon vi tri chen anh."""
from docx import Document
from docx.oxml.ns import qn

PATH = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_tu_dong.docx'
d = Document(PATH)
pi = ti = 0
for ch in d.element.body.iterchildren():
    if ch.tag.endswith('}p'):
        txt = ''.join(t.text or '' for t in ch.iter(qn('w:t'))).strip()
        if txt:
            print('P%02d | %s' % (pi, txt[:150]))
        pi += 1
    elif ch.tag.endswith('}tbl'):
        first = ' | '.join(c.text.strip()[:25] for c in d.tables[ti].rows[0].cells[:3])
        print('T%02d | BANG: %s' % (ti, first[:150]))
        ti += 1
