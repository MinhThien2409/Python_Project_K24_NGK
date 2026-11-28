# -*- coding: utf-8 -*-
import pymupdf

pdf = r'C:\Users\ADMIN\AppData\Local\Temp\opencode\preview_ch5_cau_truc_mau.pdf'
d = pymupdf.open(pdf)
t = '\n'.join(p.get_text() for p in d)
keys = [
    'Đối chiếu cập nhật số lượng món không có trong giỏ — TC-371.',
    'Kiểm tra đăng nhập Customer',
    'Kiểm tra mở giỏ hàng',
    'S5 — Cập nhật số lượng',
    'Bảng 5.4.3.',
    'Hình 5.4.5.',
    '5.4.5. Nhận xét',
]
for k in keys:
    print('%-60s %d' % (k, t.count(k)))
print('pages', d.page_count)
