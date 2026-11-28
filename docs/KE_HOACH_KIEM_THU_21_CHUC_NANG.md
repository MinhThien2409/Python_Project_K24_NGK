# KẾ HOẠCH KIỂM THỬ HỘP ĐEN — PHỦ 21/21 CHỨC NĂNG

**Nguồn đối chiếu:** thư mục `C:\Users\ADMIN\Downloads\Test_Da_Lam` (3 tài liệu) + `docs/DANH_MUC_CHUC_NANG_VA_KIEM_THU.md` (21 chức năng CN-01…CN-21).
**Mục tiêu:**

1. **Toàn bộ chức năng đều được test:** 21/21 chức năng có thiết kế test hộp đen.
2. **Mỗi chức năng dùng đúng 1 kỹ thuật chính** (không dàn trải nhiều kỹ thuật cho cùng một chức năng).
3. **Tất cả kỹ thuật đều được dùng:** 7/7 kỹ thuật, mỗi kỹ thuật phụ trách đúng 3 chức năng.

**Bộ kỹ thuật chuẩn (7 kỹ thuật):**

| Mã | Kỹ thuật | Ghi chú |
|---|---|---|
| **EP** | Phân vùng tương đương | Chia miền hợp lệ / không hợp lệ |
| **BVA** | Phân tích giá trị biên | On / Off / In / Out quanh biên |
| **DA** | Phân tích miền | Biến, miền, biên mở/đóng, biên chéo |
| **DT** | Bảng quyết định | Tổ hợp điều kiện → hành động |
| **CE** | Đồ thị nhân – quả | Nhân (cause) → Quả (effect) |
| **PW** | Kỹ thuật cặp đôi | Ma trận trực giao / pairwise |
| **ST** | Sơ đồ chuyển trạng thái | Trạng thái, sự kiện, phủ trạng thái/sự kiện/đường |

> Ghi chú: bộ test tự động trong repo (`tests/ui`) còn dùng thêm use case, ma trận quyền, đoán lỗi, checklist UI. Bảy kỹ thuật trên là bộ chuẩn của tài liệu hộp đen; các kỹ thuật bổ sung được nêu ở mục 5.

---

## 1. HIỆN TRẠNG TÀI LIỆU TRONG `Test_Da_Lam`

### 1.1. Tổng hợp 3 file

| File | Nội dung | Kỹ thuật | Số TC | Chức năng liên quan |
|---|---|---|---|---|
| `Blackbox_test.pdf` (92 trang) | 12 chức năng, mỗi chức năng có mô tả TRD, phân lớp tương đương, phân tích biên | **EP + BVA** | **332** | FR-29, FR-19, FR-14, FR-17, FR-24, FR-26, FR-27, FR-28, FR-37, FR-39, FR-34, FR-36 |
| `Backbox_test_3_4_sua.docx` (442 dòng) | FR-37 Nhập hàng; FR-26/27 Tạo – cập nhật sản phẩm | **DA + DT** | **60** | FR-37, FR-26, FR-27 |
| `Blackbox_test_5_6_7 (1).pdf` (24 trang) | Đổi mật khẩu (nhân – quả); Lọc sản phẩm (cặp đôi); Quản lý đơn hàng (chuyển trạng thái) | **CE + PW + ST** | **86** | Đổi MK, Lọc SP, Quản lý đơn |
| **Tổng** | | **7 kỹ thuật** | **478** | **15 chức năng** |

### 1.2. Chi tiết theo chức năng

| FR / Chức năng trong tài liệu | File | Kỹ thuật | Số TC |
|---|---|---|---|
| FR-29 Thêm sản phẩm vào giỏ hàng | `Blackbox_test.pdf` | EP + BVA | 29 |
| FR-19 Cập nhật trang shop | `Blackbox_test.pdf` | EP + BVA | 29 |
| FR-14 Đăng ký gian hàng | `Blackbox_test.pdf` | EP + BVA | 35 |
| FR-17 Từ chối yêu cầu Seller | `Blackbox_test.pdf` | EP | 10 |
| FR-24 Tìm kiếm sản phẩm theo khoảng giá | `Blackbox_test.pdf` | EP + BVA | 29 |
| FR-26 Tạo sản phẩm | `Blackbox_test.pdf` + docx | EP + BVA + DA + DT | 35 + 31 (dùng chung với FR-27) |
| FR-27 Cập nhật sản phẩm | `Blackbox_test.pdf` + docx | EP + BVA + DA + DT | 28 + 31 (dùng chung với FR-26) |
| FR-28 Ẩn/hiện sản phẩm | `Blackbox_test.pdf` | EP | 12 |
| FR-37 Nhập hàng | `Blackbox_test.pdf` + docx | EP + BVA + DA + DT | 35 + 29 |
| FR-39 Cập nhật giá bán | `Blackbox_test.pdf` | EP + BVA | 33 |
| FR-34 Đặt hàng | `Blackbox_test.pdf` | EP + BVA | 50 |
| FR-36 Xem hóa đơn / chi tiết đơn | `Blackbox_test.pdf` | EP | 7 |
| Đổi mật khẩu | `Blackbox_test_5_6_7.pdf` | CE | 6 |
| Lọc sản phẩm | `Blackbox_test_5_6_7.pdf` | PW | 64 |
| Quản lý đơn hàng | `Blackbox_test_5_6_7.pdf` | ST | 16 |

---

## 2. MA TRẬN PHỦ 21 CHỨC NĂNG

Ký hiệu: **✅ đã có** (đủ chức năng con, có kỹ thuật) · **◐ một phần** (có một số chức năng con) · **❌ chưa có**.

| CN | Chức năng | Hiện có | Mức | Tài liệu / TC hiện có | Cần bổ sung |
|---|---|---|---|---|---|
| CN-01 | Trang chủ & khởi động | Không | ❌ | — | Thiết kế mới (ST) |
| CN-02 | Đăng ký khách hàng | Không | ❌ | — | Thiết kế mới (EP) |
| CN-03 | Đăng nhập / phiên / đăng xuất | Không | ❌ | — | Thiết kế mới (DT) |
| CN-04 | Hồ sơ & đổi mật khẩu | Đổi MK | ◐ | CE, 6 TC | Bổ sung hồ sơ (CE) |
| CN-05 | Phân quyền theo vai trò | Không | ❌ | — | Thiết kế mới (DT) |
| CN-06 | Khóa/mở khóa & cấp lại MK | Không | ❌ | — | Thiết kế mới (CE) |
| CN-07 | Quản lý tài khoản Quản lý | Không | ❌ | — | Thiết kế mới (PW) |
| CN-08 | Đăng ký & duyệt Seller | Đăng ký, từ chối | ◐ | FR-14 (35), FR-17 (10) | Bổ sung duyệt (CE) |
| CN-09 | Trang shop Seller | Đủ | ✅ | FR-19 (29) | — |
| CN-10 | Danh mục sản phẩm | Không | ❌ | — | Thiết kế mới (EP) |
| CN-11 | Tìm kiếm / lọc / chi tiết SP | Đủ | ✅ | FR-24 (29) + Lọc (64) | — |
| CN-12 | Seller quản lý sản phẩm | Đủ | ✅ | FR-26 (35), FR-27 (28), FR-28 (12) + docx 31 (dùng chung) | — |
| CN-13 | Nhập hàng / tồn kho | Đủ | ✅ | FR-37 (64) | — |
| CN-14 | Đổi giá / khuyến mãi | Đủ | ✅ | FR-39 (33) | — |
| CN-15 | Giỏ hàng | Chỉ thêm vào giỏ | ◐ | FR-29 (29) | Bổ sung xem/sửa/xóa (PW) |
| CN-16 | Đặt hàng / checkout | Đủ | ✅ | FR-34 (50) | — |
| CN-17 | Lịch sử đơn / hóa đơn | Hóa đơn | ◐ | FR-36 (7) | Bổ sung lịch sử + xác nhận (EP) |
| CN-18 | Hủy đơn & thông báo | Hủy đơn (trong ST) | ◐ | ST (16) | Bổ sung thông báo (ST) |
| CN-19 | Seller xem đơn & trạng thái | Đủ | ✅ | ST (16) | — |
| CN-20 | Thống kê Seller | Không | ❌ | — | Thiết kế mới (DA) |
| CN-21 | Job nền & hạ tầng DB | Job hủy Bank (trong ST) | ◐ | ST (TC1, TC6, TC10, TC12) | Bổ sung DB (DA) |

**Kết luận hiện trạng:** 7 chức năng đủ, 6 chức năng một phần, 8 chức năng chưa có → **15/21 chức năng đã chạm tới, còn 6 chức năng chưa có test và 6 chức năng cần bổ sung.**

---

## 3. PHÂN CÔNG KỸ THUẬT (1 kỹ thuật / chức năng — đủ 7 kỹ thuật)

| CN | Chức năng | Kỹ thuật chính | Lý do chọn | Trạng thái | Hành động |
|---|---|---|---|---|---|
| CN-01 | Trang chủ & khởi động | **ST** | Vòng đời phiên: chưa đăng nhập → đăng nhập → bị khóa → đăng xuất | ❌ | Viết mới 10 TC |
| CN-02 | Đăng ký khách hàng | **EP** | Nhiều trường độc lập, chia hợp lệ/không hợp lệ | ❌ | Viết mới 12 TC |
| CN-03 | Đăng nhập / phiên | **DT** | Tổ hợp username × mật khẩu × trạng thái × vai trò | ❌ | Viết mới 6 TC |
| CN-04 | Hồ sơ & đổi MK | **CE** | Nhiều nguyên nhân cùng tác động tới kết quả đổi MK/hồ sơ | ◐ | Thêm 5 TC hồ sơ |
| CN-05 | Phân quyền | **DT** | Ma trận vai trò × nhóm endpoint là bảng quyết định | ❌ | Viết mới 12 TC |
| CN-06 | Khóa/mở & cấp lại MK | **CE** | Điều kiện cấp bậc/đối tượng → thông báo tương ứng | ❌ | Viết mới 10 TC |
| CN-07 | Quản lý tài khoản Quản lý | **PW** | Tổ hợp actor × hành động × đối tượng × payload | ❌ | Viết mới 9 TC |
| CN-08 | Đăng ký & duyệt Seller | **CE** | Hồ sơ thiếu/CMND sai/đang chờ/đã Seller → quả | ◐ | Thêm 6 TC duyệt |
| CN-09 | Trang shop | **BVA** | Biên độ dài tên/giới thiệu/thâm niên | ✅ | Giữ FR-19 |
| CN-10 | Danh mục | **EP** | Tên/phí sàn/xóa danh mục chia miền rõ ràng | ❌ | Viết mới 8 TC |
| CN-11 | Tìm kiếm / lọc | **PW** | 5 tiêu chí lọc tổ hợp → dùng cặp đôi | ✅ | Giữ Lọc SP |
| CN-12 | Seller quản lý SP | **DT** | 6 điều kiện validate → bảng quyết định | ✅ | Giữ docx |
| CN-13 | Nhập hàng | **DA** | Biến số lượng/giá/tồn, biên mở/đóng/ngầm | ✅ | Giữ docx |
| CN-14 | Đổi giá | **BVA** | Biên giá 0, giá gốc = giá bán, 0%/100% | ✅ | Giữ FR-39 |
| CN-15 | Giỏ hàng | **PW** | Tổ hợp hành động × chủ sở hữu × tồn kho | ◐ | Thêm 8 TC |
| CN-16 | Đặt hàng | **BVA** | Biên số lượng/tồn, phí ship, hạn 30 phút | ✅ | Giữ FR-34 |
| CN-17 | Lịch sử & hóa đơn | **EP** | Chủ sở hữu/tồn tại/trạng thái đơn | ◐ | Thêm 6 TC |
| CN-18 | Hủy đơn & thông báo | **ST** | Vòng đời đơn + trạng thái đã đọc của thông báo | ◐ | Thêm 6 TC |
| CN-19 | Seller xử lý đơn | **ST** | Ma trận trạng thái đơn đã có | ✅ | Giữ ST |
| CN-20 | Thống kê | **DA** | Miền doanh thu theo trạng thái/tháng/năm/shop | ❌ | Viết mới 8 TC |
| CN-21 | Job nền & DB | **DA** | Miền thời gian 30 phút, trạng thái, phương thức, kiểu dữ liệu DB | ◐ | Thêm 8 TC |

### 3.1. Cân bằng kỹ thuật

| Kỹ thuật | Các chức năng phụ trách | Số chức năng |
|---|---|---|
| EP | CN-02, CN-10, CN-17 | 3 |
| BVA | CN-09, CN-14, CN-16 | 3 |
| DA | CN-13, CN-20, CN-21 | 3 |
| DT | CN-03, CN-05, CN-12 | 3 |
| CE | CN-04, CN-06, CN-08 | 3 |
| PW | CN-07, CN-11, CN-15 | 3 |
| ST | CN-01, CN-18, CN-19 | 3 |
| **Tổng** | | **21** |

→ **21/21 chức năng có kỹ thuật** và **7/7 kỹ thuật đều được dùng**, không kỹ thuật nào bị bỏ trống.

---

## 4. THIẾT KẾ TEST BỔ SUNG

> Mã TC đề xuất: `TC-CNxx-yy`. Cột "Kỳ vọng" lấy theo hành vi thực tế trong `BUS`/`route` (xem `docs/DANH_MUC_CHUC_NANG_VA_KIEM_THU.md` mục 4).

### 4.1. CN-01 — Trang chủ & khởi động (ST)

**Trạng thái:** S0 chưa đăng nhập · S1 đã đăng nhập · S2 bị khóa · S3 đã đăng xuất.
**Sự kiện:** E0 mở trang · E1 đăng nhập · E2 refresh · E3 bị khóa · E4 đăng xuất · E5 mở URL bảo vệ.

| Mã TC | Trạng thái → Sự kiện | Điều kiện | Kỳ vọng | Trạng thái cuối |
|---|---|---|---|---|
| TC-CN01-01 | S0 → E0 | Mở `GET /` | HTTP 200, giao diện khách, chỉ nút Đăng nhập/Đăng ký | S0 |
| TC-CN01-02 | S0 → E1 | Customer hợp lệ | Menu khách hàng, giỏ, lịch sử đơn | S1 |
| TC-CN01-03 | S1 → E2 | F5 trang | Khôi phục phiên, không nháy menu khách | S1 |
| TC-CN01-04 | S0 → E1 | Seller hợp lệ | Menu Seller 5 tab: Tổng quan, Sản phẩm, Đơn hàng, Nhập hàng, Giá | S1 |
| TC-CN01-05 | S0 → E1 | Quản lý hợp lệ | Menu users, duyệt Seller, danh mục | S1 |
| TC-CN01-06 | S0 → E1 | Admin hợp lệ | Menu tài khoản Quản lý + users | S1 |
| TC-CN01-07 | S1 → E3 | Admin khóa tài khoản đang đăng nhập | Request kế tiếp trả 403, UI về trạng thái khóa | S2 |
| TC-CN01-08 | S1 → E4 | Bấm đăng xuất | Về giao diện khách; API bảo vệ trả 403 | S3 |
| TC-CN01-09 | S0 → E5 | Mở trực tiếp URL `/api/users` | 403, không render dashboard | S0 |
| TC-CN01-10 | S2 → E1 | Tài khoản bị khóa đăng nhập lại | Bị chặn, "Tài khoản của bạn đã bị khóa!" | S2 |

### 4.2. CN-02 — Đăng ký khách hàng (EP)

| Mã TC | Lớp tương đương | Đầu vào | Kỳ vọng |
|---|---|---|---|
| TC-CN02-01 | Hợp lệ | Đủ 4 trường, MK 6 ký tự, SĐT `0123456789` | Tạo tài khoản Customer, đăng nhập được |
| TC-CN02-02 | Thiếu tên | Bỏ `ten_user` | "Vui lòng điền đầy đủ thông tin!" |
| TC-CN02-03 | Thiếu SĐT | Bỏ `sdt` | Cùng thông báo |
| TC-CN02-04 | Thiếu username | Bỏ `tendangnhap` | Cùng thông báo |
| TC-CN02-05 | Thiếu mật khẩu | Bỏ `mat_khau` | Cùng thông báo |
| TC-CN02-06 | MK quá ngắn | MK 5 ký tự | "Mật khẩu phải có ít nhất 6 ký tự!" |
| TC-CN02-07 | SĐT sai độ dài | 9 số / 11 số | "Số điện thoại không hợp lệ!" |
| TC-CN02-08 | SĐT sai định dạng | Chứa chữ, không bắt đầu bằng 0 | "Số điện thoại không hợp lệ!" |
| TC-CN02-09 | Username trùng | Dùng username đã tồn tại | "Tên đăng nhập '…' đã có người sử dụng!" |
| TC-CN02-10 | Tên toàn khoảng trắng | `"   "` | Bị trim → coi như rỗng, từ chối |
| TC-CN02-11 | Sai kiểu dữ liệu | `mat_khau` là số | Không 500, trả lỗi hợp lệ |
| TC-CN02-12 | Chuỗi nguy hiểm | Username `' OR 1=1 --` | Lưu literal, không lỗi SQL |

### 4.3. CN-03 — Đăng nhập / phiên / đăng xuất (DT)

**Điều kiện:** U = username tồn tại · P = mật khẩu đúng · A = tài khoản active · R = vai trò hợp lệ.

| Mã TC | U | P | A | R | Kỳ vọng |
|---|---|---|---|---|---|
| TC-CN03-01 | Y | Y | Y | Y | Đăng nhập thành công, `status=True` |
| TC-CN03-02 | Y | N | — | — | "Tên đăng nhập hoặc mật khẩu không chính xác!" |
| TC-CN03-03 | N | — | — | — | Cùng thông báo, không lộ username tồn tại |
| TC-CN03-04 | Y | Y | N | Y | "Tài khoản của bạn đã bị khóa!" |
| TC-CN03-05 | Y | Y | Y | N | "Dữ liệu vai trò không hợp lệ!" |
| TC-CN03-06 | — | — | — | — | Thiếu body/JSON sai → 400, không 500 |

### 4.4. CN-04 — Hồ sơ & đổi mật khẩu (CE) — bổ sung phần hồ sơ

| Mã TC | Nguyên nhân | Quả mong đợi |
|---|---|---|
| TC-CN04-01 | Tên hợp lệ, SĐT hợp lệ, địa chỉ hợp lệ | Lưu thành công, dữ liệu đã trim |
| TC-CN04-02 | Tên rỗng / toàn khoảng trắng | "Tên người dùng không được để trống!" |
| TC-CN04-03 | SĐT sai định dạng | "Số điện thoại không hợp lệ!" |
| TC-CN04-04 | Tên 101 ký tự | Từ chối do vượt 100 |
| TC-CN04-05 | Địa chỉ 256 ký tự | Từ chối do vượt 255 |
| TC-CN04-06 | Gửi `ma_user` của người khác | 403 "Không thể thao tác trên tài khoản khác!" |

### 4.5. CN-05 — Phân quyền (DT)

| Mã TC | Actor | Endpoint | Kỳ vọng |
|---|---|---|---|
| TC-CN05-01 | Khách | `GET /api/users` | 403 |
| TC-CN05-02 | Customer | `GET /api/users` | 403 |
| TC-CN05-03 | Seller | `GET /api/users` | 403 |
| TC-CN05-04 | Quản lý | `GET /api/users` | 200 |
| TC-CN05-05 | Admin | `GET /api/users` | 200 |
| TC-CN05-06 | Quản lý | `POST/PUT/DELETE /api/quan-ly` | 403 |
| TC-CN05-07 | Admin | `POST/PUT/DELETE /api/quan-ly` | 200 |
| TC-CN05-08 | Admin | `POST /api/categories` | 403 (chỉ Quản lý) |
| TC-CN05-09 | Quản lý | `POST /api/categories` | 200 |
| TC-CN05-10 | Customer | API Seller | 403 |
| TC-CN05-11 | Tài khoản bị khóa | Bất kỳ API nghiệp vụ | 403 |
| TC-CN05-12 | Seller gửi `Role=Admin` trong body | API Seller | Vẫn là Seller, không nâng quyền |

### 4.6. CN-06 — Khóa/mở khóa & cấp lại mật khẩu (CE)

| Mã TC | Nguyên nhân | Quả mong đợi |
|---|---|---|
| TC-CN06-01 | Quản lý khóa Customer | Thành công, user không đăng nhập được |
| TC-CN06-02 | Quản lý mở khóa Customer | Thành công, đăng nhập lại được |
| TC-CN06-03 | Quản lý khóa Seller | Thành công + hủy đơn chưa giao |
| TC-CN06-04 | Quản lý khóa Quản lý khác | Từ chối |
| TC-CN06-05 | Admin khóa Quản lý | Thành công |
| TC-CN06-06 | Admin khóa Admin | Từ chối |
| TC-CN06-07 | Khóa Quản lý cuối cùng | Từ chối |
| TC-CN06-08 | Tự khóa chính mình | Từ chối |
| TC-CN06-09 | `status = "xxx"` | "Trạng thái không hợp lệ!" |
| TC-CN06-10 | Quản lý reset MK Seller / Admin reset MK Quản lý | Thành công; Admin reset Admin bị từ chối |

### 4.7. CN-07 — Quản lý tài khoản Quản lý (PW)

**Biến:** actor (Admin / khác) · hành động (tạo / sửa / xóa / xem) · đối tượng (Quản lý / Admin) · payload vai trò (mặc định / Admin).

| Mã TC | Actor | Hành động | Đối tượng | Payload | Kỳ vọng |
|---|---|---|---|---|---|
| TC-CN07-01 | Admin | Tạo | — | Quản lý | Thành công |
| TC-CN07-02 | Admin | Tạo | — | `vai_tro=Admin` | "Không thể tạo thêm tài khoản Admin!" |
| TC-CN07-03 | Admin | Tạo | — | Trùng username | Từ chối |
| TC-CN07-04 | Admin | Sửa | Quản lý | Hợp lệ | Thành công |
| TC-CN07-05 | Admin | Sửa | Admin | — | "Không thể sửa tài khoản Admin…" |
| TC-CN07-06 | Admin | Xóa | Admin | — | "Không thể xóa tài khoản Admin!" |
| TC-CN07-07 | Admin | Xóa | Quản lý | — | Thành công, không đăng nhập lại được |
| TC-CN07-08 | Quản lý | Tạo/Sửa/Xóa | — | — | 403 |
| TC-CN07-09 | Admin | Xem danh sách | — | — | Chỉ Quản lý, không trả mật khẩu |

### 4.8. CN-08 — Đăng ký & duyệt Seller (CE) — bổ sung phần duyệt

| Mã TC | Nguyên nhân | Quả mong đợi |
|---|---|---|
| TC-CN08-01 | Yêu cầu tồn tại + đang chờ + user chưa có store | Duyệt thành công, user thành Seller |
| TC-CN08-02 | Yêu cầu không tồn tại | "Không tìm thấy yêu cầu!" |
| TC-CN08-03 | Yêu cầu đã xử lý | "Yêu cầu đã được xử lý trước đó!" |
| TC-CN08-04 | User đã có store | "Tài khoản này đã có gian hàng…" |
| TC-CN08-05 | Từ chối không lý do / lý do khoảng trắng | "Vui lòng nhập lý do từ chối!" |
| TC-CN08-06 | 2 phiên cùng duyệt 1 yêu cầu | Chỉ 1 thành công, yêu cầu còn lại `da_xu_ly` |

### 4.9. CN-10 — Danh mục (EP)

| Mã TC | Lớp | Đầu vào | Kỳ vọng |
|---|---|---|---|
| TC-CN10-01 | Hợp lệ | Tên mới, phí sàn 10 | Tạo thành công |
| TC-CN10-02 | Tên rỗng | `""` | "Tên danh mục không được để trống!" |
| TC-CN10-03 | Tên quá dài | 101 ký tự | Từ chối |
| TC-CN10-04 | Tên trùng | Tên đã tồn tại | "Danh mục '…' đã tồn tại!" |
| TC-CN10-05 | Phí sàn ngoài miền | −1 / 51 | "Phí sàn không hợp lệ!" |
| TC-CN10-06 | Phí sàn sai kiểu | `"abc"`, `NaN`, `Infinity` | "Phí sàn không hợp lệ!" |
| TC-CN10-07 | Xóa danh mục rỗng | Không còn sản phẩm | Thành công |
| TC-CN10-08 | Xóa danh mục còn SP / không tồn tại | — | "Danh mục đang có sản phẩm…" / "Không tìm thấy danh mục!" |

### 4.10. CN-15 — Giỏ hàng (PW) — bổ sung xem/sửa/xóa

**Biến:** hành động (xem / sửa / xóa 1 / xóa tất cả) · chủ sở hữu (mình / người khác) · số lượng (hợp lệ / bằng tồn / vượt tồn / 0) · món (tồn tại / không tồn tại).

| Mã TC | Hành động | Chủ sở hữu | Số lượng | Món | Kỳ vọng |
|---|---|---|---|---|---|
| TC-CN15-01 | Xem | Mình | — | Có dữ liệu | Trả đúng danh sách, giá DB |
| TC-CN15-02 | Xem | Người khác | — | — | 403 |
| TC-CN15-03 | Sửa | Mình | Bằng tồn | Tồn tại | Thành công |
| TC-CN15-04 | Sửa | Mình | Tồn + 1 | Tồn tại | "Số lượng vượt tồn kho…" |
| TC-CN15-05 | Sửa | Mình | 0 | Tồn tại | Xóa món khỏi giỏ |
| TC-CN15-06 | Sửa | Mình | Hợp lệ | Không tồn tại | "Không tìm thấy sản phẩm trong giỏ!" |
| TC-CN15-07 | Xóa 1 | Mình | — | Tồn tại | Thành công |
| TC-CN15-08 | Xóa tất cả | Mình | — | Giỏ có dữ liệu | Giỏ rỗng |

### 4.11. CN-17 — Lịch sử đơn / hóa đơn (EP) — bổ sung lịch sử & xác nhận

| Mã TC | Lớp | Đầu vào | Kỳ vọng |
|---|---|---|---|
| TC-CN17-01 | Chủ sở hữu | Xem lịch sử của mình | Chỉ đơn của mình, mới nhất trước |
| TC-CN17-02 | Không sở hữu | Xem lịch sử user khác | 403 |
| TC-CN17-03 | Không có dữ liệu | User chưa có đơn | Mảng rỗng |
| TC-CN17-04 | Hóa đơn của mình | Đơn tồn tại | Đúng items và tổng tiền |
| TC-CN17-05 | Hóa đơn người khác / không tồn tại | — | 403 / "Không tìm thấy đơn hàng!" |
| TC-CN17-06 | Xác nhận đã nhận | Đơn Shipping | → Completed |
| TC-CN17-07 | Xác nhận sai trạng thái | Pending / Completed | "chưa được giao" / từ chối |

### 4.12. CN-18 — Hủy đơn & thông báo (ST)

**Trạng thái thông báo:** N0 chưa có · N1 chưa đọc · N2 đã đọc.

| Mã TC | Trạng thái → Sự kiện | Kỳ vọng | Trạng thái cuối |
|---|---|---|---|
| TC-CN18-01 | N0 → Đơn đổi trạng thái | Sinh thông báo mới | N1 |
| TC-CN18-02 | N1 → Đánh dấu 1 thông báo | Chỉ thông báo đó đã đọc | N2 |
| TC-CN18-03 | N1 → Đánh dấu tất cả | Tất cả đã đọc, badge = 0 | N2 |
| TC-CN18-04 | N1 → Đọc thông báo người khác | Không lộ dữ liệu | N1 |
| TC-CN18-05 | Đơn Pending → Khách hủy | Cancelled + thông báo | — |
| TC-CN18-06 | Đơn Confirmed → Khách hủy | Bị từ chối, không sinh thông báo hủy | — |

### 4.13. CN-20 — Thống kê Seller (DA)

**Biến:** trạng thái đơn (Completed / khác) · tháng (1–12) · năm (hiện tại / khác / không có dữ liệu) · shop (mình / khác) · items (thuộc shop / shop khác).

| Mã TC | Miền kiểm thử | Kỳ vọng |
|---|---|---|
| TC-CN20-01 | Shop có đơn Completed | Doanh thu, tổng đơn, top SP đúng |
| TC-CN20-02 | Shop mới, không dữ liệu | Các số = 0, mảng rỗng |
| TC-CN20-03 | Seller A xem shop B | Không lộ dữ liệu |
| TC-CN20-04 | Doanh thu 12 tháng | Luôn đủ 12 phần tử |
| TC-CN20-05 | Không truyền `year` | Dùng năm hiện tại |
| TC-CN20-06 | `year="abc"` | HTTP 400 "Năm không hợp lệ!" |
| TC-CN20-07 | Đơn Cancelled / Pending / Shipping | Không tính vào doanh thu |
| TC-CN20-08 | Đơn gộp 2 shop | Chỉ tính items thuộc shop mình |

### 4.14. CN-21 — Job nền & hạ tầng DB (DA)

**Biến:** phương thức (Bank / COD) · tuổi đơn (< 30 / ≥ 30 phút) · trạng thái (Pending / Paid / Shipping) · shop (hoạt động / bị khóa) · kiểu dữ liệu DB.

| Mã TC | Miền kiểm thử | Kỳ vọng |
|---|---|---|
| TC-CN21-01 | Bank Pending quá 30 phút | Tự hủy, hoàn kho, báo khách |
| TC-CN21-02 | Bank Pending chưa quá 30 phút | Không hủy |
| TC-CN21-03 | COD Pending quá 30 phút | Không hủy |
| TC-CN21-04 | Bank đã Paid/Shipping | Không tự hủy |
| TC-CN21-05 | Khóa Seller có đơn chưa giao | Hủy Pending/Paid/Confirmed/Shipping + báo khách |
| TC-CN21-06 | Job ném exception | Thread bắt exception, không chết |
| TC-CN21-07 | `DBconnection.execute` với `?` | Chuyển `%s`, tham số giữ nguyên |
| TC-CN21-08 | SQL lỗi | Rollback, không treo connection |

---

## 5. KIỂM TRA RÀNG BUỘC

### 5.1. Toàn bộ chức năng đều được test

| Chỉ tiêu | Kết quả |
|---|---|
| Số chức năng trong danh mục | 21 |
| Số chức năng có kỹ thuật + test | **21** |
| Số chức năng chưa có test sau kế hoạch | **0** |
| Số chức năng đã đủ, không cần bổ sung | 7 (CN-09, 11, 12, 13, 14, 16, 19) |
| Số chức năng cần bổ sung | 6 (CN-04, 08, 15, 17, 18, 21) |
| Số chức năng viết mới | 8 (CN-01, 02, 03, 05, 06, 07, 10, 20) |

### 5.2. Tất cả kỹ thuật đều được dùng

| Kỹ thuật | Số chức năng | Đã có tài liệu | Cần viết mới |
|---|---|---|---|
| EP | 3 | CN-17 (một phần) | CN-02, CN-10 |
| BVA | 3 | CN-09, CN-14, CN-16 | 0 |
| DA | 3 | CN-13, CN-21 (một phần) | CN-20 |
| DT | 3 | CN-12 | CN-03, CN-05 |
| CE | 3 | CN-04, CN-08 (một phần) | CN-06 |
| PW | 3 | CN-11, CN-15 (một phần) | CN-07 |
| ST | 3 | CN-18 (một phần), CN-19 | CN-01 |
| **Tổng** | **21** | **13 chức năng** | **8 chức năng** |

### 5.3. Số test case cần bổ sung

| Nhóm | Số TC |
|---|---|
| Viết mới hoàn toàn | 10 + 12 + 6 + 12 + 10 + 9 + 8 + 8 = **75** |
| Bổ sung vào tài liệu đã có | 6 + 6 + 8 + 7 + 6 + 8 = **41** |
| **Tổng bổ sung** | **116** |

> Sau khi bổ sung: 478 TC hiện có + 116 TC mới = **594 TC**, phủ 21/21 chức năng.

---

## 6. THỨ TỰ THỰC HIỆN

| Bước | Việc làm | Đầu ra |
|---|---|---|
| 1 | Chốt 7 kỹ thuật và phân công 3 chức năng/kỹ thuật (mục 3) | Bảng phân công đã duyệt |
| 2 | Viết test case cho 8 chức năng chưa có (CN-01, 02, 03, 05, 06, 07, 10, 20) | 75 TC |
| 3 | Bổ sung 6 chức năng một phần (CN-04, 08, 15, 17, 18, 21) | 40 TC |
| 4 | Đối chiếu chéo: mỗi CN có ≥ 1 TC, mỗi kỹ thuật có ≥ 3 CN | Bảng kiểm 5.1–5.2 |
| 5 | Gộp vào bộ test tự động: UI cho luồng người dùng, integration cho API, unit cho BUS/DAO | `tests/ui`, `tests/integration`, `tests/unit` |
| 6 | Chạy hồi quy và cập nhật trạng thái Pass/Fail | Báo cáo kết quả |

**Tiêu chí hoàn thành (Definition of Done):**

- [ ] 21/21 chức năng có ít nhất 1 test case.
- [ ] 7/7 kỹ thuật xuất hiện trong tài liệu.
- [ ] Mỗi chức năng chỉ gắn 1 kỹ thuật chính.
- [ ] Không còn chức năng ở trạng thái ❌.
- [ ] Tổng TC ≥ 594 và có ánh xạ TC → CN → kỹ thuật.
