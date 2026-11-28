# -*- coding: utf-8 -*-
"""Doi chieu file tach rieng Chuong 5 voi Chuong 5 cua v13 (ban chinh xac)."""
import re

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13.docx'
DST = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_tu_dong.docx'


def norm(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def body_items(doc):
    """Tra ve list (kind, obj, text) theo thu tu body."""
    items = []
    for ch in doc.element.body.iterchildren():
        if ch.tag.endswith('}p'):
            txt = norm(''.join(t.text or '' for t in ch.iter(qn('w:t'))))
            items.append(('p', ch, txt))
        elif ch.tag.endswith('}tbl'):
            items.append(('tbl', ch, ''))
    return items


def chapter_slice(doc, title_start, title_end):
    items = body_items(doc)
    start = None
    for i, (kind, el, txt) in enumerate(items):
        if kind == 'p' and txt.startswith(title_start):
            # bo qua muc luc: muc luc co so trang dinh lien o cuoi
            if re.search(r'\d$', txt):
                continue
            start = i
            break
    end = next(start + 1 + i for i, (k, el, t) in enumerate(items[start + 1:])
               if k == 'p' and t.startswith(title_end))
    return items[start:end]


src = Document(SRC)
dst = Document(DST)

print('=== Tieu de trong file tach rieng ===')
heads = []
for kind, el, txt in body_items(dst):
    if kind == 'p' and re.match(r'^5\.\d(\.\d)?\.\s', txt):
        heads.append(txt)
for h in heads:
    print('  ', h)
need = ['5.1.', '5.2.', '5.3.', '5.4.', '5.5.', '5.6.', '5.7.']
print('Thieu muc:', [k for k in need if not any(h.startswith(k) for h in heads)] or 'khong')

src_ch5 = chapter_slice(src, 'CHƯƠNG 5:', 'CHƯƠNG 6:')
dst_all = body_items(dst)

src_paras = [t for k, el, t in src_ch5 if k == 'p' and t]
dst_paras = [t for k, el, t in dst_all if k == 'p' and t]
 # bo dong ghi chu chen them
dst_real = [t for t in dst_paras if not t.startswith('Tài liệu tách riêng')]

print('\nSo doan van Chuong 5 trong v13:', len(src_paras))
print('So doan van trong file tach rieng (tru ghi chu):', len(dst_real))
missing = [t for t in src_paras if t not in dst_real]
extra = [t for t in dst_real if t not in src_paras]
print('Thieu:', len(missing), '| Thua:', len(extra))
for t in missing[:5]:
    print('  THIEU:', t[:110])
for t in extra[:5]:
    print('  THUA :', t[:110])

src_tbls = [el for k, el, t in src_ch5 if k == 'tbl']
dst_tbls = [el for k, el, t in dst_all if k == 'tbl']
print('\nSo bang: v13=%d, file rieng=%d' % (len(src_tbls), len(dst_tbls)))

def matrix(el, doc):
    return [[norm(c.text) for c in row.cells] for row in Table(el, doc).rows]

all_same = True
for i, (a, b) in enumerate(zip(src_tbls, dst_tbls), 1):
    ma, mb = matrix(a, src), matrix(b, dst)
    same = ma == mb
    all_same = all_same and same
    print('  bang %d: %dx%d khop=%s' % (i, len(ma), len(ma[0]) if ma else 0, same))
print('Tat ca bang khop:', all_same)

# TC rows trong 2 bang chi tiet
tc_rows = 0
for el in dst_tbls:
    m = matrix(el, dst)
    tc_rows += sum(1 for r in m if r and r[0].startswith('TC-'))
print('So dong TC trong file rieng:', tc_rows)

# So lieu
full = '\n'.join(dst_paras) + '\n' + '\n'.join(
    norm(c.text) for el in dst_tbls for row in Table(el, dst).rows for c in row.cells)
for k in ['435', '429', 'BUG-04', 'TC-371', '23/23', '78 ms', '6.962']:
    print('%-8s xuat hien %d lan' % (k, full.count(k)))

for bad in ['CHƯƠNG 6', 'CHƯƠNG 7', 'CHƯƠNG 8', 'TÀI LIỆU THAM KHẢO', 'DANH MỤC']:
    print('Sot "%s":' % bad, bad in full)

# Kiem tra v13 goc con nguyen Chuong 5 va 6
src_all = [t for k, el, t in body_items(src) if k == 'p']
print('\nv13 con CHUONG 5:', any(t.startswith('CHƯƠNG 5: KIỂM THỬ TỰ ĐỘNG VỚI SELENIUM') for t in src_all))
print('v13 con CHUONG 6:', any(t.startswith('CHƯƠNG 6:') for t in src_all))
print('v13 so bang:', len(src.tables))
print('v13 so doan:', len(src.paragraphs))
