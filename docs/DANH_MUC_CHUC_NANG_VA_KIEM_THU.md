# DANH MỤC CHỨC NĂNG LỚN, PHƯƠNG PHÁP KIỂM THỬ & ĐẶC TẢ YÊU CẦU

**Đồ án:** Pobby Shop — K24-NGK-002-quan-ly-role
**Phạm vi:** toàn bộ `app.py`, `back_end/BUS`, `back_end/DAO`, `back_end/Model`, `templates/`, `static/js/main.js`, `tests/`
**Thứ tự ưu tiên:** **HỘP ĐEN TRƯỚC** (mục 3–6), hộp trắng sau (mục 7); đặc tả yêu cầu BRD/TRD ở mục 9.
**Số dòng:** lấy theo bản checkout hiện tại; nếu sửa code thì số dòng có thể lệch nhưng tên hàm/route không đổi.

---

## 1. Nguồn dữ liệu của báo cáo

| Nguồn | Vai trò | Đường dẫn |
|---|---|---|
| Controller | 63 route HTTP (handler), gate session/quyền, gọi BUS | `app.py` |
| Business Logic | Validate, phân quyền, nghiệp vụ, điều phối DAO | `back_end/BUS/*.py` |
| Persistence | SQL MySQL, transaction, khóa dòng | `back_end/DAO/*.py` |
| Entity | DonHang, OrderItem, SanPham, User… | `back_end/Model/*.py` |
| Hạ tầng DB | Wrapper PyMySQL, đổi `?` → `%s`, commit/rollback | `back_end/DBconnection.py` |
| Giao diện | HTML/Jinja, CSS, JS | `templates/index.html`, `static/js/main.js`, `static/css/style.css` |
| Test hộp đen UI/API | Playwright + requests + MySQL thật, TC-005…TC-269 | `tests/ui/*.py` |
| Test hộp đen API | Flask test client + fake DAO in-memory | `tests/integration/*.py` |
| Test hộp trắng | Mock DAO, phủ câu/nhánh/đường/dòng dữ liệu | `tests/unit/*.py`, `tests/ui/test_5_ky_thuat.py`, `tests/ui/test_trace.py` |
| Tài liệu nghiệp vụ | Ma trận quyền, phase 1–7 | `docs/phase*.md`, `specs/001-role-refactor/*` |

**Lưu ý quan trọng về bộ test hiện có**

- `tests/ui/` là bộ **hộp đen đúng nghĩa**: chạy server thật `python app.py`, DB MySQL thật, thao tác qua HTTP/UI; kết quả ghi vào file Excel ngoài repo `D:\Excel\Test_docs_completed1_TC_trung_Word.xlsx` (`tests/ui/conftest.py:13`).
- `tests/integration/` là hộp đen ở mức API nhưng dùng Flask `test_client` + fake DAO (không cần DB thật).
- `tests/unit/` là hộp trắng ở mức hàm (mock DAO).
- `tests/ui/test_5_ky_thuat.py` **không phải** hộp đen: đây là 5 kỹ thuật hộp trắng (statement / decision / branch / path / data-flow).
- `tests/ui/test_trace.py` là trace động cho data-flow của `GianHangBus.cap_nhat_trang_shop`.

---

## 2. Quy ước ký hiệu kỹ thuật

### 2.1 Hộp đen (dùng trước)

| Mã | Kỹ thuật | Cách áp dụng trong đồ án |
|---|---|---|
| **EP** | Phân vùng tương đương | Chia input thành hợp lệ/không hợp lệ: rỗng, sai định dạng, vượt biên, sai quyền, sai trạng thái |
| **BVA** | Phân tích giá trị biên | Test ngay dưới/đúng/ngay trên biên: 5/6 ký tự, 100/101, 150/151, 500/501, 0/50, -1/0/100/101 |
| **DT** | Bảng quyết định | Tổ hợp điều kiện: đăng nhập × vai trò × trạng thái × ownership × trạng thái đơn |
| **ST** | Chuyển trạng thái | Order: Pending → Paid/Confirmed → Shipping → Completed/Cancelled; tài khoản active/banned |
| **UC** | Use case / kịch bản | Luồng nhiều bước: đăng ký → duyệt seller → tạo SP → nhập kho → mua → hủy/nhận hàng |
| **AM** | Ma trận quyền | 4 vai trò × nhóm endpoint (Admin, Quản lý, Seller, Customer, khách, tài khoản bị khóa) |
| **EG** | Đoán lỗi / negative | JSON sai, thiếu body, ID không tồn tại, IDOR, XSS, số thay chuỗi, NaN/Infinity, gửi role giả |
| **PW** | Pairwise / dữ liệu tham số | `pytest.mark.parametrize` cho nhiều tổ hợp vai trò/trạng thái/giá trị |
| **UI** | Checklist giao diện/E2E | Menu theo vai trò, modal, toast, badge, phân trang, bộ lọc, responsive |

### 2.2 Hộp trắng (dùng sau)

| Mã | Kỹ thuật | File minh họa |
|---|---|---|
| **STMT** | Statement coverage | `tests/ui/test_5_ky_thuat.py` — `TestStatementLayTheoId` |
| **DEC** | Decision coverage | `TestDecisionXoaCategory` |
| **BR** | Branch coverage | `TestBranchThongKeSeller` |
| **PATH** | Path coverage | `TestPathDoanhThuTheoThang` |
| **DF** | Data-flow coverage | `TestDataFlowCapNhatTrangShop` |
| **TRACE** | Trace động | `tests/ui/test_trace.py` |
| **UNIT** | Unit + mock DAO | `tests/unit/*.py` |

---

## 3. BẢNG TỔNG HỢP 21 CHỨC NĂNG LỚN

### 3.1 Chức năng → file nguồn

| Mã | Chức năng lớn | Vai trò | Route trong `app.py` | BUS (dòng) | DAO (dòng) | Giao diện |
|---|---|---|---|---|---|---|
| **CN-01** | Trang chủ & khởi động ứng dụng | Tất cả | `GET /` (56) | — | — | `templates/index.html`, `main.js:46,94,120` |
| **CN-02** | Đăng ký khách hàng | Khách | `POST /api/dang-ky` (64) | `UserBus.dang_ky_khach_hang` (15) | `UserDao.kiem_tra_tendangnhap_ton_tai` (103), `them_user` (242) | `main.js:636 handleRegister`, modal `#authModal` |
| **CN-03** | Đăng nhập / phiên / đăng xuất | Tất cả | `POST /api/dang-nhap` (83), `GET /api/phien` (100), `POST /api/dang-xuat` (127) | `UserBus.dang_nhap` (52), `_active_user` (`app.py:37`) | `UserDao.dang_nhap` (83), `lay_thong_tin_user` (158), `lay_ten_vai_tro_theo_id` (98) | `main.js:523 handleLogin`, `968 handleLogout`, `991 updateHeaderForUser` |
| **CN-04** | Hồ sơ cá nhân & đổi mật khẩu | Đã đăng nhập | `POST /api/cap-nhat-profile` (150), `POST /api/doi-mat-khau` (178) | `UserBus.cap_nhat_thong_tin_cua_toi` (151), `doi_mat_khau_cua_toi` (157), `cap_nhat_user` (125), `doi_mat_khau` (182) | `UserDao.cap_nhat_user` (278), `cap_nhat_mat_khau` (320) | `main.js:692 openProfileModal`, `831 updateUserProfile`, `926 handleChangePassword` |
| **CN-05** | Phân quyền theo vai trò (gate) | Admin/Quản lý/Seller/Customer | Tất cả route có gate | `UserBus.kiem_tra_quyen_admin` (262), `kiem_tra_quyen_quan_ly` (204), `kiem_tra_quyen_seller` (358), `kiem_tra_quyen_duyet_seller` (243), `kiem_tra_quyen_xem_danh_sach` (223), `kiem_tra_nguoi_dung_hoat_dong` (377) | `UserDao.lay_thong_tin_user` (158), `lay_ten_vai_tro_theo_id` (98) | `main.js:94 hienThiGiaoDienTheoVaiTro`, `120 renderAdminMenuTheoVaiTro`, `777 hasPermission` |
| **CN-06** | Khóa/mở khóa & cấp lại mật khẩu user | Admin/Quản lý | `PUT /api/users/<id>/status` (668), `POST /api/cap-lai-mat-khau` (693) | `UserBus.cap_nhat_trang_thai` (390), `cap_nhat_trang_thai_admin` (461), `cap_lai_mat_khau` (420), `cap_lai_mat_khau_admin` (521) | `UserDao.cap_nhat_trang_thai` (341), `cap_nhat_trang_thai_admin` (357), `cap_nhat_mat_khau` (320), `dem_quan_ly_dang_hoat_dong` (403) | `main.js:3446 openEditUserModal`, `3490 capNhatTrangThaiNhanh`, `3535 moModalCapLaiMatKhau` |
| **CN-07** | Quản lý tài khoản Quản lý (Admin-only) | Admin | `GET/POST /api/quan-ly` (719/728), `PUT/DELETE /api/quan-ly/<id>` (745/760) | `UserBus.lay_danh_sach_quan_ly` (353), `tao_quan_ly` (281), `sua_quan_ly` (316), `xoa_quan_ly` (336) | `UserDao.lay_danh_sach_quan_ly` (203), `them_quan_ly` (414), `cap_nhat_quan_ly` (445), `xoa_quan_ly` (477), `dem_admin` (187) | `main.js:2161 renderAdminUsers`, `3463 xacNhanXoaQuanLy` |
| **CN-08** | Đăng ký & duyệt người bán | Khách/Quản lý | `POST /api/dang-ky-gian-hang` (233), `GET /api/seller-requests` (256), `POST /api/duyet-seller/<id>` (265), `POST /api/tu-choi-seller/<id>` (274) | `GianHangBus.dang_ky_gian_hang` (12), `lay_danh_sach_yeu_cau` (68), `duyet_yeu_cau` (73), `tu_choi_yeu_cau` (88) | `GianHangDao.gui_yeu_cau_ban_hang` (176), `lay_danh_sach_yeu_cau` (24), `duyet_yeu_cau` (222), `tu_choi_yeu_cau` (290) | `main.js:1316 handleSellerRegister`, `1352 renderAdminSellers`, `1411 duyetSeller`, `1427 tuChoiSeller` |
| **CN-09** | Trang shop của Seller | Seller | `GET/PUT /api/seller/trang-shop` (955/964), `GET /api/stores/by-user/<id>` (210), `GET /api/stores/dia-chi` (223) | `GianHangBus.lay_store_theo_user` (101), `cap_nhat_trang_shop` (108), `lay_tinh_cac_shop` (143) | `GianHangDao.lay_theo_user` (65), `kiem_tra_ten_shop_trung` (95), `cap_nhat_trang_shop` (328), `lay_dia_chi_theo_ids` | `main.js:315 renderSellerOverview` |
| **CN-10** | Danh mục sản phẩm | Công khai / Quản lý ghi | `GET /api/categories` (290), `POST` (296), `PUT/DELETE /<id>` (305/313) | `DanhMucBus.lay_tat_ca` (26), `them_category` (33), `sua_category` (51), `xoa_category` (70) | `DanhMucDao.lay_tat_ca` (13), `kiem_tra_ten_ton_tai` (43), `dem_san_pham` (69), `them` (88), `sua` (106), `xoa` (124) | `main.js:1880 renderAdminCategories`, `1952 handleSaveCategory`, `1979 deleteCategory` |
| **CN-11** | Tìm kiếm / lọc / chi tiết sản phẩm | Công khai | `GET /api/products` (324), `GET /api/products/best-sellers` (339), `GET /api/products/store/<id>` (346), `GET /api/products/<id>` (352) | `SanPhamBus.tim_kiem_san_pham` (115), `lay_tat_ca` (18), `lay_ban_chay` (39), `lay_theo_store` (32), `lay_theo_id` (23) | `SanPhamDao.tim_kiem` (189), `lay_tat_ca` (18), `lay_ban_chay` (111), `lay_theo_store` (80), `lay_theo_id` (49) | `main.js:1259 loadProducts`, `1273 timKiemSanPhamServer`, `3590 openProductDetail` |
| **CN-12** | Seller quản lý sản phẩm | Seller | `GET/POST /api/seller/san-pham` (820/830), `PUT /<id>` (844), `PUT /<id>/an-hien` (858), `GET /tim-kiem` (784) | `SanPhamBus.lay_theo_store_cua_seller` (249), `them_san_pham_cua_seller` (258), `sua_san_pham_cua_seller` (314), `an_hien_san_pham_cua_seller` (376), `tim_kiem_cua_seller` (493) | `SanPhamDao.lay_theo_store_ca_an_hien` (145), `them` (272), `sua_theo_store` (353), `an_hien_theo_store` (386), `kiem_tra_trung_ten` (550), `tim_kiem_theo_store` (514) | `main.js:1626 renderAdminProducts`, `1767 handleSaveProduct`, `2113 openAddSellerProductModal` |
| **CN-13** | Nhập hàng / tồn kho | Seller | `POST /<id>/nhap-hang` (870), `POST /api/seller/nhap-hang` (795), `POST /tao-va-nhap` (806), `GET /lich-su-nhap-hang` (882) | `SanPhamBus.nhap_hang` (391), `nhap_hang_nhieu` (552), `tao_va_nhap` (637), `lay_lich_su_nhap_hang` (424) | `SanPhamDao.nhap_hang` (405), `nhap_hang_bulk` (600), `tao_va_nhap` (652), `lay_lich_su_nhap_hang` (448) | `main.js` tab Nhập hàng (phase 4) |
| **CN-14** | Đổi giá / giá gốc / khuyến mãi | Seller | `PUT /<id>/gia` (891) | `SanPhamBus.doi_gia_ban` (429) | `SanPhamDao.doi_gia` (490), `cap_nhat_gia` (698) | `main.js:2073`, `2089 applyDiscount`, tab Giá |
| **CN-15** | Giỏ hàng | Customer | `POST /api/gio-hang/them` (439), `GET /<user_id>` (468), `POST /cap-nhat` (652), `POST /xoa` (636), `POST /xoa-tat-ca` (459) | `GioHangBus.xu_ly_them_vao_gio` (79), `lay_thong_tin_gio_hang` (103), `cap_nhat_so_luong` (121), `xoa_khoi_gio` (110), `xoa_toan_bo_gio` (149), `xoa_cac_san_pham` (156) | `GioHangDao.lay_hoac_tao_gio_hang` (45), `lay_gio_hang_id` (212), `lay_chi_tiet_gio_hang` (13), `them_vao_gio_hang` (76), `cap_nhat_so_luong` (150), `xoa_khoi_gio` (130), `xoa_toan_bo_gio` (195) | `main.js:2280 loadCartFromServer`, `2317 addToCart`, `2550 renderCartItems`, `2755 changeCartQty` |
| **CN-16** | Đặt hàng / checkout nhiều shop | Customer | `POST /api/don-hang/dat-hang` (485) | `DonHangBus.tao_don_hang` (169), `_tinh_phi_ship_theo_store` (103), `_nhom_items_theo_shop` (127), `_doi_chieu_gia_va_kho` (247), `_tao_toan_bo_don` (304) | `DonHangDao.tao_don_hang` (80), `lay_store_ids_cua_san_pham` (988), `lay_thong_tin_san_pham` (1033), `lay_ten_cua_cac_store` (1011) | `main.js:2352 handlePlaceOrder`, `2816 layStoreIdsDaChon`, `2834 tinhPhiShip`, `3001 recalcOrderTotal` |
| **CN-17** | Lịch sử đơn / hóa đơn / xác nhận đã nhận | Customer | `GET /api/don-hang/cua-toi/<id>` (581), `GET /api/don-hang/hoa-don/<id>` (563), `PUT /<id>/xac-nhan-da-nhan` (592) | `DonHangBus.lay_don_hang_cua_toi` (345), `lay_hoa_don_cua_toi` (352), `xac_nhan_da_nhan_cua_customer` (401) | `DonHangDao.lay_don_hang_cua_user` (359), `lay_chi_tiet_don_hang` (955), `cap_nhat_trang_thai` (402) | `main.js:3111 openOrderHistoryModal`, `3123 loadUserOrders`, `2509 hienThiHoaDon` |
| **CN-18** | Hủy đơn & thông báo | Customer | `PUT /api/don-hang/<id>/huy` (603), `GET /api/thong-bao/cua-toi` (615), `POST /api/thong-bao/danh-dau-da-doc` (623) | `DonHangBus.huy_don_hang_cua_customer` (364), `lay_thong_bao_cua_user` (521), `danh_dau_thong_bao_da_doc` (535) | `DonHangDao.cap_nhat_trang_thai` (402), `tao_thong_bao` (1078), `lay_thong_bao_cua_user` (1102), `danh_dau_thong_bao_da_doc` (1132) | `main.js:3277 moXacNhanHuyDon`, `3293 huyDonHangCuaToi`, `3313 taiThongBao` |
| **CN-19** | Seller xem đơn & chuyển trạng thái | Seller | `GET /api/seller/don-hang` (907), `PUT /<id>/trang-thai` (916) | `DonHangBus.lay_don_hang_cua_seller` (598), `cap_nhat_trang_thai_cua_seller` (630) | `DonHangDao.lay_don_hang_cua_seller` (676), `don_thuoc_store` (824), `lay_trang_thai` (734), `cap_nhat_trang_thai` (402) | `main.js:192 renderSellerOrders`, `158 switchSellerTab` |
| **CN-20** | Thống kê Seller | Seller | `GET /api/seller/thong-ke/tong-quan` (931), `GET /api/seller/thong-ke/doanh-thu-theo-thang` (940) | `DonHangBus.lay_thong_ke_cua_seller` (605), `lay_doanh_thu_seller_theo_thang` (617) | `DonHangDao.lay_thong_ke_cua_seller` (847), `lay_doanh_thu_seller_theo_thang` (921) | `main.js:315 renderSellerOverview`, `1156 renderRevenueChart` |
| **CN-21** | Job nền & hạ tầng DB | Hệ thống | `_vong_lap_huy_don_het_han` (`app.py:976`, chạy ở `984`) | `DonHangBus.huy_don_bank_het_han` (487), `huy_don_do_khoa_seller` (470) | `DonHangDao.huy_don_bank_het_han` (786), `huy_don_do_khoa_seller` (751) | — (thread nền) |

### 3.2 Chức năng → kỹ thuật hộp đen + test hiện có

| Mã | Kỹ thuật hộp đen chính | File test hộp đen | TC/Test tiêu biểu |
|---|---|---|---|
| CN-01 | UI, UC, EG | `tests/integration/test_us1_hoi_quy_xoa.py`, `test_us3_giao_dien_hoi_quy.py`, `test_da_go_view_switcher.py`; `tests/ui/test_login_ui.py` | `test_trang_chu_tra_200`, TC-258/259/260 |
| CN-02 | EP, BVA, DT, EG | `tests/ui/test_con_thieu.py`; `tests/integration/test_dang_ky_tao_hai_bang.py` | TC-005, `test_dang_ky_tao_hai_bang_lien_ket_dung` |
| CN-03 | DT, ST, EP, EG | `tests/ui/test_con_thieu.py`; `tests/integration/test_dang_nhap_api.py`, `test_dang_nhap_vai_tro.py`, `test_dang_xuat_3_vai_tro.py`, `test_phien_api.py`, `test_phien_dang_nhap.py` | TC-014/016/017/018/020/021 |
| CN-04 | EP, BVA, DT, EG | `tests/ui/test_con_thieu.py`; `tests/integration/test_customer_lich_su_ho_so_api.py`, `test_phase1_api_validate.py` | TC-027/028/034 |
| CN-05 | AM, DT, PW, EG | `tests/integration/test_phan_quyen_endpoint.py`, `test_phan_quyen_sau_tach_bang.py`, `test_phase1_server_authorization.py`, `test_quan_ly_phan_quyen.py`; `tests/ui/test_107_127.py`, `test_74_94.py` | TC-037/038/039/043–046/052/070–072/117/127/143 |
| CN-06 | AM, DT, BVA, ST, EG | `tests/ui/test_con_thieu.py`, `test_53_73.py`; `tests/integration/test_khoa_tai_khoan_api.py`, `test_cap_lai_mat_khau_api.py`, `test_quan_ly_seller_khoa_mat_khau.py`, `test_quan_ly_api.py` | TC-043–052 |
| CN-07 | AM, DT, EP, BVA, ST | `tests/ui/test_53_73.py`; `tests/integration/test_quan_ly_api.py`, `test_admin_quan_ly_api.py`, `test_gop_quan_ly_tai_khoan.py`, `test_phase7_admin_account_management.py` | TC-053–073 |
| CN-08 | ST, DT, EP, BVA, AM, PW | `tests/ui/test_74_94.py`; `tests/integration/test_duyet_nguoi_ban_api.py`, `test_seller_registration_phase5.py`, `test_phase5_seller_request_concurrency.py`, `test_phase6_national_id_validation.py` | TC-074–094 |
| CN-09 | BVA, EP, EG, UI | `tests/ui/test_95_106.py`, `test_239_269.py`; `tests/integration/test_seller_thong_ke_shop_api.py`, `test_seller_api_regression.py` | TC-095–106, TC-269 |
| CN-10 | EP, BVA, DT, AM | `tests/ui/test_107_127.py`; `tests/integration/test_danh_muc_api.py` | TC-107–127 |
| CN-11 | EP, BVA, DT, EG | `tests/ui/test_128_148.py`, `test_239_269.py`; `tests/integration/test_customer_tim_kiem_api.py`, `test_phase1_api_validate.py` | TC-128–137, TC-243–250 |
| CN-12 | EP, BVA, DT, AM | `tests/ui/test_128_148.py`, `test_149_169.py`, `test_261–266`; `tests/integration/test_seller_san_pham_api.py`, `test_phase4_product_api.py` | TC-138–153, TC-261–266 |
| CN-13 | EP, BVA, DT, AM | `tests/ui/test_190_210.py`, `test_239_269.py`; `tests/integration/test_phase4_stock_api.py` | TC-195–205, TC-266–268 |
| CN-14 | BVA, DT, EP | `tests/ui/test_190_210.py`, `test_239_269.py`; `tests/integration/test_phase4_price_api.py`, `test_phase4_cart_stock_and_original_price.py` | TC-206–211, TC-262, TC-265 |
| CN-15 | EP, BVA, ST, DT, AM | `tests/ui/test_149_169.py`, `test_170-189.py`, `test_239_269.py`; `tests/integration/test_customer_gio_hang_api.py`, `test_phase1_api_validate.py`, `test_phase2_cart_checkout_api.py` | TC-154–176, TC-250 |
| CN-16 | UC, DT, ST, EP, BVA, EG | `tests/ui/test_170-189.py`, `test_239_269.py`; `tests/integration/test_dat_hang_nhieu_shop.py`, `test_customer_thanh_toan_api.py`, `test_phase2_cart_checkout_api.py`, `test_phase3_server_price_authority.py`, `test_dat_hang_thong_bao_loi.py` | TC-177–186, TC-251–254 |
| CN-17 | UC, EP, AM, ST | `tests/ui/test_190_210.py`; `tests/integration/test_customer_lich_su_ho_so_api.py`, `test_don_hang_chi_tiet.py`, `test_hoa_don_nhieu_don.py` | TC-187–194 |
| CN-18 | ST, DT, EG, UC | `tests/ui/test_211-238.py`; `tests/integration/test_phase3_huy_don_api.py` | TC-217/219/221–225 |
| CN-19 | ST, DT, AM, EG | `tests/ui/test_211-238.py`; `tests/integration/test_seller_don_hang_api.py`, `test_phase3_huy_don_api.py` | TC-212–227 |
| CN-20 | EP, BVA, DT, oracle số học | `tests/ui/test_211-238.py`; `tests/integration/test_seller_thong_ke_shop_api.py` | TC-228–238 |
| CN-21 | ST, EP, EG | `tests/integration/test_phase7_admin_account_management.py`, `test_phase3_huy_don_api.py`; `tests/unit/test_don_hang_dao_lastrowid.py` | Job nền chưa có test trực tiếp (xem mục 8) |

---

## 4. CHI TIẾT TỪNG CHỨC NĂNG & THIẾT KẾ TEST HỘP ĐEN

> Cách đọc bảng: **Mã** là mã case đề xuất cho báo cáo; **Kỹ thuật** là kỹ thuật hộp đen; **Kỳ vọng** là kết quả nghiệp vụ (HTTP thường là 200 kèm `status=False` nếu route không set mã lỗi riêng).

### CN-01 — Trang chủ & khởi động

**Nguồn:** `app.py:56` (`home`), `templates/index.html`, `static/js/main.js:46 khoiPhucDangNhap`, `94 hienThiGiaoDienTheoVaiTro`, `120 renderAdminMenuTheoVaiTro`.

| Mã | Kỹ thuật | Điều kiện / đầu vào | Kỳ vọng |
|---|---|---|---|
| CN01-01 | UI/UC | Mở `GET /` | HTTP 200, trang HTML Pobby, không lỗi console |
| CN01-02 | UI | Chưa đăng nhập | Chỉ thấy nút Đăng nhập/Đăng ký, không thấy dashboard |
| CN01-03 | UI/DT | Đăng nhập Customer | Menu Khách hàng, giỏ hàng, lịch sử đơn |
| CN01-04 | UI/DT | Đăng nhập Seller | Menu Seller 5 tab (Tổng quan, Sản phẩm, Đơn hàng, Nhập hàng, Giá) |
| CN01-05 | UI/DT | Đăng nhập Quản lý | Menu quản lý: users, duyệt seller, danh mục |
| CN01-06 | UI/DT | Đăng nhập Admin | Menu Admin: tài khoản Quản lý, users |
| CN01-07 | EG | Tìm các endpoint đã gỡ (`/api/don-hang/tat-ca`, `/api/roles`, `/api/cap-quyen-ngoai-le`) | 404, JS không gọi |

**Test đã có:** `tests/integration/test_us1_hoi_quy_xoa.py::test_trang_chu_tra_200`, `test_us3_giao_dien_hoi_quy.py`, `test_da_go_view_switcher.py`; `tests/ui/test_login_ui.py` (TC-258/259/260).

---

### CN-02 — Đăng ký khách hàng

**Nguồn:** `app.py:64`; `back_end/BUS/UserBus.py:15`; `back_end/DAO/UserDao.py:103,242`.
**Quy tắc (lấy từ code):**
- Bắt buộc: `ten_user`, `sdt`, `tendangnhap`, `mat_khau`; `dia_chi` không bắt buộc.
- Mật khẩu `>= 6` ký tự.
- SĐT khớp `^0\d{9}$`.
- `tendangnhap` chưa tồn tại.
- Gán cứng `Role_Id = 4` (Customer).

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN02-01 | EP | Đủ 4 trường hợp lệ | `status=True`, "Đăng ký tài khoản thành công!" |
| CN02-02 | EP/DT | Thiếu lần lượt tên / SĐT / username / password | `status=False`, "Vui lòng điền đầy đủ…" |
| CN02-03 | BVA | Mật khẩu 5 ký tự | Từ chối, "Mật khẩu phải có ít nhất 6 ký tự!" |
| CN02-04 | BVA | Mật khẩu đúng 6 ký tự | Chấp nhận |
| CN02-05 | EP | SĐT `0123456789` (10 số) | Chấp nhận |
| CN02-06 | EP | SĐT 9 số / 11 số / chứa chữ / bắt đầu khác 0 | "Số điện thoại không hợp lệ!" |
| CN02-07 | DT | Username đã tồn tại | "Tên đăng nhập '…' đã có người sử dụng!" |
| CN02-08 | BVA | Tên toàn khoảng trắng | Bị trim → coi như rỗng, từ chối |
| CN02-09 | EG | `mat_khau` là số (không phải chuỗi), JSON lạ | Không 500; trả lỗi hợp lệ |
| CN02-10 | EG | Username chứa `' OR 1=1 --` | Lưu/đăng nhập như chuỗi literal, không lỗi SQL |

**Test đã có:** `tests/ui/test_con_thieu.py::test_tc005_dang_ky_hop_le_va_dang_nhap`; `tests/integration/test_dang_ky_tao_hai_bang.py`; `tests/unit/test_user_bus_vai_tro.py::test_dang_ky_khach_hang_gan_customer`; `tests/integration/test_phase1_api_validate.py::test_dang_ky_mat_khau_so_khong_500`.

---

### CN-03 — Đăng nhập / phiên / đăng xuất

**Nguồn:** `app.py:83,100,127`; `UserBus.dang_nhap` (52), `_active_user` (`app.py:37`); `UserDao.dang_nhap` (83).
**Quy tắc:** thiếu username/password → lỗi; sai → "Tên đăng nhập hoặc mật khẩu không chính xác!"; `banned` → chặn; `Role_Id` NULL/không tồn tại → chặn; đăng nhập thành công lưu `session['user_id']`; `/api/phien` trả 8 khóa; đăng xuất `session.clear()`, gọi lại vẫn 200.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN03-01 | DT/PW | Đăng nhập 4 vai trò mẫu | `status=True`, đúng `ten_vai_tro` |
| CN03-02 | EP | Sai mật khẩu | `status=False` |
| CN03-03 | EP | Thiếu username / password / body | `status=False`, không 500 |
| CN03-04 | ST | Tài khoản `banned` | Chặn, message "Tài khoản của bạn đã bị khóa!" |
| CN03-05 | EG | `Role_Id` NULL hoặc trỏ role không tồn tại | "Dữ liệu vai trò không hợp lệ!" |
| CN03-06 | UC | `GET /api/phien` khi chưa đăng nhập | `status=False`, data `null` |
| CN03-07 | UC | `GET /api/phien` sau đăng nhập | Đủ `ma_user`, `ten_user`, `ma_nhom_quyen`, `ten_vai_tro`, `trang_thai`, `sdt`, `dia_chi` |
| CN03-08 | ST | Đăng xuất rồi gọi lại API bảo vệ | 403/không còn phiên |
| CN03-09 | EG | Đăng xuất 2 lần | Vẫn 200, idempotent |
| CN03-10 | ST | Admin khóa tài khoản khi đang có phiên | Phiên cũ bị chặn ở request kế tiếp |

**Test đã có:** `tests/ui/test_con_thieu.py` TC-014/016/017/018/020/021; `tests/integration/test_dang_nhap_api.py`, `test_dang_nhap_vai_tro.py`, `test_dang_xuat_3_vai_tro.py`, `test_phien_api.py`, `test_phien_dang_nhap.py`; `tests/unit/test_user_bus_dang_nhap.py`, `test_user_bus_vai_tro.py`.

---

### CN-04 — Hồ sơ cá nhân & đổi mật khẩu

**Nguồn:** `app.py:150,178`; `UserBus.cap_nhat_user` (125), `cap_nhat_thong_tin_cua_toi` (151), `doi_mat_khau` (182); `UserDao.cap_nhat_user` (278), `cap_nhat_mat_khau` (320).
**Quy tắc:** trim trước khi lưu; tên bắt buộc; SĐT rỗng được phép, nếu có phải `^0\d{9}$`; tên ≤ 100, SĐT ≤ 20, địa chỉ ≤ 255, CMND ≤ 20; đổi MK: cũ đúng, mới ≥ 6, mới ≠ cũ; chặn thao tác tài khoản khác.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN04-01 | EP | Cập nhật tên/địa chỉ/SĐT hợp lệ | Thành công, dữ liệu đã trim |
| CN04-02 | EP/DT | Tên rỗng/toàn khoảng trắng | "Tên người dùng không được để trống!" |
| CN04-03 | EP | SĐT sai định dạng | "Số điện thoại không hợp lệ!" |
| CN04-04 | BVA | Tên 100 / 101 ký tự | 100 OK, 101 lỗi |
| CN04-05 | BVA | Địa chỉ 255 / 256 ký tự | 255 OK, 256 lỗi |
| CN04-06 | BVA | SĐT 20 / 21 ký tự | 20 OK, 21 lỗi |
| CN04-07 | AM | Gửi `ma_user` của người khác | 403 "Không thể thao tác trên tài khoản khác!" |
| CN04-08 | DT | Đổi MK: cũ sai | "Mật khẩu cũ không chính xác!" |
| CN04-09 | BVA | MK mới 5 / 6 ký tự | 5 lỗi, 6 OK |
| CN04-10 | DT | MK mới trùng MK cũ | "Mật khẩu mới phải khác mật khẩu cũ!" |
| CN04-11 | UC | Đổi MK xong đăng nhập lại | MK mới OK, MK cũ fail |
| CN04-12 | EG | Body không phải JSON | 400, không 500 |

**Test đã có:** `tests/ui/test_con_thieu.py` TC-027/028/034; `tests/integration/test_customer_lich_su_ho_so_api.py`, `test_phase1_api_validate.py`; `tests/unit/test_user_bus_cap_nhat_ho_so.py`, `test_customer_lich_su_ho_so_bus.py`, `test_phase1_ho_so_ui.py`.

---

### CN-05 — Phân quyền theo vai trò (ma trận quyền)

**Nguồn:** `app.py` tất cả route có `gate`; `UserBus.kiem_tra_quyen_*` (204/223/243/262/358/377); `docs/phase1_authorization_matrix.md`.
**Nguyên tắc:** identity lấy từ `session['user_id']`, không tin `UserId`, `Role`, `Role_Id`, `SellerId`, `StoreId` client gửi; tài khoản `banned` bị chặn; seller phân giải store từ session.

| Mã | Kỹ thuật | Actor × Endpoint | Kỳ vọng |
|---|---|---|---|
| CN05-01 | AM | Khách (chưa đăng nhập) → `/api/users` | 403 |
| CN05-02 | AM | Customer → `/api/users` | 403 |
| CN05-03 | AM | Quản lý → `GET /api/users` | 200 |
| CN05-04 | AM | Admin → `GET /api/users` | 200 |
| CN05-05 | AM | Quản lý → `POST/PUT/DELETE /api/quan-ly` | 403 |
| CN05-06 | AM | Admin → `/api/quan-ly` | 200 |
| CN05-07 | AM | Admin → ghi danh mục | 403 (chỉ Quản lý) |
| CN05-08 | AM | Quản lý → ghi danh mục | 200 |
| CN05-09 | AM | Admin → duyệt seller | 403 |
| CN05-10 | AM | Quản lý → duyệt seller | 200 |
| CN05-11 | AM | Customer → API Seller | 403 |
| CN05-12 | AM | Seller → API Seller | 200 |
| CN05-13 | EG | Seller gửi `Role=Admin` trong body | Vẫn bị coi là Seller, không nâng quyền |
| CN05-14 | AM | Tài khoản `banned` gọi API nghiệp vụ | 403 |
| CN05-15 | AM | User A xem giỏ/đơn/store của user B | 403 |
| CN05-16 | EG | Seller gửi `StoreId` của shop khác | Bị bỏ qua, dùng store từ session |

**Test đã có:** `tests/integration/test_phan_quyen_endpoint.py`, `test_phan_quyen_sau_tach_bang.py`, `test_phase1_server_authorization.py`, `test_quan_ly_phan_quyen.py`; `tests/ui/test_107_127.py` (TC-117/127), `test_74_94.py` (TC-080–082/088/094), `test_143`; `tests/unit/test_user_bus_gate_quyen.py`, `test_quyen_admin_quan_ly.py`, `test_user_bus_vai_tro.py`.

---

### CN-06 — Khóa/mở khóa tài khoản & cấp lại mật khẩu

**Nguồn:** `app.py:668,693`; `UserBus.cap_nhat_trang_thai` (390), `cap_nhat_trang_thai_admin` (461), `cap_lai_mat_khau` (420), `cap_lai_mat_khau_admin` (521); `UserDao.cap_nhat_trang_thai` (341), `cap_nhat_trang_thai_admin` (357), `cap_nhat_mat_khau` (320), `dem_quan_ly_dang_hoat_dong` (403).
**Quy tắc chính:**
- `status ∈ {active, banned}`.
- Không tự khóa mình.
- Quản lý chỉ khóa/mở Seller/Customer; không khóa Quản lý khác.
- Admin khóa/mở Quản lý, Seller, Customer; **không** khóa Admin.
- Không được khóa Quản lý cuối cùng đang hoạt động.
- Khóa Seller → tự hủy đơn chưa giao (`DonHangBus.huy_don_do_khoa_seller`).
- Reset password: Quản lý reset Seller/Customer; Admin reset Quản lý/Seller/Customer; không reset Admin; MK random 8/12 ký tự; user banned vẫn giữ banned.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN06-01 | DT | Quản lý khóa Customer | Thành công, user không đăng nhập được |
| CN06-02 | DT | Quản lý mở khóa Customer | Thành công, đăng nhập lại được |
| CN06-03 | AM | Quản lý khóa Seller | Thành công + đơn Pending/Paid/Confirmed/Shipping bị hủy |
| CN06-04 | AM | Quản lý khóa Quản lý khác | Từ chối |
| CN06-05 | AM | Admin khóa Quản lý | Thành công |
| CN06-06 | AM | Admin khóa Admin | Từ chối |
| CN06-07 | DT | Khóa Quản lý cuối cùng | Từ chối |
| CN06-08 | EP | `status = "xxx"` | "Trạng thái không hợp lệ!" |
| CN06-09 | EP | `ma_user` không tồn tại / thiếu | Lỗi rõ ràng |
| CN06-10 | ST | Tự khóa chính mình | Từ chối |
| CN06-11 | ST | Đang có phiên bị khóa, gọi API | 403 |
| CN06-12 | DT | Quản lý reset MK Seller | Thành công, MK mới đăng nhập được |
| CN06-13 | AM | Quản lý reset MK Quản lý khác | Từ chối |
| CN06-14 | AM | Admin reset MK Admin | Từ chối |
| CN06-15 | BVA | MK mới 5 / 6 ký tự | 5 lỗi, 6 OK |
| CN06-16 | EG | Reset user banned | Thành công nhưng vẫn `banned` |

**Test đã có:** `tests/ui/test_con_thieu.py` TC-043–052; `tests/integration/test_khoa_tai_khoan_api.py`, `test_cap_lai_mat_khau_api.py`, `test_quan_ly_seller_khoa_mat_khau.py`, `test_quan_ly_api.py`, `test_phase7_admin_account_management.py`; `tests/unit/test_khoa_tai_khoan_bus.py`, `test_cap_lai_mat_khau_bus.py`, `test_user_bus_vai_tro.py`.

---

### CN-07 — Quản lý tài khoản Quản lý (Admin-only)

**Nguồn:** `app.py:719,728,745,760`; `UserBus.tao_quan_ly` (281), `sua_quan_ly` (316), `xoa_quan_ly` (336), `lay_danh_sach_quan_ly` (353); `UserDao.them_quan_ly` (414), `cap_nhat_quan_ly` (445), `xoa_quan_ly` (477), `dem_admin` (187).
**Quy tắc:** chỉ Admin; không tạo Admin thứ hai (`vai_tro/role/ma_nhom_quyen/Role_Id ∈ {1,"1","Admin","admin"}` bị chặn); tên/username bắt buộc; MK ≥ 6; username unique; tên ≤ 100, username ≤ 50, SĐT ≤ 20, địa chỉ ≤ 255; sửa/xóa chỉ target `Role_Id = 2`.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN07-01 | UC | Admin tạo Quản lý hợp lệ | Thành công, đăng nhập được |
| CN07-02 | DT | Username trùng | Từ chối |
| CN07-03 | BVA | MK 5 / 6 ký tự | 5 lỗi, 6 OK |
| CN07-04 | EP | Thiếu tên / username / MK | Từ chối |
| CN07-05 | DT | Gửi `vai_tro=Admin` / `role_id=1` | "Không thể tạo thêm tài khoản Admin!" |
| CN07-06 | BVA | Tên 100/101, username 50/51, SĐT 20/21, địa chỉ 255/256 | Đúng biên |
| CN07-07 | AM | Customer/Seller/Quản lý gọi API | 403 |
| CN07-08 | DT | Admin sửa Quản lý hợp lệ | Thành công |
| CN07-09 | AM | Sửa target Admin | "Không thể sửa tài khoản Admin…" |
| CN07-10 | EP | Sửa target không phải Quản lý / không tồn tại | Lỗi |
| CN07-11 | AM | Xóa target Admin | "Không thể xóa tài khoản Admin!" |
| CN07-12 | UC | Xóa Quản lý rồi đăng nhập | Đăng nhập thất bại |
| CN07-13 | EP | Danh sách Quản lý | Chỉ role Quản lý, không trả `Password` |
| CN07-14 | ST | Phiên Admin hết hạn | 403 |

**Test đã có:** `tests/ui/test_53_73.py` TC-053–073; `tests/integration/test_quan_ly_api.py`, `test_admin_quan_ly_api.py`, `test_gop_quan_ly_tai_khoan.py`, `test_phase7_admin_account_management.py`; `tests/unit/test_admin_quan_ly_bus.py`, `test_user_bus_tao_quan_ly.py`, `test_quan_ly_phan_quyen.py`.

---

### CN-08 — Đăng ký & duyệt người bán

**Nguồn:** `app.py:233,256,265,274`; `GianHangBus.dang_ky_gian_hang` (12), `duyet_yeu_cau` (73), `tu_choi_yeu_cau` (88); `GianHangDao.gui_yeu_cau_ban_hang` (176), `duyet_yeu_cau` (222), `tu_choi_yeu_cau` (290); `back_end/BUS/validation.py:7` (`validate_national_id`).
**Quy tắc đăng ký:**
- Tên shop bắt buộc, ≤ 150; SĐT `^0\d{9}$`; danh mục bắt buộc ≤ 50; mô tả ≤ 500; địa chỉ bắt buộc ≤ 255.
- Hồ sơ user phải có Họ tên, SĐT, Địa chỉ, CMND/CCCD.
- CMND/CCCD hợp lệ 9 hoặc 12 chữ số.
- `UserId` lấy từ session, không tin client.
- Chặn: đã có pending, đã là Seller.
- Duyệt: request phải tồn tại, chưa xử lý, user chưa có store; 2 phiên cùng duyệt chỉ 1 thành công.
- Từ chối: bắt buộc lý do, chỉ request chưa xử lý.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN08-01 | UC | Đăng ký đầy đủ hợp lệ | Gửi yêu cầu thành công |
| CN08-02 | EP | Chưa đăng nhập | 403 |
| CN08-03 | EP/DT | Thiếu shop / SĐT / category / address | Lỗi tương ứng |
| CN08-04 | BVA | Tên shop 150 / 151 | 150 OK, 151 lỗi |
| CN08-05 | BVA | Category 50 / 51 | 50 OK, 51 lỗi |
| CN08-06 | BVA | Mô tả 500 / 501 | 500 OK, 501 lỗi |
| CN08-07 | BVA | Địa chỉ 255 / 256 | 255 OK, 256 lỗi |
| CN08-08 | EP | SĐT sai định dạng | "Số điện thoại không hợp lệ!" |
| CN08-09 | DT | Hồ sơ thiếu Họ tên / SĐT / Địa chỉ / CMND | Liệt kê đúng trường thiếu |
| CN08-10 | EP | CMND 9 số / 12 số hợp lệ | Chấp nhận |
| CN08-11 | BVA/EG | CMND 8/10/11/13 số, chữ, rỗng | Từ chối |
| CN08-12 | ST | Đã có pending | "Tài khoản đã có yêu cầu đăng ký đang chờ duyệt!" |
| CN08-13 | ST | Đã là Seller | "Tài khoản này đã là Seller…" |
| CN08-14 | ST | Bị từ chối trước đó, gửi lại | Được phép |
| CN08-15 | EG | Gửi `UserId` người khác trong body | Bị bỏ qua, dùng session |
| CN08-16 | ST | Quản lý duyệt request hợp lệ | Store mở, user thành Seller |
| CN08-17 | EP | Duyệt request không tồn tại | "Không tìm thấy yêu cầu!" |
| CN08-18 | ST | Duyệt request đã xử lý | "Yêu cầu đã được xử lý trước đó!" |
| CN08-19 | ST | Duyệt user đã có store | "Tài khoản này đã có gian hàng…" |
| CN08-20 | PW/ST | 2 phiên cùng duyệt 1 request | Chỉ 1 thành công, request còn lại `da_xu_ly` |
| CN08-21 | DT | Từ chối không lý do / lý do khoảng trắng | "Vui lòng nhập lý do từ chối!" |
| CN08-22 | AM | Admin/Customer/Seller duyệt | 403 |

**Test đã có:** `tests/ui/test_74_94.py` TC-074–094; `tests/integration/test_duyet_nguoi_ban_api.py`, `test_seller_registration_phase5.py`, `test_phase5_seller_request_concurrency.py`, `test_phase6_national_id_validation.py`; `tests/unit/test_duyet_nguoi_ban_bus.py`.

---

### CN-09 — Trang shop của Seller

**Nguồn:** `app.py:955,964,210,223`; `GianHangBus.lay_store_theo_user` (101), `cap_nhat_trang_shop` (108), `lay_tinh_cac_shop` (143); `GianHangDao.lay_theo_user` (65), `kiem_tra_ten_shop_trung` (95), `cap_nhat_trang_shop` (328), `lay_dia_chi_theo_ids`.
**Quy tắc:** tên bắt buộc ≤ 150; giới thiệu ≤ 500; thâm niên `0..100`, rỗng = `None`; tên không trùng shop khác; làm sạch XSS; store lấy từ session.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN09-01 | UC | Seller có shop xem trang shop | Trả thông tin store |
| CN09-02 | EP | Seller chưa có shop | 403 "Bạn chưa có gian hàng!" |
| CN09-03 | AM | Customer gọi | 403 |
| CN09-04 | AM | Chưa đăng nhập | 403 |
| CN09-05 | BVA | Tên 150 / 151 | 150 OK, 151 "Thông tin quá dài…" |
| CN09-06 | EP | Tên rỗng/toàn khoảng trắng | "Tên shop không được để trống!" |
| CN09-07 | BVA | Giới thiệu 500 / 501 | 500 OK, 501 lỗi |
| CN09-08 | BVA | Thâm niên -1 / 0 / 100 / 101 | -1,101 lỗi; 0,100 OK |
| CN09-09 | EG | Thâm niên `"abc"`, `1.5` | "Thâm niên phải từ 0 đến 100 năm!" |
| CN09-10 | DT | Tên trùng shop khác | "Tên shop đã có người sử dụng!" |
| CN09-11 | EG | Tên/giới thiệu chứa `<script>`, `onerror=`, `javascript:` | Bị làm sạch, không XSS |
| CN09-12 | EG | Gửi `store_id` shop khác | Bị bỏ qua, dùng store session |
| CN09-13 | EP | `GET /api/stores/dia-chi?ids=1,2,3` | Trả map `store_id → tỉnh/thành` |
| CN09-14 | EG | `ids` rỗng / chứa chữ / `ids=abc` | Không 500, bỏ phần tử không phải số |
| CN09-15 | EG | `ids` có ID trùng / > 50 phần tử | Khử trùng, cắt còn 50 |
| CN09-16 | AM | Chưa đăng nhập gọi `/api/stores/dia-chi` | 403 |

**Test đã có:** `tests/ui/test_95_106.py` TC-095–106; `tests/ui/test_239_269.py::test_tc269_chong_xss…`; `tests/integration/test_seller_thong_ke_shop_api.py`, `test_seller_api_regression.py`; `tests/unit/test_seller_thong_ke_shop_bus.py`; hộp trắng `test_5_ky_thuat.py::TestDataFlowCapNhatTrangShop` + `test_trace.py`.

---

### CN-10 — Danh mục sản phẩm

**Nguồn:** `app.py:290,296,305,313`; `DanhMucBus.lay_tat_ca` (26), `them_category` (33), `sua_category` (51), `xoa_category` (70); `DanhMucDao` (13/43/69/88/106/124).
**Quy tắc:** đọc công khai; ghi chỉ Quản lý; tên bắt buộc ≤ 100, không trùng; `phi_san ∈ [0,50]`, phải là số hữu hạn; xóa khi không còn sản phẩm.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN10-01 | EP | GET danh mục khi chưa đăng nhập | 200, có dữ liệu |
| CN10-02 | AM | Customer/Seller/Admin gọi POST/PUT/DELETE | 403 |
| CN10-03 | UC | Quản lý tạo tên hợp lệ | Thành công |
| CN10-04 | EP | Tên rỗng/toàn khoảng trắng | "Tên danh mục không được để trống!" |
| CN10-05 | BVA | Tên 100 / 101 | 100 OK, 101 lỗi |
| CN10-06 | DT | Tên trùng | "Danh mục '…' đã tồn tại!" |
| CN10-07 | BVA | Phí sàn -1 / 0 / 50 / 51 | -1,51 lỗi; 0,50 OK |
| CN10-08 | EG | Phí sàn `"abc"`, `NaN`, `Infinity` | "Phí sàn không hợp lệ!" |
| CN10-09 | UC | Sửa tên/phí hợp lệ | Thành công |
| CN10-10 | DT | Sửa trùng tên danh mục khác | Từ chối |
| CN10-11 | EP | Sửa ID không tồn tại | "Không tìm thấy danh mục!" |
| CN10-12 | ST | Xóa danh mục không có sản phẩm | Thành công |
| CN10-13 | DT | Xóa danh mục còn sản phẩm | "Danh mục đang có sản phẩm, không thể xóa!" |
| CN10-14 | EP | Xóa ID không tồn tại / thiếu ID | Lỗi tương ứng |

**Test đã có:** `tests/ui/test_107_127.py` TC-107–127; `tests/integration/test_danh_muc_api.py`; `tests/unit/test_danh_muc_bus.py`, `tests/ui/test_doc_phi_san.py`, `tests/ui/test_them_category.py`; hộp trắng `test_5_ky_thuat.py::TestDecisionXoaCategory`.

---

### CN-11 — Tìm kiếm / lọc / chi tiết sản phẩm

**Nguồn:** `app.py:324,339,346,352`; `SanPhamBus.tim_kiem_san_pham` (115), `lay_ban_chay` (39), `lay_theo_store` (32), `lay_theo_id` (23); `SanPhamDao.tim_kiem` (189), `lay_ban_chay` (111), `lay_theo_store` (80), `lay_theo_id` (49).
**Quy tắc:** chỉ trả sản phẩm `IsActive=1`; keyword không phân biệt hoa/thường; `category_id` phải là số; `min_price/max_price` không âm, `min ≤ max`; rỗng thì bỏ lọc; `top` mặc định 10.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN11-01 | EP | Không filter | Trả sản phẩm đang bán |
| CN11-02 | EP | `q` đúng/khác hoa thường | Kết quả khớp |
| CN11-03 | EP | `q` không tồn tại | Mảng rỗng |
| CN11-04 | EP | `category_id` hợp lệ | Chỉ SP thuộc danh mục |
| CN11-05 | EG | `category_id="abc"` | "Danh mục không hợp lệ!" |
| CN11-06 | EP | `category_id=""` | Bỏ lọc danh mục |
| CN11-07 | BVA | `min_price=0`, `max_price=0` | Hợp lệ |
| CN11-08 | BVA | Giá âm | "Giá tối thiểu/đa không được âm!" |
| CN11-09 | DT | `min_price > max_price` | "Giá tối thiểu không được lớn hơn giá tối đa!" |
| CN11-10 | EG | Giá `"abc"`, `NaN` | "… không hợp lệ!" |
| CN11-11 | EP | Kết hợp q + category + khoảng giá | Giao của các điều kiện |
| CN11-12 | EP | SP bị ẩn | Không xuất hiện |
| CN11-13 | EP | `GET /api/products/<id>` tồn tại | Trả chi tiết |
| CN11-14 | EP | ID không tồn tại | "Không tìm thấy sản phẩm!" |
| CN11-15 | EP | Thiếu ID | "Thiếu ID sản phẩm!" |
| CN11-16 | EP | Best sellers `top` mặc định / `top=0` / âm / lớn | Không crash, danh sách hợp lý |
| CN11-17 | EP | Sản phẩm theo store | Chỉ SP của store, đang bán |

**Test đã có:** `tests/ui/test_128_148.py` TC-128–137, `test_239_269.py` TC-243–250; `tests/integration/test_customer_tim_kiem_api.py`, `test_phase1_api_validate.py`; `tests/unit/test_customer_tim_kiem_bus.py`, `test_phase1_loc_gia_bus.py`; hộp trắng `TestStatementLayTheoId`.

---

### CN-12 — Seller quản lý sản phẩm

**Nguồn:** `app.py:784,820,830,844,858`; `SanPhamBus.them_san_pham_cua_seller` (258), `sua_san_pham_cua_seller` (314), `an_hien_san_pham_cua_seller` (376), `tim_kiem_cua_seller` (493); `SanPhamDao.them` (272), `sua_theo_store` (353), `an_hien_theo_store` (386), `kiem_tra_trung_ten` (550), `tim_kiem_theo_store` (514).
**Quy tắc:** tên bắt buộc ≤ 200; giá > 0; `old_price` rỗng hoặc > giá bán; số lượng ≥ 0; category tồn tại; mô tả ≤ 1000; không trùng tên trong cùng store (không phân biệt hoa/thường); ownership theo store session.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN12-01 | UC | Seller tạo SP hợp lệ | Thành công, có `product_id` |
| CN12-02 | EP | Tên rỗng | "Tên sản phẩm không được để trống!" |
| CN12-03 | BVA | Tên 200 / 201 | 200 OK, 201 lỗi |
| CN12-04 | BVA | Giá 0 / -1 / `"abc"` | "Giá sản phẩm phải lớn hơn 0!" |
| CN12-05 | DT | `old_price <= price` | "Giá gốc phải lớn hơn giá bán!" |
| CN12-06 | BVA | Số lượng -1 | "Số lượng không được âm!" |
| CN12-07 | EP | Thiếu category / category không tồn tại | Lỗi tương ứng |
| CN12-08 | DT | Trùng tên cùng store (khác hoa/thường) | "Sản phẩm đã tồn tại trong gian hàng…" |
| CN12-09 | DT | Trùng tên nhưng khác store | Thành công |
| CN12-10 | BVA | Mô tả 1000 / 1001 | 1000 OK, 1001 lỗi |
| CN12-11 | AM | Seller sửa SP shop khác | "Không có quyền thao tác trên sản phẩm này!" |
| CN12-12 | EP | Sửa SP không tồn tại | Lỗi |
| CN12-13 | DT | Sửa không gửi giá | Giữ nguyên giá/giá gốc |
| CN12-14 | ST | Ẩn SP của mình | Thành công, SP biến khỏi danh sách công khai |
| CN12-15 | ST | Hiện lại SP | Thành công |
| CN12-16 | AM | Ẩn/hiện SP shop khác | Từ chối |
| CN12-17 | EP | Ẩn SP không tồn tại | Lỗi |
| CN12-18 | EP | Autocomplete từ khóa rỗng | Mảng rỗng |
| CN12-19 | AM | Autocomplete chỉ thấy SP store mình | Không lộ SP shop khác |
| CN12-20 | EP | Customer gọi API Seller | 403 |

**Test đã có:** `tests/ui/test_128_148.py` TC-138–153, `test_239_269.py` TC-261–266; `tests/integration/test_seller_san_pham_api.py`, `test_phase4_product_api.py`; `tests/unit/test_seller_san_pham_bus.py`, `test_phase4_product_bus.py`, `test_phase4_price_bus.py`.

---

### CN-13 — Nhập hàng / tồn kho

**Nguồn:** `app.py:795,806,870,882`; `SanPhamBus.nhap_hang` (391), `nhap_hang_nhieu` (552), `tao_va_nhap` (637), `lay_lich_su_nhap_hang` (424); `SanPhamDao.nhap_hang` (405), `nhap_hang_bulk` (600), `tao_va_nhap` (652), `lay_lich_su_nhap_hang` (448).
**Quy tắc:** số lượng nhập nguyên > 0; giá nhập ≥ 0; SP thuộc shop; gộp dòng trùng; nhập nhiều dòng atomic; tạo từ phiếu nhập: tên bắt buộc, không trùng, category mặc định 1.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN13-01 | UC | Nhập 10 cho SP của mình | Tồn tăng 10, có log |
| CN13-02 | BVA | Số lượng 0 / -1 | "Số lượng nhập phải lớn hơn 0!" |
| CN13-03 | EG | Số lượng 1.5 / `"abc"` | Lỗi |
| CN13-04 | BVA | Giá nhập -1 | "Giá nhập không được âm!" |
| CN13-05 | EG | Giá nhập `"abc"` | "Giá nhập không hợp lệ!" |
| CN13-06 | AM | Nhập SP shop khác | Từ chối |
| CN13-07 | EP | Nhập SP không tồn tại | Lỗi |
| CN13-08 | UC | Xem lịch sử nhập hàng | Có các phiếu đã nhập |
| CN13-09 | AM | Chưa đăng nhập / chưa có store xem lịch sử | 403 |
| CN13-10 | EP | Phiếu nhập rỗng | "Phiếu nhập phải có ít nhất một sản phẩm!" |
| CN13-11 | DT | Dòng thiếu cả mã và tên | "Mỗi dòng phải có sản phẩm…" |
| CN13-12 | DT | Dòng chỉ có tên, tên không tồn tại | Gợi ý tạo mới |
| CN13-13 | EP | Dòng chỉ có tên, tên tồn tại khác hoa/thường | Resolve đúng SP |
| CN13-14 | DT | 2 dòng cùng ProductId | Gộp số lượng, tính đơn giá bình quân |
| CN13-15 | AM | Dòng chứa SP shop khác | Từ chối toàn phiếu |
| CN13-16 | UC | Tạo mới + nhập từ phiếu | SP mới + tồn đúng |
| CN13-17 | DT | Tạo mới trùng tên | Từ chối |
| CN13-18 | BVA | Tạo mới số lượng 0 / -1 / 1.5 | Từ chối |
| CN13-19 | EP | Thiếu category | Dùng mặc định `1` |

**Test đã có:** `tests/ui/test_190_210.py` TC-195–205, `test_239_269.py` TC-266–268; `tests/integration/test_phase4_stock_api.py`; `tests/unit/test_phase4_stock_bus.py`.

---

### CN-14 — Đổi giá / giá gốc / khuyến mãi

**Nguồn:** `app.py:891`; `SanPhamBus.doi_gia_ban` (429); `SanPhamDao.doi_gia` (490), `cap_nhat_gia` (698).
**Quy tắc:**
- Legacy `{gia_moi}` > 0.
- Model mới: `giam_gia=true` → cần `gia_goc > 0`, `gia_khuyen_mai ≥ 0`, `gia_khuyen_mai < gia_goc`; `discount_percent` backend tự tính.
- `giam_gia=false` → `Price = gia_goc/gia_moi`, `OldPrice = NULL`.
- Ownership theo store.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN14-01 | EP | Legacy `gia_moi` hợp lệ | Cập nhật giá |
| CN14-02 | BVA | `gia_moi` 0 / âm / `"abc"` | "Giá bán phải lớn hơn 0!" |
| CN14-03 | UC | Bật giảm giá, `goc=100`, `km=80` | `price=80`, `old_price=100`, `discount=20%` |
| CN14-04 | DT | `km == goc` | "Giá khuyến mãi phải nhỏ hơn giá gốc!" |
| CN14-05 | DT | `km > goc` | Từ chối |
| CN14-06 | EP | Thiếu `gia_goc` hoặc `gia_khuyen_mai` khi bật | Lỗi tương ứng |
| CN14-07 | ST | Tắt giảm giá | `price = gia_goc`, `old_price = null` |
| CN14-08 | BVA | `km = 0` | Hợp lệ (miễn phí), `discount=100%` |
| CN14-09 | AM | Đổi giá SP shop khác | Từ chối |
| CN14-10 | EP | SP không tồn tại | Lỗi |
| CN14-11 | EG | `gia_goc` bất thường (`NaN`, `Infinity`, âm) | Từ chối |
| CN14-12 | UC | Áp giá xong xem lại SP | Giá hiển thị khớp |

**Test đã có:** `tests/ui/test_190_210.py` TC-206–211, `test_239_269.py` TC-262/265; `tests/integration/test_phase4_price_api.py`, `test_phase4_cart_stock_and_original_price.py`; `tests/unit/test_phase4_price_bus.py`.

---

### CN-15 — Giỏ hàng

**Nguồn:** `app.py:439,459,468,636,652`; `GioHangBus.xu_ly_them_vao_gio` (79), `lay_thong_tin_gio_hang` (103), `cap_nhat_so_luong` (121), `xoa_khoi_gio` (110), `xoa_toan_bo_gio` (149), `xoa_cac_san_pham` (156); `GioHangDao` (13/45/76/107/130/150/170/195/212).
**Quy tắc:** phải đăng nhập; số lượng nguyên > 0; không vượt tồn kho (cộng dồn); SP phải đang bán; giá lấy từ DB, bỏ qua `UnitPrice` client; giỏ mở nhiều shop; `Quantity=0` khi cập nhật = xóa món.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN15-01 | UC | Thêm SP hợp lệ vào giỏ rỗng | Thành công |
| CN15-02 | AM | Chưa đăng nhập | 403 |
| CN15-03 | EP | Thiếu ProductId / Quantity | "Thông tin sản phẩm không hợp lệ!" |
| CN15-04 | BVA | Quantity 0 / -1 | Lỗi |
| CN15-05 | EG | Quantity 1.5 / `"abc"` / `true` | Lỗi |
| CN15-06 | ST | SP bị ẩn | "Sản phẩm không còn kinh doanh!" |
| CN15-07 | BVA | Quantity = tồn kho | OK |
| CN15-08 | BVA | Quantity = tồn + 1 | "Số lượng vượt tồn kho…" |
| CN15-09 | DT | Đã có 3 trong giỏ, thêm 3, tồn 5 | Từ chối (tổng 6 > 5) |
| CN15-10 | EG | Client gửi `UnitPrice=1`, DB 100000 | Giỏ lưu giá DB |
| CN15-11 | DT | Thêm SP shop khác | Được phép (giỏ nhiều shop) |
| CN15-12 | AM | Xem giỏ user khác | 403 |
| CN15-13 | EP | Xem giỏ chưa có item | `data=[]` |
| CN15-14 | BVA | Cập nhật Quantity = tồn kho | OK |
| CN15-15 | BVA | Cập nhật > tồn | Từ chối |
| CN15-16 | ST | Cập nhật Quantity = 0 | Xóa món |
| CN15-17 | EP | Cập nhật SP không có trong giỏ | Lỗi |
| CN15-18 | UC | Xóa 1 món tồn tại | Thành công |
| CN15-19 | EP | Xóa món không tồn tại | "Không tìm thấy sản phẩm trong giỏ!" |
| CN15-20 | ST | Xóa toàn bộ giỏ có dữ liệu | Giỏ rỗng |
| CN15-21 | EP | Xóa toàn bộ giỏ rỗng / chưa có cart | Lỗi rõ ràng |
| CN15-22 | AM | Xóa giỏ không ảnh hưởng user khác | Dữ liệu user khác giữ nguyên |

**Test đã có:** `tests/ui/test_149_169.py` TC-154–169, `test_170-189.py` TC-170–176, `test_239_269.py` TC-250; `tests/integration/test_customer_gio_hang_api.py`, `test_phase1_api_validate.py`, `test_phase2_cart_checkout_api.py`; `tests/unit/test_customer_gio_hang_bus.py`, `test_phase1_gio_hang_validate.py`, `test_gio_hang_bo_rang_buoc_1_shop.py`, `test_gio_hang_dao_store_id.py`; các file UI `test_xem_gio_hang*.py`, `test_them_san_pham_vao_gio_db.py`, `test_xoa_san_pham_khoi_gio_db.py`.

---

### CN-16 — Đặt hàng / checkout nhiều shop

**Nguồn:** `app.py:485`; `DonHangBus.tao_don_hang` (169), `_tinh_phi_ship_theo_store` (103), `_nhom_items_theo_shop` (127), `_doi_chieu_gia_va_kho` (247), `_tao_toan_bo_don` (304); `DonHangDao.tao_don_hang` (80), `lay_store_ids_cua_san_pham` (988), `lay_thong_tin_san_pham` (1033).
**Quy tắc:**
- Bắt buộc ReceiverName, ReceiverPhone, ShippingAddress; SĐT `^0\d{9}$`; tên ≤ 100; địa chỉ ≤ 500 và phải có ≥ 3 phần (số nhà, phường/xã, tỉnh).
- PaymentMethod ∈ {COD, Bank, Momo, VNPay}.
- Items list khác rỗng; Quantity nguyên > 0; ProductId hợp lệ.
- Giá/tổng/phí ship client gửi **bị bỏ qua**; server đọc DB.
- Mỗi shop 1 đơn; phí ship 25k cùng tỉnh, 40k khác tỉnh.
- All-or-nothing: 1 shop lỗi → không tạo đơn nào.
- Thành công chỉ xóa các món đã mua khỏi giỏ.
- Bank có hạn thanh toán 30 phút.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN16-01 | UC | 1 shop, đủ thông tin | 1 đơn, tồn kho giảm, giỏ xóa món đã mua |
| CN16-02 | UC | 2 shop | 2 đơn, đúng shop và tổng từng đơn |
| CN16-03 | AM | Chưa đăng nhập | 403 |
| CN16-04 | EP/DT | Thiếu tên / SĐT / địa chỉ | "Vui lòng điền đầy đủ thông tin người nhận hàng!" |
| CN16-05 | EP | SĐT sai | "Số điện thoại người nhận không hợp lệ!" |
| CN16-06 | BVA | Tên 100 / 101 | 100 OK, 101 lỗi |
| CN16-07 | BVA | Địa chỉ 500 / 501 | 500 OK, 501 lỗi |
| CN16-08 | EP | Địa chỉ < 3 phần | "Địa chỉ giao hàng phải gồm số nhà, phường/xã và tỉnh/thành phố!" |
| CN16-09 | EP/DT | PaymentMethod ngoài 4 giá trị | "Phương thức thanh toán không hợp lệ!" |
| CN16-10 | EP | Items rỗng / không phải list | "Giỏ hàng trống…" / không 500 |
| CN16-11 | BVA | Quantity 0 / -1 | "Số lượng sản phẩm không hợp lệ!" |
| CN16-12 | EG | Quantity 1.5 / `"abc"` | Lỗi, không 500 |
| CN16-13 | EP | ProductId rỗng/không phải số | "Thông tin sản phẩm không hợp lệ!" |
| CN16-14 | EG | Client gửi UnitPrice=1, SubTotal=1, Total=2 | Server ghi đè theo DB |
| CN16-15 | EG | SP không tồn tại | "Không tìm thấy sản phẩm …!" |
| CN16-16 | ST | SP bị ẩn trước checkout | "Sản phẩm '…' không còn kinh doanh!" |
| CN16-17 | BVA | Qty = tồn / tồn + 1 | OK / báo còn lại |
| CN16-18 | DT | 2 dòng cùng ProductId, tổng vượt tồn | Từ chối theo tổng |
| CN16-19 | DT | 2 shop, 1 shop hết hàng | Không tạo đơn nào (rollback) |
| CN16-20 | EP | Giỏ rỗng | "Giỏ hàng trống, vui lòng thêm sản phẩm!" |
| CN16-21 | UC | Cùng tỉnh shop | Phí 25.000đ |
| CN16-22 | UC | Khác tỉnh | Phí 40.000đ |
| CN16-23 | ST | Đơn Bank tạo xong | Trả `bank_expire_minutes=30` |
| CN16-24 | UC | Chỉ chọn 1 phần giỏ | Chỉ xóa món đã mua, giữ món chưa chọn |

**Test đã có:** `tests/ui/test_170-189.py` TC-177–186, `test_239_269.py` TC-251–254; `tests/integration/test_dat_hang_nhieu_shop.py`, `test_dat_hang_gio_moi.py`, `test_dat_hang_thong_bao_loi.py`, `test_customer_thanh_toan_api.py`, `test_phase2_cart_checkout_api.py`, `test_phase3_server_price_authority.py`; `tests/unit/test_don_hang_tach_don.py`, `test_customer_thanh_toan_bus.py`, `test_phase2_cart_checkout_bus.py`, `test_phase1_thanh_toan_bus.py`; `tests/integration/test_checkout_phi_ship_ui.py`.

---

### CN-17 — Lịch sử đơn / hóa đơn / xác nhận đã nhận

**Nguồn:** `app.py:563,581,592`; `DonHangBus.lay_don_hang_cua_toi` (345), `lay_hoa_don_cua_toi` (352), `xac_nhan_da_nhan_cua_customer` (401); `DonHangDao.lay_don_hang_cua_user` (359), `lay_chi_tiet_don_hang` (955), `cap_nhat_trang_thai` (402).

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN17-01 | UC | Khách xem lịch sử của mình | Chỉ đơn của mình, mới nhất trước |
| CN17-02 | AM | Xem lịch sử user khác | 403 |
| CN17-03 | EP | Chưa đăng nhập | 403 |
| CN17-04 | EP | Chưa có đơn | Mảng rỗng |
| CN17-05 | UC | Mở hóa đơn của mình | Đúng đơn, đúng items |
| CN17-06 | AM | Mở hóa đơn người khác | 403 "Bạn không có quyền xem hóa đơn này!" |
| CN17-07 | EP | Hóa đơn không tồn tại | "Không tìm thấy đơn hàng!" |
| CN17-08 | ST | Xác nhận đơn `Shipping` | → `Completed`, có thông báo |
| CN17-09 | ST | Xác nhận đơn Pending/Paid/Confirmed | Từ chối "chưa được giao" |
| CN17-10 | ST | Xác nhận đơn Completed/Cancelled | Từ chối |
| CN17-11 | AM | Xác nhận đơn người khác | 403 |
| CN17-12 | EP | Đơn không tồn tại | Lỗi |
| CN17-13 | UC | 2 đơn độc lập | Hóa đơn mỗi đơn chỉ trả đúng đơn đó |

**Test đã có:** `tests/ui/test_190_210.py` TC-187–194; `tests/integration/test_customer_lich_su_ho_so_api.py`, `test_don_hang_chi_tiet.py`, `test_hoa_don_nhieu_don.py`; `tests/unit/test_customer_lich_su_ho_so_bus.py`.

---

### CN-18 — Hủy đơn & thông báo

**Nguồn:** `app.py:603,615,623`; `DonHangBus.huy_don_hang_cua_customer` (364), `lay_thong_bao_cua_user` (521), `danh_dau_thong_bao_da_doc` (535); `DonHangDao.cap_nhat_trang_thai` (402), `tao_thong_bao` (1078), `lay_thong_bao_cua_user` (1102), `danh_dau_thong_bao_da_doc` (1132).
**Quy tắc:** khách chỉ hủy đơn của mình ở `Pending` hoặc `Paid`; `Paid` → báo hoàn tiền; không hủy Confirmed/Shipping/Completed/Cancelled; lỗi ghi trạng thái do cạnh tranh → báo tải lại; thông báo lỗi không làm hỏng hủy đơn.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN18-01 | ST | Hủy đơn Pending | → Cancelled |
| CN18-02 | ST | Hủy đơn Paid | → Cancelled + "hoàn tiền" |
| CN18-03 | ST | Hủy đơn Confirmed | "Đơn hàng đã được xác nhận, không thể hủy!" |
| CN18-04 | ST | Hủy đơn Shipping | "Đơn hàng đang được giao, không thể hủy!" |
| CN18-05 | ST | Hủy đơn Completed | "Đơn hàng đã hoàn thành…" |
| CN18-06 | ST | Hủy đơn Cancelled | "Đơn hàng đã được hủy trước đó!" |
| CN18-07 | AM | Hủy đơn người khác | 403 |
| CN18-08 | EP | Đơn không tồn tại / order_id không phải số | Lỗi, không 500 |
| CN18-09 | EG | Gửi `status` client | Bị bỏ qua |
| CN18-10 | EG | Đua trạng thái (2 request) | 1 thành công, 1 báo "vừa được thay đổi" |
| CN18-11 | UC | Sau hủy, xem thông báo | Có thông báo mới |
| CN18-12 | EP | Đánh dấu 1 thông báo | Chỉ thông báo đó đã đọc |
| CN18-13 | EP | Đánh dấu tất cả | Tất cả đã đọc, badge về 0 |
| CN18-14 | EG | `thong_bao_id="abc"` | "Thông báo không hợp lệ!" |
| CN18-15 | AM | Xem/đánh dấu thông báo user khác | Không lộ dữ liệu |
| CN18-16 | EG | Bảng thông báo lỗi | Hủy đơn vẫn thành công |

**Test đã có:** `tests/ui/test_211-238.py` TC-217/219/221–225; `tests/integration/test_phase3_huy_don_api.py`; `tests/unit/test_phase3_huy_don_bus.py`, `tests/ui/test_huy_don.py`, `tests/ui/test_them_san_pham_vao_gio_db.py` (một số case giỏ/hủy).

---

### CN-19 — Seller xem đơn & chuyển trạng thái

**Nguồn:** `app.py:907,916`; `DonHangBus.lay_don_hang_cua_seller` (598), `cap_nhat_trang_thai_cua_seller` (630); `DonHangDao.lay_don_hang_cua_seller` (676), `don_thuoc_store` (824), `lay_trang_thai` (734), `cap_nhat_trang_thai` (402).
**Ma trận trạng thái (DonHangBus.py:11):**
`Pending → Paid | Confirmed | Cancelled`; `Paid → Shipping | Cancelled`; `Confirmed → Shipping | Cancelled`; `Shipping → Completed | Cancelled`; `Completed`, `Cancelled` terminal.
**Quy tắc riêng:** Seller không được set `Completed` (chỉ khách); chỉ đơn Bank mới được `Paid`; đơn Bank Pending không được `Confirmed` trước khi `Paid`; Seller chỉ hủy `Pending`/`Paid`; ownership kiểm trước khi đọc trạng thái.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN19-01 | EP | Seller xem đơn shop mình | Chỉ đơn chứa SP shop mình |
| CN19-02 | AM | Seller xem đơn shop khác | Không lộ |
| CN19-03 | AM | Chưa đăng nhập / chưa có store | 403 |
| CN19-04 | ST | Pending → Confirmed (COD) | OK |
| CN19-05 | ST | Pending → Cancelled | OK |
| CN19-06 | ST | Confirmed → Shipping | OK |
| CN19-07 | ST | Confirmed → Cancelled | OK |
| CN19-08 | ST | Shipping → Completed | Từ chối (chỉ khách) |
| CN19-09 | ST | Shipping → Cancelled | OK (hủy khi đang giao) |
| CN19-10 | ST | Pending → Shipping (nhảy cóc) | "Chỉ được chuyển theo luồng…" |
| CN19-11 | ST | Completed/Cancelled đổi tiếp | "Trạng thái cuối không thể thay đổi!" |
| CN19-12 | EP | Status `"abc"` | "Trạng thái đơn hàng không hợp lệ!" |
| CN19-13 | EP | Order không tồn tại | Lỗi |
| CN19-14 | AM | Order thuộc shop khác | "Đơn hàng không thuộc gian hàng của bạn!" |
| CN19-15 | DT | Đơn COD set `Paid` | "Chỉ đơn chuyển khoản mới có trạng thái Đã thanh toán!" |
| CN19-16 | DT | Đơn Bank Pending set `Confirmed` | "Đơn chuyển khoản cần xác nhận đã nhận tiền trước!" |
| CN19-17 | DT | Seller hủy đơn Confirmed/Shipping | Chỉ được hủy Pending/Paid |
| CN19-18 | ST | Paid → Cancelled | OK + thông báo hoàn tiền |
| CN19-19 | EG | 2 request đổi trạng thái cùng lúc | 1 thắng, 1 báo tải lại |

**Test đã có:** `tests/ui/test_211-238.py` TC-212–227; `tests/integration/test_seller_don_hang_api.py`, `test_phase3_huy_don_api.py`; `tests/unit/test_seller_don_hang_bus.py`, `test_donhang_chuyen_trang_thai_bus.py`.

---

### CN-20 — Thống kê Seller

**Nguồn:** `app.py:931,940`; `DonHangBus.lay_thong_ke_cua_seller` (605), `lay_doanh_thu_seller_theo_thang` (617); `DonHangDao.lay_thong_ke_cua_seller` (847), `lay_doanh_thu_seller_theo_thang` (921).
**Quy tắc:** chỉ tính shop của Seller; không có dữ liệu → trả số 0 và 12 tháng; `year` rỗng → năm hiện tại; `year` không phải số → route trả 400 "Năm không hợp lệ!"; doanh thu chỉ tính đơn `Completed`, theo items của shop; đơn hủy vẫn có thể đếm vào tổng đơn nhưng không vào doanh thu.

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN20-01 | EP | Shop có dữ liệu | Đúng doanh thu, tổng đơn, top SP, đơn gần đây |
| CN20-02 | EP | Shop mới, không dữ liệu | Các số = 0, mảng rỗng |
| CN20-03 | AM | Seller A xem shop B | Không lộ dữ liệu |
| CN20-04 | AM | Chưa đăng nhập / chưa có store | 403 |
| CN20-05 | EP | Doanh thu 12 tháng | Luôn đủ 12 phần tử |
| CN20-06 | BVA | `year` không truyền | Dùng năm hiện tại |
| CN20-07 | EP | `year=2025` | Đúng năm |
| CN20-08 | EG | `year="abc"` | HTTP 400, "Năm không hợp lệ!" |
| CN20-09 | EP | Năm không có dữ liệu | 12 tháng = 0 |
| CN20-10 | DT | Đơn Cancelled | Không tính doanh thu |
| CN20-11 | DT | Đơn Pending/Shipping | Không tính doanh thu (chỉ Completed) |
| CN20-12 | oracle | Đơn gộp 2 shop | Chỉ tính phần items thuộc shop mình |
| CN20-13 | EG | Client gửi `total_amount` giả | Không ảnh hưởng thống kê |

**Test đã có:** `tests/ui/test_211-238.py` TC-228–238; `tests/integration/test_seller_thong_ke_shop_api.py`; `tests/unit/test_seller_thong_ke_shop_bus.py`, `test_phase3_doanh_thu_bus.py`; hộp trắng `test_5_ky_thuat.py::TestBranchThongKeSeller`, `TestPathDoanhThuTheoThang`.

---

### CN-21 — Job nền & hạ tầng DB

**Nguồn:** `app.py:976` (`_vong_lap_huy_don_het_han`), `984` (thread daemon); `DonHangBus.huy_don_bank_het_han` (487), `huy_don_do_khoa_seller` (470); `DonHangDao.huy_don_bank_het_han` (786), `huy_don_do_khoa_seller` (751); `back_end/DBconnection.py:71` (`execute` đổi `?` → `%s`), `120` (lastrowid), `152` (get_connection).

| Mã | Kỹ thuật | Đầu vào | Kỳ vọng |
|---|---|---|---|
| CN21-01 | ST | Đơn Bank Pending quá 30 phút | Tự hủy, hoàn kho, báo khách |
| CN21-02 | ST | Đơn Bank Pending chưa quá 30 phút | Không hủy |
| CN21-03 | DT | Đơn COD Pending quá 30 phút | Không hủy |
| CN21-04 | ST | Đơn Bank đã Paid/Shipping | Không tự hủy |
| CN21-05 | UC | Khóa Seller có đơn chưa giao | Hủy Pending/Paid/Confirmed/Shipping + báo khách |
| CN21-06 | EP | Không có đơn | Trả rỗng, không lỗi |
| CN21-07 | EG | Lỗi tạo thông báo | Nghiệp vụ chính vẫn thành công |
| CN21-08 | EG | Job ném exception | Thread bắt exception, không chết |
| CN21-09 | UNIT | `DBconnection.execute` với `?` | Chuyển thành `%s`, tham số giữ nguyên |
| CN21-10 | UNIT | `fetchone/fetchall/lastrowid` | Trả đúng dict/tuple |
| CN21-11 | EG | SQL lỗi | `rollback`, không treo connection |

**Test đã có:** `tests/integration/test_phase7_admin_account_management.py` (khóa Seller), `test_phase3_huy_don_api.py`; `tests/unit/test_don_hang_dao_lastrowid.py`, `test_mysql_dialect_static.py`, `test_chu…` (quy ước DB).
**Lưu ý:** job nền `_vong_lap_huy_don_het_han` và `huy_don_bank_het_han` **chưa có test trực tiếp** (xem mục 8).

---

## 5. MA TRẬN TRUY VẾT TC → CHỨC NĂNG (bộ `tests/ui`)

| Khoảng TC | File | Chức năng lớn |
|---|---|---|
| TC-005 | `test_con_thieu.py` | CN-02 Đăng ký |
| TC-014, 016–018, 020–021 | `test_con_thieu.py` | CN-03 Phiên/đăng nhập/đăng xuất |
| TC-027–028, 034 | `test_con_thieu.py` | CN-04 Hồ sơ/đổi MK |
| TC-037–039, 043–046, 048–049, 051–052 | `test_con_thieu.py` | CN-05/CN-06 Quyền, khóa, reset MK |
| TC-053–073 | `test_53_73.py` | CN-07 Quản lý tài khoản Quản lý |
| TC-074–094 | `test_74_94.py` | CN-08 Đăng ký/duyệt Seller |
| TC-095–106 | `test_95_106.py` | CN-09 Trang shop |
| TC-107–127 | `test_107_127.py` | CN-10 Danh mục |
| TC-128–137 | `test_128_148.py` | CN-11 Tìm kiếm/chi tiết SP |
| TC-138–148 | `test_128_148.py` | CN-12 Seller tạo/sửa SP |
| TC-149–153 | `test_149_169.py` | CN-12 Ẩn/hiện, sửa SP |
| TC-154–169 | `test_149_169.py` | CN-15 Giỏ hàng (thêm/xem/sửa/xóa) |
| TC-170–176 | `test_170-189.py` | CN-15 Giỏ hàng (xóa toàn bộ) |
| TC-177–186 | `test_170-189.py` | CN-16 Checkout |
| TC-187–189 | `test_170-189.py` | CN-17 Lịch sử đơn |
| TC-190–194 | `test_190_210.py` | CN-17 Hóa đơn/xác nhận |
| TC-195–205 | `test_190_210.py` | CN-13 Nhập hàng/lịch sử nhập |
| TC-206–211 | `test_190_210.py` | CN-14 Đổi giá |
| TC-212–227 | `test_211-238.py` | CN-19 Seller đơn/trạng thái |
| TC-228–238 | `test_211-238.py` | CN-20 Thống kê |
| TC-239–242 | `test_239_269.py` | CN-02/CN-04 UI đăng ký/hồ sơ |
| TC-243–250 | `test_239_269.py` | CN-11/CN-15 Lọc, sắp xếp, phân trang, giỏ |
| TC-251–254 | `test_239_269.py` | CN-16 Phí ship/phương thức thanh toán/ẩn SP |
| TC-255–257 | `test_239_269.py` | CN-08/CN-10 Đăng ký lần 2, danh mục, phí sàn |
| TC-258–260 | `test_239_269.py`, `test_login_ui.py` | CN-01/CN-05 Menu vai trò, modal, toast |
| TC-261–269 | `test_239_269.py`, `test_login_ui.py` | CN-09/CN-12/CN-13/CN-14 UI Seller, XSS |

**Các TC chưa thấy trong repo:** 001–004, 006–008, 010–013, 015, 019, 022–026, 029–033, 035–036, 040–042, 047, 050. Khả năng cao nằm trong file Excel ngoài repo hoặc là TC dự phòng. Cần đối chiếu `D:\Excel\Test_docs_completed1_TC_trung_Word.xlsx` trước khi kết luận thiếu.

---

## 6. BẢNG CHỌN KỸ THUẬT THEO LOẠI CHỨC NĂNG (tóm tắt để báo cáo)

| Loại chức năng | Kỹ thuật bắt buộc | Kỹ thuật bổ sung |
|---|---|---|
| Form đăng ký/đăng nhập/hồ sơ | EP, BVA, DT | EG, PW |
| Phân quyền | AM, DT | EG (giả mạo role/ID) |
| CRUD danh mục/sản phẩm | EP, BVA, DT | AM, EG |
| Giỏ hàng | EP, BVA, ST | DT (cộng dồn tồn), AM |
| Checkout | UC, DT, ST | EP, BVA, EG, oracle tính tiền |
| Trạng thái đơn | ST, DT | EG (đua trạng thái), AM |
| Thống kê/doanh thu | EP, oracle số học | BVA (năm, tháng), DT (trạng thái đơn) |
| Duyệt Seller | ST, DT | PW (2 phiên), AM, BVA |
| Giao diện | UI, UC | EG (XSS), PW (vai trò) |
| Job nền | ST | EG, UNIT |

---

## 7. HỘP TRẮNG (sau hộp đen)

### 7.1 Năm kỹ thuật trong `tests/ui/test_5_ky_thuat.py`

| Kỹ thuật | Hàm/hàm được test | Test | Số case |
|---|---|---|---|
| Statement | `SanPhamBus.lay_theo_id` | `test_TCSP01_thieu_id`, `TCSP02_tim_thay`, `TCSP03_khong_tim_thay` | 3 |
| Decision | `DanhMucBus.xoa_category` | `TCDM01`–`TCDM05` | 5 |
| Branch | `DonHangBus.lay_thong_ke_cua_seller` | `TCTK01`–`TCTK03` | 3 |
| Path | `DonHangBus.lay_doanh_thu_seller_theo_thang` | `TCDT01`–`TCDT05` (P1–P5) | 5 |
| Data flow | `GianHangBus.cap_nhat_trang_shop` | `TCGH01`–`TCGH11` (P1–P11) | 11 |
| **Tổng** | | | **27** |

**Nguồn:** `tests/ui/test_5_ky_thuat.py` (dòng 1–236). File dùng `MagicMock` thay DAO, `__new__` bỏ qua `__init__` để không kết nối DB.

### 7.2 Trace động data-flow

`tests/ui/test_trace.py` chạy lại 10 case `TCGH01–TCGH10`, dùng `sys.settrace` ghi lại đường đi nút `1–15` và giá trị `tn` trước mỗi nút; xuất `tests/ui/trace_report.md`. Đây là bằng chứng cho mục data-flow trong báo cáo.

### 7.3 Unit test theo tầng (mock DAO)

| Nhóm | File tiêu biểu | Chức năng |
|---|---|---|
| User | `test_user_bus_dang_nhap.py`, `test_user_bus_gate_quyen.py`, `test_user_bus_cap_nhat_ho_so.py`, `test_user_bus_tao_quan_ly.py`, `test_user_bus_vai_tro.py`, `test_khoa_tai_khoan_bus.py`, `test_cap_lai_mat_khau_bus.py`, `test_admin_quan_ly_bus.py` | CN-02–CN-07 |
| Danh mục | `test_danh_muc_bus.py` | CN-10 |
| Sản phẩm | `test_seller_san_pham_bus.py`, `test_phase4_product_bus.py`, `test_phase4_price_bus.py`, `test_phase4_stock_bus.py` | CN-11–CN-14 |
| Giỏ hàng | `test_customer_gio_hang_bus.py`, `test_phase1_gio_hang_validate.py`, `test_gio_hang_bo_rang_buoc_1_shop.py`, `test_gio_hang_dao_store_id.py` | CN-15 |
| Đơn hàng | `test_customer_thanh_toan_bus.py`, `test_don_hang_tach_don.py`, `test_donhang_chuyen_trang_thai_bus.py`, `test_seller_don_hang_bus.py`, `test_phase3_huy_don_bus.py`, `test_phase3_doanh_thu_bus.py` | CN-16–CN-20 |
| Hạ tầng/SQL | `test_don_hang_dao_lastrowid.py`, `test_mysql_dialect_static.py`, `test_quy_uoc_cleanup.py` | CN-21 |
| Tĩnh/kiến trúc | `test_customer_static.py`, `test_seller_static.py`, `test_phase4_static.py`, `test_phase3_static.py`, `test_phase2_cart_checkout_static.py`, `test_phase8_security_hardening.py` | Kiểm tra mã nguồn/JS/HTML |

---

## 8. KHOẢNG TRỐNG & KHUYẾN NGHỊ

> Kế hoạch bổ sung để phủ đủ 21/21 chức năng, phân công 1 kỹ thuật/chức năng và dùng đủ 7 kỹ thuật: xem `docs/KE_HOACH_KIEM_THU_21_CHUC_NANG.md`.

1. **Job nền tự hủy đơn Bank** (`_vong_lap_huy_don_het_han`, `huy_don_bank_het_han`) chưa có test trực tiếp. Nên thêm unit test với DAO giả + kiểm tra `phut=30`, chỉ hủy `Pending` + `Bank`, hoàn kho, tạo thông báo.
2. **Thiếu TC UI cho DBconnection**: có unit test gián tiếp qua DAO nhưng nên thêm test chuyển `?` → `%s`, rollback, lastrowid.
3. **Các TC số còn trống** (001–004, 006–008, 010–013, 015, 019, 022–026, 029–033, 035–036, 040–042, 047, 050) cần đối chiếu file Excel ngoài repo; nếu file Excel không có thì nên bổ sung vào `tests/ui/`.
4. **Hard-code đường dẫn Excel** `D:\Excel\Test_docs_completed1_TC_trung_Word.xlsx` trong `tests/ui/conftest.py:13` làm test phụ thuộc máy cá nhân; nên đưa vào biến môi trường.
5. **`pytest.ini` đặt `addopts = --headed --slowmo 300`** nên `pytest` mặc định mở trình duyệt; khi chạy CI nên override `-p no:cacheprovider` và bỏ headed, hoặc tách marker `ui`.
6. **Mật khẩu đang plaintext** (đã ghi nhận trong `specs/001-role-refactor/spec.md`); không phải lỗi kiểm thử nhưng cần nêu trong phần hạn chế.
7. **Một số test UI yêu cầu DB thật + server đang chạy**; nên ghi rõ điều kiện tiên quyết trong báo cáo.

---

## 9. ĐẶC TẢ YÊU CẦU CHỨC NĂNG

> Phần này bổ sung mô tả chức năng, bảng **BRD** (yêu cầu nghiệp vụ) và bảng **TRD** (yêu cầu kỹ thuật) cho 21 chức năng ở mục 3. Mã `CN-xx` dùng thống nhất với mục 3–4; mã `BR-xx` / `TR-xx` dùng để truy vết sang thiết kế test.
> **Ưu tiên:** Must = bắt buộc; Should = nên có; Could = mở rộng.

### 9.1 Mô tả chức năng

| Mã | Chức năng | Mô tả nghiệp vụ | Actor | Tiền điều kiện | Hậu điều kiện |
|---|---|---|---|---|---|
| CN-01 | Trang chủ & khởi động | Tải giao diện SPA, khôi phục phiên đăng nhập, hiển thị menu theo vai trò | Tất cả | Server và DB sẵn sàng | Giao diện đúng vai trò, không lỗi console |
| CN-02 | Đăng ký khách hàng | Tạo tài khoản Customer mới bằng tên, SĐT, username, mật khẩu | Khách | Chưa đăng nhập, username chưa tồn tại | User active, vai trò Customer, đăng nhập được |
| CN-03 | Đăng nhập / phiên / đăng xuất | Xác thực thông tin, tạo phiên, trả hồ sơ phiên, đăng xuất | Tất cả | Tài khoản tồn tại, không bị khóa | Có/không có session; tài khoản khóa bị chặn |
| CN-04 | Hồ sơ & đổi mật khẩu | Cập nhật thông tin cá nhân và đổi mật khẩu | Đã đăng nhập | Đúng chủ tài khoản | Dữ liệu được trim, mật khẩu mới có hiệu lực |
| CN-05 | Phân quyền theo vai trò | Kiểm tra quyền trên từng endpoint theo vai trò lấy từ session | Admin, Quản lý, Seller, Customer | Đã đăng nhập | 403 nếu không đủ quyền |
| CN-06 | Khóa/mở khóa & cấp lại mật khẩu | Quản lý/Admin khóa, mở khóa, cấp lại mật khẩu theo cấp bậc | Admin, Quản lý | Actor đủ quyền, target hợp lệ | Trạng thái đổi, phiên bị chặn, mật khẩu mới |
| CN-07 | Quản lý tài khoản Quản lý | Admin CRUD tài khoản vai trò Quản lý | Admin | Đã đăng nhập Admin | Tạo/sửa/xóa Quản lý, không đụng Admin |
| CN-08 | Đăng ký & duyệt người bán | Khách gửi hồ sơ mở shop, Quản lý duyệt hoặc từ chối | Khách, Quản lý | Hồ sơ đầy đủ, chưa có yêu cầu chờ | Store mở, user thành Seller |
| CN-09 | Trang shop của Seller | Seller xem/cập nhật thông tin shop; hệ thống trả tỉnh của shop để tính ship | Seller, hệ thống | Có store | Thông tin cập nhật, dữ liệu sạch XSS |
| CN-10 | Danh mục sản phẩm | Đọc công khai; Quản lý CRUD danh mục và phí sàn | Công khai, Quản lý | — | Danh mục hợp lệ, không xóa khi còn sản phẩm |
| CN-11 | Tìm kiếm / lọc / chi tiết sản phẩm | Tìm, lọc, xem chi tiết sản phẩm đang bán | Công khai | — | Chỉ trả sản phẩm đang hoạt động |
| CN-12 | Seller quản lý sản phẩm | Tạo, sửa, ẩn/hiện, tìm sản phẩm trong shop mình | Seller | Có store | Sản phẩm thuộc đúng shop |
| CN-13 | Nhập hàng / tồn kho | Nhập tồn theo phiếu, nhập nhiều dòng, tạo mới + nhập | Seller | Sản phẩm thuộc shop | Tồn tăng, có lịch sử nhập |
| CN-14 | Đổi giá / khuyến mãi | Đổi giá bán, giá gốc, giá khuyến mãi | Seller | Sản phẩm thuộc shop | Giá và % giảm đúng |
| CN-15 | Giỏ hàng | Thêm/xem/sửa/xóa món, kiểm tồn, giỏ nhiều shop | Customer | Đã đăng nhập | Giỏ chính xác theo dữ liệu DB |
| CN-16 | Đặt hàng / checkout nhiều shop | Validate người nhận, tách đơn theo shop, tính phí ship, trừ kho | Customer | Giỏ có món | Đơn tạo, kho giảm, giỏ cập nhật |
| CN-17 | Lịch sử đơn / hóa đơn | Xem đơn, hóa đơn của mình và xác nhận đã nhận | Customer | Có đơn | Đơn Shipping chuyển Completed |
| CN-18 | Hủy đơn & thông báo | Hủy đơn Pending/Paid; nhận và đánh dấu thông báo | Customer | Đơn của mình | Đơn Cancelled, có thông báo |
| CN-19 | Seller xem đơn & chuyển trạng thái | Xem đơn của shop và chuyển trạng thái theo luồng | Seller | Đơn thuộc shop | Trạng thái hợp lệ |
| CN-20 | Thống kê Seller | Xem tổng quan và doanh thu 12 tháng | Seller | Có store | Số liệu đúng, chỉ tính đơn Completed |
| CN-21 | Job nền & hạ tầng DB | Tự hủy đơn Bank quá hạn; wrapper kết nối DB | Hệ thống | Server đang chạy | Đơn hủy đúng, kết nối an toàn |

### 9.2 BẢNG BRD — YÊU CẦU NGHIỆP VỤ

| Mã | Nhóm | Yêu cầu nghiệp vụ | Mô tả / tiêu chí chấp nhận | Actor | Ưu tiên |
|---|---|---|---|---|---|
| BR-01 | Tài khoản | Đăng ký khách hàng | Khách tạo tài khoản Customer bằng tên, SĐT, username, mật khẩu. AC: username chưa tồn tại; mật khẩu ≥ 6 ký tự; SĐT 10 số bắt đầu bằng 0; tài khoản tạo ra có vai trò Customer và đăng nhập được | Khách | Must |
| BR-02 | Tài khoản | Đăng nhập | Xác thực username/mật khẩu và tạo phiên. AC: sai thông tin bị từ chối; tài khoản bị khóa không đăng nhập được; phiên trả đúng vai trò | Tất cả | Must |
| BR-03 | Tài khoản | Đăng xuất & phiên | Đăng xuất xóa phiên; API phiên phản ánh trạng thái đăng nhập. AC: sau đăng xuất API bảo vệ trả 403; đăng xuất lặp lại vẫn an toàn | Tất cả | Must |
| BR-04 | Tài khoản | Hồ sơ cá nhân | Xem/cập nhật tên, SĐT, địa chỉ của chính mình. AC: dữ liệu được trim; SĐT hợp lệ nếu có; không sửa được hồ sơ người khác | Đã đăng nhập | Must |
| BR-05 | Tài khoản | Đổi mật khẩu | Đổi mật khẩu khi biết mật khẩu cũ. AC: mật khẩu cũ sai bị từ chối; mật khẩu mới ≥ 6 và khác mật khẩu cũ; mật khẩu mới có hiệu lực ngay | Đã đăng nhập | Must |
| BR-06 | Phân quyền | Ma trận quyền 4 vai trò | Mỗi endpoint chỉ cho vai trò phù hợp. AC: khách/customer/seller/quản lý/admin được đúng quyền; gửi role giả trong body không nâng quyền; tài khoản bị khóa bị chặn | Hệ thống | Must |
| BR-07 | Tài khoản | Khóa/mở khóa tài khoản | Quản lý khóa Seller/Customer; Admin khóa Quản lý/Seller/Customer. AC: không tự khóa; không khóa Admin; giữ ít nhất 1 Quản lý hoạt động; user bị khóa không đăng nhập/không dùng API | Admin, Quản lý | Must |
| BR-08 | Tài khoản | Cấp lại mật khẩu | Quản lý/Admin cấp mật khẩu mới theo cấp bậc. AC: mật khẩu mới ≥ 6 ký tự; user bị khóa vẫn giữ trạng thái khóa; không cấp cho Admin | Admin, Quản lý | Must |
| BR-09 | Tài khoản | Quản lý tài khoản Quản lý | Admin CRUD tài khoản Quản lý. AC: không tạo/sửa/xóa Admin; username duy nhất; mật khẩu ≥ 6; danh sách không trả mật khẩu | Admin | Must |
| BR-10 | Seller | Đăng ký mở shop | Khách gửi hồ sơ shop. AC: tên shop/SĐT/danh mục/địa chỉ hợp lệ; hồ sơ cá nhân đủ CMND/CCCD 9 hoặc 12 số; chặn khi đang chờ duyệt hoặc đã là Seller | Khách | Must |
| BR-11 | Seller | Duyệt/từ chối Seller | Quản lý xử lý yêu cầu mở shop. AC: duyệt mở store và đổi vai trò; từ chối bắt buộc lý do; 2 phiên cùng duyệt chỉ 1 thành công | Quản lý | Must |
| BR-12 | Seller | Trang shop | Seller xem/cập nhật tên, giới thiệu, thâm niên. AC: tên ≤ 150, giới thiệu ≤ 500, thâm niên 0–100; tên không trùng; nội dung được làm sạch XSS | Seller | Must |
| BR-13 | Danh mục | Quản lý danh mục | Đọc công khai; Quản lý CRUD danh mục. AC: tên ≤ 100 và không trùng; phí sàn 0–50; không xóa danh mục còn sản phẩm | Công khai, Quản lý | Must |
| BR-14 | Sản phẩm | Tìm kiếm & chi tiết | Khách tìm/lọc/xem chi tiết sản phẩm đang bán. AC: chỉ trả sản phẩm active; lọc theo từ khóa/danh mục/khoảng giá; giá không âm và min ≤ max | Công khai | Must |
| BR-15 | Sản phẩm | Seller quản lý sản phẩm | Seller tạo/sửa/ẩn/hiện sản phẩm trong shop. AC: tên ≤ 200, giá > 0, giá gốc > giá bán, tồn ≥ 0; không trùng tên trong shop; chỉ thao tác sản phẩm shop mình | Seller | Must |
| BR-16 | Kho | Nhập hàng | Seller nhập tồn theo phiếu hoặc tạo mới + nhập. AC: số lượng nguyên > 0, giá nhập ≥ 0; gộp dòng trùng; cả phiếu atomic; có lịch sử nhập | Seller | Must |
| BR-17 | Giá | Giá & khuyến mãi | Seller đổi giá bán/giá gốc/giá khuyến mãi. AC: giá khuyến mãi < giá gốc; % giảm do server tính; tắt khuyến mãi trả giá gốc và xóa giá cũ | Seller | Must |
| BR-18 | Giỏ hàng | Giỏ hàng | Customer thêm/xem/sửa/xóa món. AC: số lượng nguyên > 0; không vượt tồn (cộng dồn); giá lấy từ DB; giỏ chứa nhiều shop; số lượng 0 khi cập nhật là xóa món | Customer | Must |
| BR-19 | Đơn hàng | Đặt hàng | Customer đặt hàng từ giỏ. AC: thông tin người nhận hợp lệ; mỗi shop 1 đơn; tổng tiền và tồn do server quyết định; 1 shop lỗi thì không tạo đơn nào | Customer | Must |
| BR-20 | Đơn hàng | Phí vận chuyển | Tính phí theo tỉnh của shop và người nhận. AC: cùng tỉnh 25.000đ, khác tỉnh 40.000đ; phí client gửi bị bỏ qua | Hệ thống | Must |
| BR-21 | Đơn hàng | Lịch sử & hóa đơn | Customer xem đơn và hóa đơn của mình. AC: chỉ thấy dữ liệu của mình; hóa đơn đúng items và tổng tiền | Customer | Must |
| BR-22 | Đơn hàng | Xác nhận đã nhận | Customer xác nhận khi đơn đang giao. AC: chỉ Shipping chuyển Completed; trạng thái khác bị từ chối | Customer | Must |
| BR-23 | Đơn hàng | Hủy đơn | Customer hủy đơn Pending/Paid. AC: đơn Paid báo hoàn tiền; Confirmed/Shipping/Completed/Cancelled không hủy được; đua trạng thái chỉ 1 request thắng | Customer | Must |
| BR-24 | Thông báo | Thông báo trong ứng dụng | Hệ thống tạo thông báo khi đơn đổi trạng thái. AC: có danh sách, đánh dấu đã đọc 1 hoặc tất cả; không lộ thông báo người khác | Customer, Seller | Should |
| BR-25 | Đơn hàng | Seller xử lý đơn | Seller xem đơn shop mình và chuyển trạng thái. AC: đúng ma trận trạng thái; không set Completed; chỉ đơn Bank mới Paid; đơn Bank Pending chưa Confirmed | Seller | Must |
| BR-26 | Thống kê | Thống kê Seller | Xem tổng quan và doanh thu 12 tháng. AC: chỉ tính đơn Completed; đúng phần items của shop; không có dữ liệu trả 0 | Seller | Should |
| BR-27 | Vận hành | Tự hủy đơn Bank quá hạn | Job nền hủy đơn Bank Pending quá 30 phút. AC: hoàn kho, tạo thông báo; không đụng COD/đơn đã thanh toán | Hệ thống | Must |

### 9.3 BẢNG TRD — YÊU CẦU KỸ THUẬT

| Mã | Hạng mục | Yêu cầu kỹ thuật | Ngưỡng / ràng buộc | Nơi thực thi | Kiểm chứng |
|---|---|---|---|---|---|
| TR-01 | Định danh | Lấy user từ `session['user_id']`, bỏ qua `UserId`/`Role`/`StoreId` do client gửi | Bắt buộc với mọi API nghiệp vụ | `app.py` `_active_user`; `UserBus.kiem_tra_*` | CN-05, CN-08–15; TC-037–039 |
| TR-02 | Phân quyền | Gate vai trò trước khi gọi BUS, trả 403 nếu thiếu quyền | 4 vai trò + khách | `app.py` route; `UserBus` gates | `test_phan_quyen_*` |
| TR-03 | Tài khoản khóa | Chặn request nếu trạng thái khác `active` | Mọi endpoint có gate | `UserBus.kiem_tra_nguoi_dung_hoat_dong` | CN05-14 |
| TR-04 | Validate chuỗi | Trim, kiểm rỗng, kiểm độ dài trước khi lưu | Tên ≤ 100/200; tên shop ≤ 150; mô tả ≤ 500/1000; địa chỉ ≤ 255/500 | `UserBus`, `GianHangBus`, `SanPhamBus`, `DanhMucBus` | Các case BVA mục 4 |
| TR-05 | Validate số | Ép kiểu, chặn NaN/Infinity/âm và số thực sai chỗ | Giá > 0; tồn ≥ 0; phí sàn 0–50; thâm niên 0–100; số lượng nguyên > 0 | Các BUS | Các case EG mục 4 |
| TR-06 | Số điện thoại | Regex `^0\d{9}$` | 10 số, bắt đầu bằng 0 | `UserBus`, `GianHangBus`, `DonHangBus` | CN02-05/06, CN16-05 |
| TR-07 | CMND/CCCD | Chỉ chấp nhận 9 hoặc 12 chữ số | Không chữ, không khoảng trắng | `validation.py:validate_national_id` | CN08-10/11 |
| TR-08 | Mật khẩu | Tối thiểu 6 ký tự; hiện lưu plaintext | Đề xuất hash (nợ kỹ thuật) | `UserBus`, `UserDao` | CN-08, CN-09 |
| TR-09 | Giá & tồn | Server đọc DB, bỏ qua giá/tổng tiền client gửi | Bắt buộc | `GioHangBus`, `DonHangBus` | CN15-10, CN16-14 |
| TR-10 | Transaction | Checkout trong 1 transaction, rollback toàn bộ nếu lỗi | All-or-nothing | `DonHangDao.tao_don_hang`, `DBconnection` | CN16-19 |
| TR-11 | Tách đơn | Nhóm items theo `StoreId`, mỗi shop 1 đơn | Không gộp đơn khác shop | `DonHangBus._nhom_items_theo_shop` | CN16-02 |
| TR-12 | Phí ship | 25.000đ cùng tỉnh, 40.000đ khác tỉnh | So sánh tỉnh shop và tỉnh người nhận | `DonHangBus._tinh_phi_ship_theo_store` | CN16-21/22 |
| TR-13 | Trạng thái đơn | Ma trận chuyển trạng thái; Completed/Cancelled là trạng thái cuối | `DonHangBus.py:11` | `DonHangBus` | CN-18, CN-19 |
| TR-14 | Quy tắc Bank | Chỉ đơn Bank mới set Paid; Bank Pending chưa Confirmed; hạn thanh toán 30 phút | Bắt buộc | `DonHangBus` | CN19-15/16, CN16-23 |
| TR-15 | Ownership | Seller chỉ thao tác store mình; customer chỉ dữ liệu mình | So khớp session | BUS + DAO | CN12-11, CN17-02 |
| TR-16 | Chống IDOR | So `user_id` trên URL với session | Trả 403 | `app.py:216` | CN05-15 |
| TR-17 | SQL injection | Truy vấn tham số hóa; wrapper đổi `?` thành `%s` | Không nối chuỗi SQL | `DBconnection.execute` | CN21-09 |
| TR-18 | XSS | Làm sạch tên/giới thiệu shop | Loại `<script>`, `onerror=`, `javascript:` | `GianHangBus` | CN09-11, TC-269 |
| TR-19 | Response | JSON `{status, message, data}`; dùng 200/400/403/404 | Không trả 500 với input sai | `app.py` | Toàn bộ case EG |
| TR-20 | Lỗi & rollback | Bắt exception, rollback, trả lỗi nghiệp vụ | Không treo connection | `DBconnection`, BUS | CN21-11 |
| TR-21 | Duy nhất | Username, tên danh mục, tên shop, tên sản phẩm trong store | So khớp không phân biệt hoa/thường với sản phẩm/shop | DAO `kiem_tra_*` | CN07-02, CN10-06, CN12-08 |
| TR-22 | Đồng thời | Duyệt Seller/đổi trạng thái dùng cập nhật có điều kiện | 1 request thắng, còn lại báo tải lại | DAO | CN08-20, CN18-10 |
| TR-23 | Job nền | Thread daemon, chạy theo chu kỳ, bắt exception | Không chết thread | `app.py:976` | CN-21 |
| TR-24 | Giới hạn truy vấn | `ids` ≤ 50 phần tử; `top` mặc định 10 | Chống tải nặng | `GianHangBus.lay_tinh_cac_shop`, `SanPhamBus` | CN09-15, CN11-16 |
| TR-25 | Cấu hình | Thông tin DB lấy từ biến môi trường, không hard-code | `DBconnection.py` | — | `test_mysql_dialect_static.py` |
| TR-26 | Kiểm thử | Unit mock DAO; integration fake DAO; UI Playwright + DB thật | 3 tầng | `tests/unit`, `tests/integration`, `tests/ui` | Mục 5, mục 7 |

### 9.4 Ánh xạ BR → CN → TR

| BR | CN | TR liên quan |
|---|---|---|
| BR-01 | CN-02 | TR-01, TR-04, TR-05, TR-06, TR-08, TR-19 |
| BR-02, BR-03 | CN-03 | TR-01, TR-02, TR-03, TR-19 |
| BR-04, BR-05 | CN-04 | TR-01, TR-04, TR-05, TR-06, TR-08 |
| BR-06 | CN-05 | TR-01, TR-02, TR-03, TR-15, TR-16 |
| BR-07, BR-08 | CN-06 | TR-02, TR-03, TR-08, TR-15 |
| BR-09 | CN-07 | TR-02, TR-08, TR-21 |
| BR-10, BR-11 | CN-08 | TR-01, TR-04, TR-06, TR-07, TR-21, TR-22 |
| BR-12 | CN-09 | TR-04, TR-18, TR-24 |
| BR-13 | CN-10 | TR-02, TR-04, TR-05, TR-21 |
| BR-14 | CN-11 | TR-04, TR-05, TR-24 |
| BR-15 | CN-12 | TR-01, TR-04, TR-05, TR-15, TR-21 |
| BR-16 | CN-13 | TR-01, TR-04, TR-05, TR-10 |
| BR-17 | CN-14 | TR-04, TR-05, TR-15 |
| BR-18 | CN-15 | TR-01, TR-03, TR-09, TR-15 |
| BR-19, BR-20 | CN-16 | TR-01, TR-04, TR-05, TR-06, TR-09, TR-10, TR-11, TR-12, TR-14 |
| BR-21, BR-22 | CN-17 | TR-01, TR-13, TR-15, TR-16 |
| BR-23, BR-24 | CN-18 | TR-01, TR-13, TR-15, TR-19, TR-22 |
| BR-25 | CN-19 | TR-13, TR-14, TR-15, TR-22 |
| BR-26 | CN-20 | TR-15, TR-24 |
| BR-27 | CN-21 | TR-13, TR-20, TR-23 |

---

## 10. LỆNH CHẠY

```powershell
# 1. Cài đặt
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. DB (một lần)
mysql -u root -p --default-character-set=utf8mb4 < Database/schema_mysql.sql
mysql -u root -p --default-character-set=utf8mb4 PobbyDB < Database/seed_demo_mysql.sql

# 3. Chạy server cho test UI
python app.py

# 4. Hộp đen API + unit (không cần browser)
pytest tests/unit/ -q
pytest tests/integration/ -q

# 5. Hộp đen UI (cần server + Playwright + Excel)
pytest tests/ui/ -q

# 6. Hộp trắng 5 kỹ thuật + trace
pytest tests/ui/test_5_ky_thuat.py -q
pytest tests/ui/test_trace.py -q -s

# 7. Kiểm tra cú pháp
python -m compileall -q app.py back_end
node --check static/js/main.js
git diff --check
```

**Kết quả regression hiện ghi nhận trong repo:** `617 passed`, `0 failed`, `0 errors` (`README.md:44`, `docs/TESTING.md:5`). Con số này là của bộ unit + integration; bộ `tests/ui` chạy riêng với server/DB thật.

---

## 11. TÓM TẮT 1 TRANG

- **21 chức năng lớn**, trải trên **63 route handler** trong `app.py`, **7 BUS**, **7 DAO**, 1 lớp hạ tầng DB, 1 giao diện SPA.
- **Hộp đen trước:** dùng EP + BVA + DT + ST + UC + AM + EG + PW + UI; mỗi chức năng đều có bảng case ở mục 4.
- **Bộ hộp đen mạnh nhất:** `tests/ui/` với **TC-005 → TC-269**, chia theo file 53–73, 74–94, 95–106, 107–127, 128–148, 149–169, 170–189, 190–210, 211–238, 239–269.
- **Bộ hộp đen API:** `tests/integration/` (fake DAO) phủ quyền, checkout, trạng thái, phase 1–8.
- **Hộp trắng sau:** `tests/ui/test_5_ky_thuat.py` (27 case, 5 kỹ thuật) + `tests/ui/test_trace.py` (trace 10 đường) + `tests/unit/` (mock DAO).
- **Điểm cần bổ sung:** job nền hủy đơn Bank, DBconnection, các TC còn trống, cấu hình Excel/headed.
