# -*- coding: utf-8 -*-
"""Them muc tai lap v13 vao auto_report_tests/README.md (giu nguyen noi dung cu)."""
from pathlib import Path

p = Path(r'D:\Python_Project_K24_NGK-002-quan-ly-role\auto_report_tests\README.md')
text = p.read_text(encoding='utf-8')

section = """

## Tai lap bao cao v13 (kiem thu tu dong)

v13 = v12 + Chuong 5 "Kiem thu tu dong voi Selenium IDE va Postman"; cac chuong
hop trang / tong hop / ket luan doi thanh 6 / 7 / 8. So lieu khong doi:
**435 TC, Pass 429 / Fail 6, 5 loi BUG-01..BUG-05**.

- Postman (CN-10, du GET/POST/PUT/DELETE):
  `postman/collections/Pobby_V13_CN10.postman_collection.json` +
  `postman/environments/Pobby_V13.postman_environment.json`
  (8 request, 23 assertion).
- Selenium IDE (CN-15, luong dang nhap + them vao gio):
  `tests/selenium/pobby_cn15_gio_hang.side` (1 test, 20 lenh, 4 diem kiem tra).
- Chay lai ca hai: `powershell -File auto_report_tests/run_v13_automation.ps1`
  (can app Flask o localhost:5000 va MySQL pobbydb da nap seed).
- Ket qua tham chieu: `auto_report_tests/postman_out/cn10_result.json`,
  `auto_report_tests/selenium_out/cn15_result.json`.
- Dung lai Word: `python auto_report_tests/build_v13.py`, sau do
  `powershell -File auto_report_tests/update_v13_toc.ps1` de cap nhat muc luc
  va xuat PDF.
- Kiem chung: `python auto_report_tests/verify_v13.py`,
  `python auto_report_tests/check_v13_pdf.py`.
- `Bao_cao_kiem_thu_v13.docx`: 222 trang; Chuong 4 tr.20, Chuong 5 tr.151,
  Chuong 6 tr.167, Chuong 7 tr.217, Chuong 8 tr.221; `FIELD_ERRORS=0`.
"""

if 'Tai lap bao cao v13' not in text:
    p.write_text(text.rstrip() + section, encoding='utf-8')
    print('appended')
else:
    print('already present')
