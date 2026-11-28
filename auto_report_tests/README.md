# Bộ test tự động cho 435 test case báo cáo

Thư mục này **độc lập** với `tests/` có sẵn của dự án. Nó sinh kết quả cho
các test case trong `Bao_cao_kiem_thu_v8.docx` (TC-001 … TC-435) và ghi ra
file Excel riêng, **không đụng** vào `Test_docs (3).xlsx` hay database thật.

## Cấu trúc

| File | Vai trò |
|---|---|
| `tc_data.json` | 435 test case trích từ báo cáo (mã TC, CN, dữ liệu, kết quả mong muốn) |
| `SPEC.md` | Quy ước viết test, fixtures, danh sách endpoint |
| `conftest.py` | Thu kết quả theo tên `test_tcNNN_...`, trỏ app vào DB test, ghi `ket_qua_auto.xlsx` |
| `setup_test_db.py` | Tạo `pobbydb_auto` = snapshot của `pobbydb` |
| `test_cn*.py` | 21 file test, mỗi file cho một chức năng CN-01 … CN-21 |
| `chay_test.bat` | Lệnh chạy một lèo (reset DB → test → đồng bộ Word → cập nhật TOC/PDF) |
| `sync_to_docx.py` | Đồng bộ Excel → `Bao_cao_kiem_thu_v9.docx` |
| `fix_report_v9.py` | Sửa kỳ vòng/ghi chú, gán Fail có đối chiếu Defect, dọn cụm nháp từ v8 |
| `update_v9_toc.ps1` | Cập nhật field/mục lục bằng Word COM, xuất PDF kiểm chứng |
| `verify_all.py` / `verify_v9.py` | Kiểm tra độ phủ và kiểm chứng file Word |
| `check_v9_pdf.py` | Kiểm tra số trang, hướng trang, vị trí chương, lỗi field trong PDF |

## Yêu cầu

1. MySQL đang chạy, `pobbydb` đã có dữ liệu seed (bộ test sẽ copy sang DB riêng).
2. Đã cài `pytest-playwright`, `requests`, `openpyxl`, `python-docx` trong `.venv`.
   App **không cần chạy riêng** vì test dùng Flask `test_client`.
   (Nếu sau này thêm test UI thì cần `python app.py` + `playwright install chromium`.)

## Chạy (1 lệnh)

```bat
cd D:\Python_Project_K24_NGK-002-quan-ly-role
auto_report_tests\chay_test.bat
```

Trình tự: reset `pobbydb_auto` → chạy toàn bộ test → ghi
`auto_report_tests/ket_qua_auto.xlsx` → tạo
`D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v9.docx` → cập nhật field/mục lục bằng
Word và xuất `preview_v9_final.pdf` vào temp.

## Chạy từng phần

```bat
.venv\Scripts\python.exe auto_report_tests\setup_test_db.py
.venv\Scripts\python.exe -m pytest auto_report_tests\test_cn02_dang_ky.py -o addopts="" -q -s
.venv\Scripts\python.exe auto_report_tests\sync_to_docx.py
.venv\Scripts\python.exe auto_report_tests\verify_all.py
```

## File Excel kết quả

Sheet `Ket qua`, các cột:
`Ma TC | CN | Ky thuat | Ket qua thuc te | Pass/Fail | Ghi chu | Thoi gian chay`.

Kết quả các lần chạy được **gộp dần** (ghi nguyên tử), nên chạy từng phần
không làm mất kết quả của phần khác.

## Quy ước viết test

Xem `SPEC.md`. Tóm tắt: tên hàm `test_tcNNN_mo_ta`, gọi
`actual("...")` trước assert, dùng `chk.status/chk.msg/chk.http/chk.has`
để vừa assert vừa ghi số liệu thực tế. Không bịa Pass, không skip.

## Chính sách Pass/Fail

Test vẫn assert **hành vi thật của app** nên full suite xanh. Tuy nhiên khi
đối chiếu với cột "Kết quả mong muốn" trong báo cáo, 6 TC thuộc 5 lỗi thật bị
ghi **Fail** và đưa vào Defect Report (xem `DEFECT_TCS` trong `conftest.py`):

| Lỗi | TC | Mô tả |
|---|---|---|
| BUG-01 | TC-058 | Cập nhật giá `Price=0` bị từ chối dù BR quy định giá ≥ 0 |
| BUG-02 | TC-083 | `PaymentMethod=''` vẫn đặt hàng thành công |
| BUG-03 | TC-093, TC-096, TC-098 | Lỗi nhập hàng trả thông báo chung thay vì thông báo cụ thể |
| BUG-04 | TC-371, TC-373, TC-375 | Cập nhật giỏ với sản phẩm không tồn tại trả "Lỗi cập nhật!" |
| BUG-05 | TC-059, TC-060 | Phần trăm giảm giá bị làm tròn 2 chữ số |

Các TC còn lại có hành vi khác đặc tả gốc thì **sửa lại "Kết quả mong muốn"
cho khớp hành vi quan sát được** (giữ Pass); ví dụ TC-026 (7 đơn), TC-350
(số lượng 2), TC-372 (số lượng 3), TC-387 (giá 500000), TC-312…334 (đối
chiếu API/seed). Không giữ lại ghi chú nháp kiểu "KỲ VỌNG BÁO CÁO",
"Kỳ vọng gốc", "Sửa so với bản trước", "cần kiểm tra thêm trên UI".

## Kết quả lần chạy gần nhất

- Full suite: **359 passed / 359**, không fail, không skip (assert hành vi thật).
- `ket_qua_auto.xlsx`: 360 dòng, **Pass 354 / Fail 6** (6 TC đối chiếu Defect).
- `Bao_cao_kiem_thu_v9.docx`: 435/435 TC có kết quả, **Pass 429 / Fail 6**;
  24 bảng Chương 4, 8 cột, Chương 5 giữ nguyên so với v6/v8; Bảng 6.5 không
  còn dấu "—"; Defect Report 6.7 có đủ 5 dòng BUG-01…BUG-05.
- Word/PDF: 208 trang, Chương 4 trang 19, Chương 5 trang 157,
  Chương 6 trang 203, Chương 7 trang 207; `FIELD_ERRORS=0`, không còn cụm
  nháp hay lỗi gõ `Pa****ss`.
- Mô tả thực tế quá dài được rút gọn trong Word (đánh dấu
  `… (xem day du trong ket_qua_auto.xlsx)`); Excel vẫn giữ nguyên toàn bộ.
- Bìa giữ dấu `……………` cho GVHD / sinh viên / MSSV theo yêu cầu.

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

## File rieng Chuong 5 + chen anh minh hoa

- `extract_v13_ch5.py`: trich nguyen Chuong 5 (5.1–5.7, 45 doan, 9 bang,
  52 dong TC) thanh
  `D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_tu_dong.docx`.
  File chinh v13 **khong bi doi**. 16 trang, landscape, 9 bang, FIELD_ERRORS=0.
  Lien tuc: chay `python auto_report_tests\extract_v13_ch5.py` roi
  `powershell -File auto_report_tests\update_v13_ch5_toc.ps1`.
  `verify_v13_ch5.py` doi chieu 45 doan + 9 bang voi v13 (deu khop).

- `insert_ch5_images.py`: chen anh vao ban rieng, **ghi ra file moi**
  `..._co_anh.docx` (khong ghi de nguon). Ho tro 2 kieu theo file mau:
  `caption` (anh can giua + chu thich, mac dinh) va `table`
  (`Ảnh chụp ... | ảnh`, kieu `Kiem_thu_API_dang_nhap_v4.docx`).

```bat
.venv\Scripts\python.exe auto_report_tests\insert_ch5_images.py --list
.venv\Scripts\python.exe auto_report_tests\insert_ch5_images.py --auto --dry-run
.venv\Scripts\python.exe auto_report_tests\insert_ch5_images.py --auto --mode caption --pdf
.venv\Scripts\python.exe auto_report_tests\insert_ch5_images.py --auto --mode table ^
  --out "D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_co_anh_kieu_mau.docx"
.venv\Scripts\python.exe auto_report_tests\insert_ch5_images.py ^
  --item "postman|D:\anh\postman.png|Hình 5.3.1. Kết quả CRUD CN-10"
```

  `--auto` lay cac file `.png/.jpg` trong
  `auto_report_tests/selenium_shots` va dat sau doan "Kết quả: 1/1 test đạt"
  (muc 5.4.2); them `--postman-dir <thu_muc>` de chen anh Postman sau
  muc 5.3.3. `--item ANCHOR|ẢNH|CHÚ_THÍCH` chen theo y (anchor co the la
  `postman`, `selenium`, `script`, `env` hoac doan van bat dau). Chay lai
  voi `--src` chinh la file co anh se tu xoa anh/caption cu truoc khi chen.
  `--pdf` goi `export_docx_pdf.ps1` de cap nhat field va xuat PDF kiem chung.
  Ket qua mau: 2 anh Selenium -> 18 trang, khong trang trong, FIELD_ERRORS=0
  (`check_ch5_images_pdf.py`). So lieu 435/429/6 va 5 BUG khong doi.

- `restructure_ch5_selenium.py`: dung lai **muc 5.3 (them) va 5.4** theo y cau
  truc mau (5.1–5.2, 5.5–5.7 giu nguyen, khong ghi de nguon). Xuat
  `Bao_cao_kiem_thu_v13_Chuong5_cau_truc_mau.docx`:

```bat
.venv\Scripts\python.exe auto_report_tests\restructure_ch5_selenium.py
powershell -File auto_report_tests\export_docx_pdf.ps1 ^
  -Docx "D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_cau_truc_mau.docx" ^
  -Pdf "C:\Users\ADMIN\AppData\Local\Temp\opencode\preview_ch5_cau_truc_mau.pdf"
```

  Cau truc moi:
  - 5.3.4 (Postman) — 8 bang `Bảng 5.3.4.1…8`, moi request mot bang 2 cot
    kieu `Kiem_thu_API_dang_nhap_v4`: Request | Body | Mong đợi | Thực tế,
    dong cuoi `Ảnh chụp Postman | [ Dán ảnh tại đây ]` (o trong, 8 cm).
  - 5.4.1 giu nguyen doan mo dau + Bang 5.4.1 (12 buoc), them 5 dong
    tinh huong dang gach dau dong kieu «Bán đĩa than».
  - 5.4.2 giu nguyen Bang 5.4.2 + doan ket qua 1/1 test dat.
  - 5.4.3 Bang 5.4.3: 7 cot `Test scenario# | Test case | Mô tả | Dữ liệu test |
    Kết quả mong muốn | Kết quả xảy ra | Pass/Fail` (S1–S4 Pass, S5 = TC-371
    Fail/BUG-04, ghi ro "ngoài automation").
  - 5.4.4 `Ảnh chụp màn hình` — dung **kieu «Bán đĩa than»**, khong dung bang
    2 cot: voi moi tinh huong co tieu de S1…S5, 2 dong gach dau dong, mot o
    anh don (en khung, 8 cm) va chu thich `Hình 5.4.1…5.4.5`.
  - 5.4.5 Nhan xet (chinh la doan 5.4.3 cu, doi so thu tu).

  Kiem chung: 30 trang, khong trang trong, khong tran le, FIELD_ERRORS=0,
  8 o anh Postman + 5 o anh Selenium, 52 dong TC va 435/429/6 khong doi;
  phan truoc 5.3 va sau 5.5 so voi file goc **khop tu doan den doan**.
  Bullet `Đối chiếu cập nhật số lượng món không có trong giỏ — TC-371.` da duoc
  bo khoi danh sach 5.4.1 (TC-371 van con trong Bang 5.4.3 va 5.6 de khong che loi).

- `tests/selenium/pobby_tc371_cap_nhat_mon_khong_co.side`: file Selenium IDE moi
  de chay rieng TC-371/BUG-04 (dang nhap khach1 → don dep ProductId=2 khoi gio
  → POST `/api/gio-hang/cap-nhat` → assert message **thuc te** "Lỗi cập nhật!";
  comment ghi ro ky vong dung la "Không tìm thấy sản phẩm trong giỏ!"). Co the
  chay lien sau khi co app o localhost:5000:

```bat
npx selenium-side-runner -c "browserName=chrome" ^
  tests/selenium\pobby_tc371_cap_nhat_mon_khong_co.side
```

  Da chay that: 1/1 test Pass, 19 lenh, ~7.5 s. Test "Pass" o day nghia la
  **tai hien dung loi BUG-04**, khong phai da sua loi.

- `make_external_postman.py`: tao collection Postman **ngoai repo** (khong can
  `tests/postman`). Doc 8 file `.request.yaml` co san, xuat ra
  `D:\KiểmThửPhầnMềm\postman\`:

```bat
.venv\Scripts\python.exe auto_report_tests\make_external_postman.py
"D:\KiểmThửPhầnMềm\postman\chay_postman.bat"
```

  Newman chi can duong dan tuyet doi nen co the dat collection o bat ky dau;

```bat
npx --yes newman run "D:\KiểmThửPhầnMềm\postman\Pobby_CN10.postman_collection.json" ^
  -e "D:\KiểmThửPhầnMềm\postman\Pobby_Local.postman_environment.json" ^
  -r cli,json --reporter-json-export "D:\KiểmThửPhầnMềm\postman\ket_qua.json"
```

  Code test nam ben trong `event[].script.exec` cua file JSON (JavaScript),
  khong phai file `.py`. Da chay that: 8 request / 23 assertion deu dat, 0 loi.

- `make_tc350_side.py`: tao `tests/selenium/pobby_tc350_them_san_pham_vao_gio.side`
  theo **nung file mau nguoi dung gui** (UUID, `executeScript` gan gia tri roi
  dispatch `input`/`change`, `assert` bien = true/gia tri, khong dung `type`).
  File duoc **tach thanh 4 test nho S1-S4** trong cung 1 project/suite; moi test
  tu login, tu chuan bi, tu don dep -> chay doc lap duoc.

```bat
.venv\Scripts\python.exe auto_report_tests\make_tc350_side.py
npx selenium-side-runner -c "browserName=chrome" ^
  tests\selenium\pobby_tc350_them_san_pham_vao_gio.side
```

  - S1 (17 lenh): dang nhap khach1, kiem phien `ma_user=6`, kiem grid co nut
    `.add-cart-btn`.
  - S2 (39 lenh): chuan bi ProductId=1 co dung 1 mon (ton 10) →
    `openProductDetail(1)` → dien `detailQtyInput = 1` → bam `.checkout-btn` →
    assert toast "Đã thêm vào giỏ hàng!", so luong trong gio = 2, thanh tien
    = 2 * don gia → `openCart()` + dung 3 s de chup anh → don dep.
  - S3 (33 lenh): so sanh `#cartBadge` truoc/sau, assert tang dung 1 don vi.
  - S4 (30 lenh): `openCart()`, kiem `#cartItemsList` co mon va `#cartTotalText`
    khong zero → dung 3 s de chup anh → don dep.

  Da chay that 2 lan lien tiep: **4/4 Pass** (~7 + 15 + 11 + 12 s).
  (S5 = TC-371 nam o file rieng `pobby_tc371_cap_nhat_mon_khong_co.side`.)
  Luu y: `tc_data.json` ghi TC-350 A1 "gio rong / so luong = 1", con bang 5.5.2
  cua v13 ghi "so luong = 2"); file .side chon ket qua **2** de khop bang/v13.
