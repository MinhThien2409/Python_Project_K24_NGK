# -*- coding: utf-8 -*-
"""Kiem tra PDF sau khi chen anh."""
import sys

import pymupdf

PDF = sys.argv[1] if len(sys.argv) > 1 else r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_co_anh.pdf'
d = pymupdf.open(PDF)
print('pages:', d.page_count)
for i, pg in enumerate(d):
    txt = pg.get_text()
    caps = [ln for ln in txt.splitlines() if ln.strip().startswith('Hình 5.')]
    if caps or pg.get_images(full=True):
        first = next((ln for ln in txt.splitlines() if ln.strip()), '')
        print(' page %2d | anh=%d | %s | %s' % (
            i + 1, len(pg.get_images(full=True)), ' / '.join(caps)[:70], first[:60]))
empty = [i + 1 for i, pg in enumerate(d) if len(pg.get_text().strip()) < 40]
print('empty-ish pages:', empty or 'khong co')
print('field errors in text:', 'Error!' in ''.join(p.get_text() for p in d))
