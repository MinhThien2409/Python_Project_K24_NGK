# -*- coding: utf-8 -*-
"""Render vai trang PDF v13 ra PNG de kiem tra hien thi."""
import pymupdf

PDF = r'C:\Users\ADMIN\AppData\Local\Temp\opencode\preview_v13_final.pdf'
OUT = r'C:\Users\ADMIN\AppData\Local\Temp\opencode\v13_pages'
import os

os.makedirs(OUT, exist_ok=True)
d = pymupdf.open(PDF)
for n in (4, 6, 151, 152, 158, 161, 165, 166, 167, 217):
    p = d[n - 1]
    pix = p.get_pixmap(dpi=110)
    path = os.path.join(OUT, 'page_%03d.png' % n)
    pix.save(path)
    print(path, pix.width, pix.height)
