# -*- coding: utf-8 -*-
"""Kiem chung PDF v9: so trang, huong trang, vi tri chuong, loi truong."""
import pymupdf

PDF = r'C:\Users\ADMIN\AppData\Local\Temp\opencode\preview_v9_final.pdf'

doc = pymupdf.open(PDF)
print('pages:', doc.page_count)
orient = ['L' if p.rect.width > p.rect.height else 'P' for p in doc]
landscape = [i + 1 for i, o in enumerate(orient) if o == 'L']
print('landscape count:', len(landscape), 'first:', landscape[:5], 'last:', landscape[-5:])

for marker in ['CHƯƠNG 4', 'CHƯƠNG 5', 'CHƯƠNG 6', 'CHƯƠNG 7']:
    hits = [i + 1 for i, p in enumerate(doc)
            if marker in p.get_text() and i + 1 not in (2, 3)]
    print(marker, '->', hits[:6])

bad = []
for i, p in enumerate(doc):
    txt = p.get_text()
    for token in ['Error!', 'Bookmark not defined', 'Reference source not found']:
        if token in txt:
            bad.append((i + 1, token))
print('field errors in pdf:', bad[:20], 'total:', len(bad))
