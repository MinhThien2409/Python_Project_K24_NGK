# -*- coding: utf-8 -*-
"""Liet ke TC cua cac CN don gian + cac CN co Fail."""
import re
from collections import defaultdict

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table

DOC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v11.docx'
d = Document(DOC)
WANT = {'CN-01', 'CN-02', 'CN-03', 'CN-17', 'CN-13', 'CN-14', 'CN-15', 'CN-16'}
cur = None
by_cn = defaultdict(list)
for ch in d.element.body.iterchildren():
    if ch.tag == qn('w:p'):
        txt = ''.join(n.text or '' for n in ch.iter(qn('w:t'))).strip()
        m = re.match(r'(CN-\d\d)', txt)
        if m:
            cur = m.group(1)
    elif ch.tag == qn('w:tbl'):
        t = Table(ch, d)
        if t.rows and t.rows[0].cells[0].text.strip() == 'Mã TC':
            for r in t.rows[1:]:
                c = [x.text.strip().replace('\n', ' ') for x in r.cells]
                by_cn[cur].append(c)

for cn in sorted(WANT):
    print('\n==== %s (%d TC) ====' % (cn, len(by_cn[cn])))
    for c in by_cn[cn]:
        print(' %s [%s] %s' % (c[0], c[-1], c[3][:95]))
