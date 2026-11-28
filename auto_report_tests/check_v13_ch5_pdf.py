# -*- coding: utf-8 -*-
"""Kiem tra file tach rieng Chuong 5."""
import pymupdf

PDF = r'C:\Users\ADMIN\AppData\Local\Temp\opencode\preview_v13_ch5_tu_dong.pdf'
d = pymupdf.open(PDF)
print('pages:', d.page_count)
print('landscape pages:', sum(1 for p in d if p.rect.width > p.rect.height))

pages = [p.get_text() for p in d]
full = '\n'.join(pages)
for k in ['CHƯƠNG 5: KIỂM THỬ TỰ ĐỘNG', 'CHƯƠNG 6', 'Bảng 5.1.1', 'Bảng 5.3.2',
          'Bảng 5.4.2', 'Bảng 5.5.1', 'Bảng 5.5.2', 'Bảng 5.6.1',
          '23/23 assertion', 'TC-371', 'BUG-04', 'Tài liệu tách riêng']:
    print('%-34s %d' % (k, full.count(k)))

print()
print('empty-ish pages:')
for i, t in enumerate(pages):
    if len(t.strip()) < 40:
        print('  ', i + 1, repr(t.strip()[:40]))

print()
for i, t in enumerate(pages):
    first = [ln for ln in t.splitlines() if ln.strip()][:2]
    print(i + 1, '|', ' / '.join(x.strip()[:60] for x in first))
