"""Kiểm thử hộp trắng – 26 test case (5 kỹ thuật), dùng DAO giả lập (mock).

Chạy: pytest -v test_whitebox.py
Các hàm dưới test được chép nguyên logic từ file Whitebox_test_1.
Nếu project thật có sẵn các lớp Bus, xóa phần "CODE DƯỚI TEST" và import lớp thật.
"""
from unittest.mock import MagicMock
import pytest
from datetime import datetime


# ============================ IMPORT LỚP THẬT ============================
from back_end.BUS import SanPhamBus, DanhMucBus, DonHangBus, GianHangBus

# import module -> lấy lớp cùng tên bên trong (giữ nguyên cách bạn đang dùng)
SanPhamBus = SanPhamBus.SanPhamBus
DanhMucBus = DanhMucBus.DanhMucBus
DonHangBus = DonHangBus.DonHangBus
GianHangBus = GianHangBus.GianHangBus

# Tên thuộc tính chứa DAO trong từng lớp thật. MỞ FILE BUS RA KIỂM TRA __init__
# (ví dụ self.dao = SanPhamDAO() hay self._dao = ...) rồi sửa cho khớp.
DAO_ATTR = {
    SanPhamBus: "dao",
    DanhMucBus: "dao",
    DonHangBus: "dao",
    GianHangBus: "dao",
}


def _tao(cls, dao=None):
    """Tạo đối tượng Bus thật, bỏ qua __init__ (tránh kết nối DB), gắn DAO giả."""
    bus = cls.__new__(cls)
    setattr(bus, DAO_ATTR[cls], dao if dao is not None else MagicMock())
    return bus


# ============================ 1. STATEMENT COVERAGE ============================
class TestStatementLayTheoId:
    def test_TCSP01_thieu_id(self):
        dao = MagicMock()
        r = _tao(SanPhamBus, dao).lay_theo_id(None)
        assert r == {"status": False, "message": "Thiếu ID sản phẩm!"}
        dao.lay_theo_id.assert_not_called()

    def test_TCSP02_tim_thay(self):
        sp = {"id": 1, "ten": "Áo"}
        dao = MagicMock()
        dao.lay_theo_id.return_value = sp
        r = _tao(SanPhamBus, dao).lay_theo_id(1)
        assert r == {"status": True, "data": sp}

    def test_TCSP03_khong_tim_thay(self):
        dao = MagicMock()
        dao.lay_theo_id.return_value = None
        r = _tao(SanPhamBus, dao).lay_theo_id(999)
        assert r == {"status": False, "message": "Không tìm thấy sản phẩm!"}


# ============================ 2. DECISION COVERAGE ============================
class TestDecisionXoaCategory:
    def test_TCDM01_thieu_id(self):
        r = _tao(DanhMucBus).xoa_category(None)
        assert r["status"] is False and r["message"] == "Thiếu ID danh mục!"

    def test_TCDM02_dem_none(self):
        dao = MagicMock()
        dao.dem_san_pham.return_value = None
        r = _tao(DanhMucBus, dao).xoa_category(99)
        assert r["status"] is False and r["message"] == "Không tìm thấy danh mục!"
        dao.xoa.assert_not_called()

    def test_TCDM03_con_san_pham(self):
        dao = MagicMock()
        dao.dem_san_pham.return_value = 3
        r = _tao(DanhMucBus, dao).xoa_category(1)
        assert r["status"] is False
        assert r["message"].startswith("Danh mục đang có sản phẩm, không thể xóa!")
        dao.xoa.assert_not_called()

    def test_TCDM04_xoa_thanh_cong(self):
        dao = MagicMock()
        dao.dem_san_pham.return_value = 0
        dao.xoa.return_value = True
        r = _tao(DanhMucBus, dao).xoa_category(2)
        assert r == {"status": True, "message": "Đã xóa danh mục thành công!"}

    def test_TCDM05_xoa_that_bai(self):
        dao = MagicMock()
        dao.dem_san_pham.return_value = 0
        dao.xoa.return_value = False
        r = _tao(DanhMucBus, dao).xoa_category(3)
        assert r == {"status": False, "message": "Không tìm thấy danh mục!"}


# ============================ 3. BRANCH COVERAGE ============================
class TestBranchThongKeSeller:
    def test_TCTK01_thieu_store_id(self):
        r = _tao(DonHangBus).lay_thong_ke_cua_seller(None)
        assert r == {"status": False, "message": "Thiếu store_id!", "data": {}}

    def test_TCTK02_dao_co_du_lieu(self):
        dao = MagicMock()
        dao.lay_thong_ke_cua_seller.return_value = {"doanh_thu": 1000, "tong_don": 4}
        r = _tao(DonHangBus, dao).lay_thong_ke_cua_seller(5)
        assert r["status"] is True
        assert r["data"]["doanh_thu"] == 1000 and r["data"]["tong_don"] == 4
        assert r["data"]["store_id"] == 5

    def test_TCTK03_dao_tra_none(self):
        dao = MagicMock()
        dao.lay_thong_ke_cua_seller.return_value = None
        r = _tao(DonHangBus, dao).lay_thong_ke_cua_seller(6)
        d = r["data"]
        assert r["status"] is True and d["store_id"] == 6
        assert d["doanh_thu"] == 0 and d["tong_don"] == 0
        assert d["top_san_pham"] == [] and d["don_gan_day"] == []


# ===== DÁN VÀO tests/ui/test_5_ky_thuat.py =====
# 1) Thêm import ở đầu file:


# 2) XÓA toàn bộ class TestPathLoiNhanHang (kể cả 2 test parametrize bổ sung Paid/Confirmed/None/Refunded)
#    rồi dán class dưới đây vào đúng chỗ đó (mục "4. PATH COVERAGE").


# ============================ 4. PATH COVERAGE ============================
class TestPathDoanhThuTheoThang:
    """lay_doanh_thu_seller_theo_thang: 5 đường P1-P5 (M = 4)."""

    def test_TCDT01_P1_thieu_store_id(self):
        dao = MagicMock()
        r = _tao(DonHangBus, dao).lay_doanh_thu_seller_theo_thang(None, 2025)
        assert r == {"status": False, "message": "Thiếu store_id!", "data": []}
        dao.lay_doanh_thu_seller_theo_thang.assert_not_called()

    def test_TCDT02_P2_year_khong_hop_le_dao_rong(self):
        dao = MagicMock()
        dao.lay_doanh_thu_seller_theo_thang.return_value = []
        r = _tao(DonHangBus, dao).lay_doanh_thu_seller_theo_thang(5, "abc")
        assert r["status"] is True
        assert r["data"] == [{"thang": i, "doanh_thu": 0, "so_don": 0} for i in range(1, 13)]
        dao.lay_doanh_thu_seller_theo_thang.assert_called_once_with(5, datetime.now().year)

    def test_TCDT03_P3_dao_co_du_lieu(self):
        du_lieu = [{"thang": 1, "doanh_thu": 100, "so_don": 2}]
        dao = MagicMock()
        dao.lay_doanh_thu_seller_theo_thang.return_value = du_lieu
        r = _tao(DonHangBus, dao).lay_doanh_thu_seller_theo_thang(5, 2025)
        assert r == {"status": True, "data": du_lieu}
        dao.lay_doanh_thu_seller_theo_thang.assert_called_once_with(5, 2025)

    def test_TCDT04_P4_dao_rong(self):
        dao = MagicMock()
        dao.lay_doanh_thu_seller_theo_thang.return_value = []
        r = _tao(DonHangBus, dao).lay_doanh_thu_seller_theo_thang(5, 2025)
        assert r["status"] is True
        assert r["data"] == [{"thang": i, "doanh_thu": 0, "so_don": 0} for i in range(1, 13)]
        dao.lay_doanh_thu_seller_theo_thang.assert_called_once_with(5, 2025)

    def test_TCDT05_P5_year_khong_hop_le_dao_co_du_lieu(self):
        du_lieu = [{"thang": 3, "doanh_thu": 500, "so_don": 4}]
        dao = MagicMock()
        dao.lay_doanh_thu_seller_theo_thang.return_value = du_lieu
        r = _tao(DonHangBus, dao).lay_doanh_thu_seller_theo_thang(5, "abc")
        assert r == {"status": True, "data": du_lieu}
        dao.lay_doanh_thu_seller_theo_thang.assert_called_once_with(5, datetime.now().year)

# Chạy:  pytest -v tests/ui/test_5_ky_thuat.py     (kỳ vọng 27 passed)


# ============================ 5. DATA FLOW TESTING ============================
MSG_QUA_DAI = "Thông tin quá dài, vui lòng rút gọn!"
MSG_THAM_NIEN = "Thâm niên phải từ 0 đến 100 năm!"
MSG_TRUNG = "Tên shop đã có người sử dụng!"


def _dao(trung=False, ghi_ok=True):
    dao = MagicMock()
    dao.kiem_tra_ten_shop_trung.return_value = trung
    dao.cap_nhat_trang_shop.return_value = ghi_ok
    return dao


class TestDataFlowCapNhatTrangShop:
    def _goi(self, dao, ten_shop="Shop A", gioi_thieu="", tham_nien=None):
        return _tao(GianHangBus, dao).cap_nhat_trang_shop(1, 10, ten_shop, gioi_thieu, tham_nien)

    def test_TCGH01_P1_ten_rong(self):
        r = self._goi(_dao(), ten_shop="   ")
        assert r == {"status": False, "message": "Tên shop không được để trống!"}

    def test_TCGH02_P2_ten_qua_dai(self):
        r = self._goi(_dao(), ten_shop="A" * 151)
        assert r == {"status": False, "message": MSG_QUA_DAI}

    def test_TCGH03_P3_gioi_thieu_qua_dai(self):
        r = self._goi(_dao(), gioi_thieu="B" * 501)
        assert r == {"status": False, "message": MSG_QUA_DAI}

    def test_TCGH04_P4_tham_nien_rong_ten_trung(self):
        r = self._goi(_dao(trung=True), tham_nien=None)
        assert r == {"status": False, "message": MSG_TRUNG}

    def test_TCGH05_P5_tham_nien_khong_phai_so(self):
        r = self._goi(_dao(), tham_nien="abc")
        assert r == {"status": False, "message": MSG_THAM_NIEN}

    def test_TCGH06_P6_tham_nien_am(self):
        r = self._goi(_dao(), tham_nien=-1)
        assert r == {"status": False, "message": MSG_THAM_NIEN}

    def test_TCGH07_P7_tham_nien_lon_hon_100(self):
        r = self._goi(_dao(), tham_nien=101)
        assert r == {"status": False, "message": MSG_THAM_NIEN}

    def test_TCGH08_P8_hop_le_ten_trung(self):
        r = self._goi(_dao(trung=True), tham_nien=5)
        assert r == {"status": False, "message": MSG_TRUNG}

    def test_TCGH09_P9_ghi_db_that_bai(self):
        r = self._goi(_dao(ghi_ok=False), tham_nien=5)
        assert r == {"status": False, "message": "Lỗi khi cập nhật trang shop!"}

    def test_TCGH10_P10_thanh_cong(self):
        dao = _dao()
        r = self._goi(dao, gioi_thieu="Mô tả", tham_nien=5)
        assert r["status"] is True
        assert r["message"] == "Đã cập nhật trang shop thành công!"
        assert r["data"]["tham_nien"] == 5
        dao.cap_nhat_trang_shop.assert_called_once_with(10, "Shop A", "Mô tả", 5)

    def test_TCGH11_P11_tham_nien_rong_thanh_cong(self):
        r = self._goi(_dao(), tham_nien="")
        assert r["status"] is True and r["data"]["tham_nien"] is None