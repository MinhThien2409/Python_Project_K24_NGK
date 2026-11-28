# -*- coding: utf-8 -*-
"""Phan tich cau truc Bao_cao_kiem_thu_v11.docx."""
import re
from collections import Counter, defaultdict

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table

DOC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v11.docx'
d = Document(DOC)

cur = None
curtech = None
by_cn = defaultdict(list)
tech_of = {}
for ch in d.element.body.iterchildren():
    if ch.tag == qn('w:p'):
        txt = ''.join(n.text or '' for n in ch.iter(qn('w:t'))).strip()
        m = re.match(r'(CN-\d\d)', txt)
        if m:
            cur = m.group(1)
        m2 = re.match(r'4\.\d\. Kỹ thuật .*?\((EP|BVA|DA|DT|CE|PW|ST)\)', txt)
        if m2:
            curtech = m2.group(1)
    elif ch.tag == qn('w:tbl'):
        t = Table(ch, d)
        if t.rows and t.rows[0].cells[0].text.strip() == 'Mã TC':
            for r in t.rows[1:]:
                c = [x.text.strip() for x in r.cells]
                by_cn[cur].append((c[0], c[-1]))
                tech_of[c[0]] = curtech

print('CN | tech | total | Pass | Fail | ChuaChay | range')
tot = Counter()
for cn in sorted(by_cn):
    rows = by_cn[cn]
    pf = Counter(x[1] for x in rows)
    ids = [x[0] for x in rows]
    tot.update(pf)
    print('%s | %s | %d | %d | %d | %d | %s..%s' % (
        cn, tech_of.get(ids[0]), len(rows), pf['Pass'], pf['Fail'],
        pf['Chưa chạy'], ids[0], ids[-1]))
print('TOTAL:', dict(tot), 'sum=', sum(tot.values()))

print('\n--- 15 TC moi (>=436) ---')
for cn in sorted(by_cn):
    for tc, pf in by_cn[cn]:
        if int(tc.split('-')[1]) >= 436:
            print(tc, cn, tech_of.get(tc), pf)

print('\n--- Tech totals ---')
tech_tot = defaultdict(Counter)
for cn in by_cn:
    for tc, pf in by_cn[cn]:
        tech_tot[tech_of.get(tc)][pf] += 1
        tech_tot[tech_of.get(tc)]['_n'] += 1
for k in ['EP', 'BVA', 'DA', 'DT', 'CE', 'PW', 'ST']:
    print(k, dict(tech_tot[k]))
