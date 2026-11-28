# -*- coding: utf-8 -*-
"""Khao sat cach chen anh / chu thich trong 2 tai lieu mau."""
import glob
import os

import pymupdf
from docx import Document
from docx.oxml.ns import qn

files = glob.glob(r'D:\KiểmThửPhầnMềm\*.docx') + glob.glob(r'D:\KiểmThửPhầnMềm\notgood\*.pdf')
for f in files:
    print('\n===', os.path.basename(f), '===')

    if f.lower().endswith('.docx'):
        d = Document(f)
        print('paragraphs', len(d.paragraphs), 'tables', len(d.tables),
              'inline_shapes', len(d.inline_shapes))
        pars = d.paragraphs
        shown = 0
        for i, p in enumerate(pars):
            has_img = bool(p._p.findall('.//' + qn('w:drawing'))) or bool(
                p._p.findall('.//' + qn('w:pict')))
            if not has_img:
                continue
            shown += 1
            if shown > 8:
                break
            print(' P%d align=%s style=%s text=%r' % (i, p.alignment, p.style.name, p.text[:100]))
            for j in range(max(0, i - 2), min(len(pars), i + 3)):
                q = pars[j]
                print('    [%d] %s | %r' % (j, q.style.name, q.text[:110]))
        continue

    # PDF
    d = pymupdf.open(f)
    print('pages', d.page_count)
    img_pages = [i + 1 for i, pg in enumerate(d) if pg.get_images(full=True)]
    print('pages co anh:', img_pages[:30], '... tong', len(img_pages))
    for n in img_pages[:5]:
        pg = d[n - 1]
        txt = [ln.strip() for ln in pg.get_text().splitlines() if ln.strip()]
        print(' --- trang', n, '| anh:', len(pg.get_images(full=True)))
        print('    dong dau :', ' / '.join(txt[:6])[:220])
        print('    dong cuoi:', ' / '.join(txt[-8:])[:260])
