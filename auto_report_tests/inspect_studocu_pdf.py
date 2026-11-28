# -*- coding: utf-8 -*-
"""Xem trang co anh trong de tai mau Studocu."""
import glob

import pymupdf

f = glob.glob(r'D:\KiểmThửPhầnMềm\*Đĩa Than*.pdf')[0]
print('FILE:', f)
d = pymupdf.open(f)
print('pages', d.page_count)
nums = [i + 1 for i, pg in enumerate(d) if pg.get_images(full=True)]
print('pages co anh:', nums[:40], '| tong', len(nums))
for n in nums[:8]:
    pg = d[n - 1]
    lines = [ln.strip() for ln in pg.get_text().splitlines() if ln.strip()]
    print('\n--- page', n, 'images', len(pg.get_images(full=True)), '---')
    print('  dau :', ' / '.join(lines[:7])[:260])
    print('  cuoi:', ' / '.join(lines[-10:])[:320])
