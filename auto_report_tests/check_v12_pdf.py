# -*- coding: utf-8 -*-
"""Kiem tra PDF v12: so trang, huong trang, vi tri chuong, chuoi con sot."""
import pymupdf

PDF = r'C:\Users\ADMIN\AppData\Local\Temp\opencode\preview_v12_final.pdf'
d = pymupdf.open(PDF)
print('pages:', d.page_count)

land = []
for i, p in enumerate(d):
    if p.rect.width > p.rect.height:
        land.append(i + 1)
print('landscape count:', len(land),
      'first:', land[:5], 'last:', land[-5:] if land else [])

full = '\n'.join(p.get_text() for p in d)
for marker in ['CHƯƠNG 4', 'CHƯƠNG 5', 'CHƯƠNG 6', 'CHƯƠNG 7']:
    hits = [i + 1 for i, p in enumerate(d) if marker in p.get_text()]
    print(marker, '->', hits[:6])

for k in ['TC-436', 'TC-450', 'Bổ sung v10', 'chờ chạy', '450 test case',
          'Chưa thực thi']:
    print('%-16s %d' % (k, full.count(k)))

print('BUG-01..05:', [full.count('BUG-0%d' % i) for i in range(1, 6)])
