# -*- coding: utf-8 -*-
"""Kiểm chứng Bao_cao_kiem_thu_v9.docx sau khi hiệu chỉnh."""
from collections import Counter
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table

V8 = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v8.docx')
V9 = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v9.docx')
EXPECT_PASS, EXPECT_FAIL = 429, 6
BAD_TOKENS = [
    'KỲ VỌNG BÁO CÁO', 'Kỳ vọng gốc', 'Sửa so với bản trước',
    'Bản trước ghi', 'Pa****ss', '(khung)',
]


def tc_tables(doc):
    out = []
    for ch in doc.element.body.iterchildren():
        if ch.tag == qn('w:tbl'):
            t = Table(ch, doc)
            if t.rows and t.rows[0].cells[0].text.strip() == 'Mã TC':
                out.append(t)
    return out


def ch5_items(doc):
    """Lay noi dung Chuong 5 that (khong phai muc luc o dau tai lieu)."""
    raw = []
    for ch in doc.element.body.iterchildren():
        if ch.tag == qn('w:p'):
            txt = ''.join(n.text or '' for n in ch.iter(qn('w:t'))).strip()
            raw.append(('P', txt))
        elif ch.tag == qn('w:tbl'):
            t = Table(ch, doc)
            raw.append(('T', tuple(tuple(c.text.strip() for c in r.cells)
                                   for r in t.rows)))
    starts = [i for i, (k, v) in enumerate(raw)
              if k == 'P' and v.startswith('CHƯƠNG 5')]
    s = starts[-1]
    e = next(i for i, (k, v) in enumerate(raw)
             if i > s and k == 'P' and v.startswith('CHƯƠNG 6'))
    return [(k, v.strip() if k == 'P' else v) for k, v in raw[s:e]]


d8, d9 = Document(str(V8)), Document(str(V9))
t8, t9 = tc_tables(d8), tc_tables(d9)
print('tables v8/v9:', len(t8), len(t9))
pf, ids = Counter(), []
empty_actual, bad_pf = [], []
for t in t9:
    for row in t.rows[1:]:
        c = [x.text.strip() for x in row.cells]
        tc = c[0]
        ids.append(tc)
        pf[c[7]] += 1
        if not c[6] or c[6] == '—':
            empty_actual.append(tc)
        if c[7] not in ('Pass', 'Fail'):
            bad_pf.append((tc, c[7]))
print('TC:', len(ids), 'unique:', len(set(ids)), 'first/last:', ids[0], ids[-1])
print('Pass/Fail:', dict(pf))
print('Khong co ket qua thuc te:', len(empty_actual), empty_actual[:10])
print('Pass/Fail khong hop le:', len(bad_pf), bad_pf[:10])

a, b = ch5_items(d8), ch5_items(d9)
print('Chuong 5:', len(a), len(b), 'identical:', a == b)

all_text = [p.text for p in d9.paragraphs]
for tb in d9.tables:
    for row in tb.rows:
        all_text.extend(c.text for c in row.cells)
joined = '\n'.join(all_text)
hits = {tok: joined.count(tok) for tok in BAD_TOKENS if tok in joined}
print('Cum tu nhap con lai:', hits)
chua_para = [i for i, p in enumerate(d9.paragraphs) if 'Chưa thực thi' in p.text]
chua_tc = []
for t in t9:
    for row in t.rows[1:]:
        if 'Chưa thực thi' in row.cells[6].text or 'Chưa thực thi' in row.cells[7].text:
            chua_tc.append(row.cells[0].text.strip())
print('Chua thuc thi ngoai header:', len(chua_para), len(chua_tc))

summary = next((tb for tb in d9.tables
                if tb.rows and [c.text.strip() for c in tb.rows[0].cells][:4]
                == ['Mã KT', 'Kỹ thuật', 'Tổng TC', 'Pass']), None)
summary_bad = []
if summary is not None:
    for row in summary.rows[1:]:
        if '—' in [c.text.strip() for c in row.cells]:
            summary_bad.append(row.cells[0].text.strip())
print('Bang 6.5 con dau "—":', summary_bad)

defects = next((tb for tb in d9.tables
                if tb.rows and tb.rows[0].cells[0].text.strip() == 'Mã lỗi'), None)
defect_ok = defects is not None and len(defects.rows) >= 6 and all(
    r.cells[1].text.strip() and r.cells[3].text.strip()
    for r in defects.rows[1:6])
print('Defect Report 5 dong:', defect_ok)

errors = []
if len(t9) != 24 or len(t8) != 24:
    errors.append('so luong bang Ch.4 khong dung')
if len(ids) != 435 or len(set(ids)) != 435:
    errors.append('khong du 435 TC duy nhat')
if ids and (ids[0] != 'TC-001' or ids[-1] != 'TC-435'):
    errors.append('ma TC dau/cuoi khong dung')
if pf['Pass'] != EXPECT_PASS or pf['Fail'] != EXPECT_FAIL:
    errors.append(f'ky vong Pass {EXPECT_PASS}/Fail {EXPECT_FAIL}')
if empty_actual or bad_pf:
    errors.append('con TC thieu ket qua hoac PF khong hop le')
if a != b:
    errors.append('Chuong 5 bi thay doi')
if hits:
    errors.append('con cum tu nhap: ' + ', '.join(hits))
if summary_bad:
    errors.append('Bang 6.5 con dau "—"')
if not defect_ok:
    errors.append('Defect Report chua du 5 dong')
if errors:
    raise SystemExit('LOI v9: ' + '; '.join(errors))
print('V9 OK')
