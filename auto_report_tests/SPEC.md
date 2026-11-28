# Đặc tả viết test cho báo cáo (đọc kỹ trước khi viết)

## Việc cần làm
Đọc `tc_data.json`, sinh test cho **mọi TC có `co_ket_qua_excel == false`**
(trừ CN-02 đã có sẵn trong `test_cn02_dang_ky.py`).

## Quy ước BẮT BUỘC
- Mỗi TC = **một hàm test** tên `test_tcNNN_mo_ta` (NNN đúng 3 chữ số).
  Không gộp nhiều TC vào một hàm. Không dùng parametrize cho nhiều TC.
- Mỗi file chỉ phụ trách các CN được giao, tên `test_cnXX_<ten_file>.py`.
- Fixtures có sẵn (trong `conftest.py`):
  - `client` — Flask `test_client`, tự động dùng DB `pobbydb_auto`.
  - `login(username, password='123456')` — đăng nhập, trả response.
  - `chk.http(resp, code)`, `chk.status(resp, True|False)`,
    `chk.msg(resp, 'chuoi can co')`, `chk.has(resp, 'chuoi can co')`.
    Các hàm này **tự ghi actual result** qua `record_property`.
  - `actual('mo ta dieu quan sat duoc')` — ghi thêm số liệu. Gọi TRƯỚC assert.
- Dùng `actual(...)` cho mọi thông tin quan sát được (kể cả khi test Fail).
- Không `pytest.skip`, không giả định Pass. Nếu TC chỉ kiểm tra UI mà API
  không thể assert trọn vẹn, hãy assert những tín hiệu API có được và ghi
  thêm `actual('... cần kiểm tra thêm trên UI')`.

## Dữ liệu seed (DB `pobbydb_auto` = snapshot của `pobbydb`)
| User | Password | Role | id |
|---|---|---|---|
| admin | 123456 | Admin | 1 |
| quanly1 | 123456 | Quản lý | 2 |
| seller1 | 123456 | Seller | 3 |
| khach1 | 123456 | Customer | 6 |
| khach2, khach3, seller2, ... | 123456 | theo tên | — |

Có 49 products, 19 categories, các đơn/hóa đơn mẫu. Khi cần tạo bản ghi
mới (đăng ký, danh mục, sản phẩm...), dùng tên duy nhất bằng `uuid.uuid4()`
để test không phụ thuộc thứ tự chạy. DB test được reset trước mỗi lần chạy.

## Endpoint chính (app.py)
- Auth: `POST /api/dang-ky`, `POST /api/dang-nhap`, `GET /api/phien`,
  `POST /api/dang-xuat`
- User/profile: `GET /api/users`, `POST /api/cap-nhat-profile`,
  `POST /api/doi-mat-khau`, `POST /api/cap-lai-mat-khau`,
  `PUT /api/users/<id>/status`
- Quản lý: `GET/POST /api/quan-ly`, `PUT/DELETE /api/quan-ly/<id>`
- Seller request: `POST /api/dang-ky-gian-hang`, `GET /api/seller-requests`,
  `POST /api/duyet-seller/<id>`, `POST /api/tu-choi-seller/<id>`
- Shop: `GET/PUT /api/seller/trang-shop`, `GET /api/stores/by-user/<id>`
- Category: `GET/POST /api/categories`, `PUT/DELETE /api/categories/<id>`
- Product: `GET /api/products`, `/api/products/<id>`,
  `/api/products/store/<store_id>`, `/api/products/best-sellers`
- Seller product: `GET/POST /api/seller/san-pham`,
  `PUT /api/seller/san-pham/<id>`, `.../an-hien`,
  `POST .../nhap-hang`, `/api/seller/nhap-hang`,
  `/api/seller/san-pham/tao-va-nhap`, `/api/seller/lich-su-nhap-hang`,
  `PUT .../gia`, `GET /api/seller/san-pham/tim-kiem`
- Cart: `POST /api/gio-hang/them`, `/xoa`, `/xoa-tat-ca`, `/cap-nhat`,
  `GET /api/gio-hang/<user_id>`
- Order: `POST /api/don-hang/dat-hang`, `GET /api/don-hang/cua-toi/<uid>`,
  `GET /api/don-hang/hoa-don/<id>`, `PUT /api/don-hang/<id>/huy`,
  `PUT /api/don-hang/<id>/xac-nhan-da-nhan`
- Seller order: `GET /api/seller/don-hang`,
  `PUT /api/seller/don-hang/<id>/trang-thai`
- Stats: `GET /api/seller/thong-ke/tong-quan`,
  `GET /api/seller/thong-ke/doanh-thu-theo-thang?year=...`
- Notification: `GET /api/thong-bao/cua-toi`,
  `POST /api/thong-bao/danh-dau-da-doc`

Body là **JSON**. Phiên đăng nhập là cookie Flask. Route public: `/`,
`GET /api/categories`, `GET /api/products*`.

## Kết quả mong muốn trong tc_data.json
Thường có dạng `status=True/False; "thông báo"; ...` hoặc `HTTP 403; ...`.
Hãy bám sát thông báo đó khi assert (`chk.msg`).

## Kiểm tra sau khi viết
```bat
cd D:\Python_Project_K24_NGK-002-quan-ly-role
.venv\Scripts\python.exe -m pytest auto_report_tests\<file>.py -o addopts="" -q -s
```
Sửa直到 hết Fail. Không sửa `conftest.py`, `tc_data.json`, `sync_to_docx.py`,
`setup_test_db.py`, `chay_test.bat`, `test_cn02_dang_ky.py` hoặc file của nhóm khác.
