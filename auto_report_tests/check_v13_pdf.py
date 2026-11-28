# -*- coding: utf-8 -*-
"""Kiem tra PDF v13: so trang, huong trang, vi tri chuong, muc luc, chuoi con sot."""
import pymupdf

PDF = r'C:\Users\ADMIN\AppData\Local\Temp\opencode\preview_v13_final.pdf'
d = pymupdf.open(PDF)
print('pages:', d.page_count)

land = [i + 1 for i, p in enumerate(d) if p.rect.width > p.rect.height]
print('landscape count:', len(land), 'ranges first/last:', land[:4], land[-4:])

full_pages = [p.get_text() for p in d]
for marker in ['CHƯƠNG 4', 'CHƯƠNG 5', 'CHƯƠNG 6', 'CHƯƠNG 7', 'CHƯƠNG 8']:
    hits = [i + 1 for i, t in enumerate(full_pages) if marker in t]
    print(marker, '->', hits[:8])

print()
print('empty-ish pages (<40 chars):')
for i, t in enumerate(full_pages):
    if len(t.strip()) < 40:
        print('  page', i + 1, '|', repr(t.strip()[:40]))

print()
print('TOC page checks:')
for i, t in enumerate(full_pages[:12]):
    if 'MỤC LỤC' in t or 'CHƯƠNG 5: KIỂM THỬ TỰ ĐỘNG' in t:
        print('--- page', i + 1, '---')
        for line in t.splitlines():
            if 'CHƯƠNG' in line or 'KIỂM THỬ TỰ ĐỘNG' in line:
                print('   ', line.strip()[:100])

full = '\n'.join(full_pages)
print()
for k in ['Bảng 5.5.1', 'Bảng 5.5.2', 'Selenium IDE', 'newman', '23/23 assertion',
          'TC-371', 'BUG-04', 'Chương 5: KIỂM THỬ HỘP TRẮNG']:
    print('%-32s %d' % (k, full.count(k)))
