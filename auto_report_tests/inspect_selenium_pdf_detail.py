# -*- coding: utf-8 -*-
"""Chi tiet cac trang Chapter V (Selenium IDE) cua de tai Bán đĩa than."""
import glob

import pymupdf

pdf = glob.glob(r'D:\KiểmThửPhầnMềm\*Đĩa Than*.pdf')[0]
d = pymupdf.open(pdf)
for n in range(65, 88):
    pg = d[n - 1]
    lines = [x.strip() for x in pg.get_text().splitlines() if x.strip()
             and 'Downloaded by' not in x and 'Scan to open' not in x and 'lOMoARcPSD' not in x]
    # bo dong header/footer studocu
    lines = [x for x in lines if 'Kiem Thu Phan Mem' not in x and 'Studocu' not in x]
    print('\n===== PAGE %d (anh=%d) =====' % (n, len(pg.get_images(full=True))))
    print(' | '.join(lines[:18])[:900])
