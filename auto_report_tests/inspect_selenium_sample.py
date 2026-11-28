# -*- coding: utf-8 -*-
"""Tim phan Selenium trong PDF Bán đĩa than va cau truc docx mau API."""
import glob
import re

import pymupdf
from docx import Document

# ---------- PDF ----------
pdf = glob.glob(r'D:\KiểmThửPhầnMềm\*Đĩa Than*.pdf')[0]
d = pymupdf.open(pdf)
hits = []
for i, pg in enumerate(d):
    t = pg.get_text()
    if re.search(r'(?i)selenium|selenium\s*IDE|tự động', t):
        hits.append(i + 1)
print('PDF pages chua Selenium/tu dong:', hits)
for n in hits[:12]:
    pg = d[n - 1]
    lines = [x.strip() for x in pg.get_text().splitlines() if x.strip()]
    print('\n===== PDF page', n, 'images', len(pg.get_images(full=True)), '=====')
    print('\n'.join(lines[:45])[:2200])

# ---------- DOCX ----------
print('\n\n######## DOCX API MAU ########')
doc = Document(r'D:\KiểmThửPhầnMềm\Kiem_thu_API_dang_nhap_v4.docx')
for i, p in enumerate(doc.paragraphs):
    if p.text.strip():
        print('P%02d [%s] %s' % (i, p.style.name, p.text[:170]))
