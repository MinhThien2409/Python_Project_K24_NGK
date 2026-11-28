"""
KIỂM THỬ HỘP TRẮNG – DÒNG ĐIỀU KHIỂN (đường cơ bản)
Hàm: them_category(self, ten, phi_san=0)   (V(G) = 8  ->  8 đường độc lập)

Mã test case KHỚP BÁO CÁO:  TC-CB-01 .. TC-CB-08 (đường cơ bản P1..P8),
                            TC-BS-01 .. TC-BS-03 (bổ sung: biên 0, biên 50, "nan").

LƯU Ý: KHÔNG đổi tên file thành test_tc... vì conftest.py dò TC ID bằng regex
trên cả nodeid (có tên file) -> sẽ gán sai TC cho mọi test.
Tên hàm test phải có dạng test_tc_cb_NN_... hoặc test_tc_bs_NN_... (NN gồm 2 chữ số).

Chạy (không cần bật Flask, không cần MySQL, không cần trình duyệt):
    pytest test_hop_trang_them_category.py -v

Yêu cầu: pytest + conftest.py đi kèm. Đặt file này cùng thư mục với conftest.py,
bên trong (hoặc cạnh) thư mục chứa back_end/.

Ghi chú thiết kế:
- File tự tìm trong back_end/BUS/*.py lớp có phương thức them_category (không cần biết
  tên file/lớp), tạo đối tượng bằng __new__ rồi gắn DAO giả (FakeDao): không đụng CSDL.
- Mọi nhánh từ chối (status False) được xem là MỘT kết quả chung (nút 11); nội dung
  message được ghi vào Actual Result.
- Phần cuối file (test_mo_rong_*) là các ca ngoài báo cáo (inf, None, chuỗi rỗng); tên test
  không có dạng test_tc_... nên KHÔNG được ghi vào Excel và không lẫn với mã trong báo cáo.
- Quy ước đồ thị: 1 = khai báo + strip; 2 = if not ten; 3 = if len(ten) > tối đa;
  4 = if tên tồn tại; 5 = try float(phi_san); 6 = phi_san < 0; 7 = phi_san > 50;
  8 = ok = dao.them(...); 9 = if ok; 10 = return True; 11 = return False; 12 = kết thúc.
"""
import glob
import importlib
import os
import sys

import pytest


# ============================================================
# HẠ TẦNG: tìm thư mục gốc dự án và nạp lớp chứa them_category
# ============================================================
def _tim_goc_du_an():
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(6):
        if os.path.isdir(os.path.join(cur, "back_end")):
            if cur not in sys.path:
                sys.path.insert(0, cur)
            return cur
        cur = os.path.dirname(cur)
    return None


def _nap_bus_danh_muc():
    goc = _tim_goc_du_an()
    if not goc:
        return None, None
    for duong_dan in sorted(glob.glob(os.path.join(goc, "back_end", "BUS", "*.py"))):
        with open(duong_dan, encoding="utf-8") as f:
            if "def them_category" not in f.read():
                continue
        ten_mod = "back_end.BUS." + os.path.splitext(os.path.basename(duong_dan))[0]
        mod = importlib.import_module(ten_mod)
        for ten_lop in dir(mod):
            lop = getattr(mod, ten_lop)
            if isinstance(lop, type) and hasattr(lop, "them_category") and lop.__module__ == mod.__name__:
                return mod, lop
    return None, None


_MOD, _LOP = _nap_bus_danh_muc()
if _LOP is None:
    pytest.skip("Không tìm thấy lớp có phương thức them_category trong back_end/BUS/*.py. "
                "Hãy đặt file test trong/cạnh thư mục dự án có back_end/.",
                allow_module_level=True)

TOI_DA = getattr(_MOD, "TEN_DANH_MUC_TOI_DA", 100)


class FakeDao:
    """DAO giả cho them_category."""

    def __init__(self, ton_tai=False, them_ok=True):
        self.ton_tai, self.them_ok, self.da_them = ton_tai, them_ok, []

    def kiem_tra_ten_ton_tai(self, ten, tru_id=None):
        return self.ton_tai

    def them(self, danh_muc):
        self.da_them.append(danh_muc)
        return self.them_ok


def chay(dao, ten, phi_san=0):
    bus = _LOP.__new__(_LOP)       # bỏ qua __init__ (không tạo DAO thật)
    bus.dao = dao
    return bus.them_category(ten, phi_san)


def msg(r):
    return (r.get("message") if isinstance(r, dict) else "") or ""


def ghi_actual(actual, r, dao):
    luu = [getattr(d, "PlatformFeePercent", None) for d in dao.da_them]
    actual(f"status={r.get('status')}, message='{msg(r)}', gọi_dao.them={'Có' if dao.da_them else 'Không'}, "
           f"phí_sàn_lưu={luu or '—'}")


def assert_tu_choi(r, dao, da_goi_them=False):
    assert r.get("status") is False
    assert bool(dao.da_them) == da_goi_them


# ============================================================
# 8 ĐƯỜNG CƠ BẢN (P1 .. P8)  ->  TC-CB-01 .. TC-CB-08
# ============================================================
def test_tc_cb_01_p1_ten_rong(actual):
    """TC-CB-01 / P1: 1-2-11-12. Tên toàn khoảng trắng -> strip -> rỗng."""
    dao = FakeDao()
    r = chay(dao, "   ", 5)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_02_p2_ten_qua_dai(actual):
    """TC-CB-02 / P2: 1-2-3-11-12. Tên dài hơn mức tối đa."""
    dao = FakeDao()
    r = chay(dao, "A" * (TOI_DA + 1), 5)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_03_p3_ten_da_ton_tai(actual):
    """TC-CB-03 / P3: 1-2-3-4-11-12. DAO báo tên đã tồn tại."""
    dao = FakeDao(ton_tai=True)
    r = chay(dao, "Điện thoại", 5)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_04_p4_phi_san_khong_phai_so(actual):
    """TC-CB-04 / P4: 1-2-3-4-5-11-12. float('abc') lỗi -> except."""
    dao = FakeDao()
    r = chay(dao, "Sách mới", "abc")
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_05_p5_phi_san_am(actual):
    """TC-CB-05 / P5: 1-2-3-4-5-6-11-12. phi_san = -1 (< 0)."""
    dao = FakeDao()
    r = chay(dao, "Sách mới", -1)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_06_p6_phi_san_lon_hon_50(actual):
    """TC-CB-06 / P6: 1-2-3-4-5-6-7-11-12. phi_san = 51 (> 50)."""
    dao = FakeDao()
    r = chay(dao, "Sách mới", 51)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_07_p7_dao_them_that_bai(actual):
    """TC-CB-07 / P7: 1-...-8-9-11-12. Dữ liệu hợp lệ nhưng DAO thêm thất bại."""
    dao = FakeDao(them_ok=False)
    r = chay(dao, "Sách mới", 10)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao, da_goi_them=True)


def test_tc_cb_08_p8_them_thanh_cong(actual):
    """TC-CB-08 / P8: 1-...-8-9-10-12. Dữ liệu hợp lệ, DAO thêm thành công."""
    dao = FakeDao()
    r = chay(dao, "  Sách mới  ", 10)
    ghi_actual(actual, r, dao)
    assert r.get("status") is True
    assert len(dao.da_them) == 1
    d = dao.da_them[0]
    assert d.CategoryName == "Sách mới", "Tên chưa được strip"
    assert float(d.PlatformFeePercent) == 10.0


# ============================================================
# KIỂM THỬ BỔ SUNG (ngoài tập đường cơ bản)  ->  TC-BS-01 .. TC-BS-03
# ============================================================
def test_tc_bs_01_bien_duoi_phi_san_0(actual):
    """TC-BS-01: phi_san = 0 (biên dưới) -> được chấp nhận, phí sàn lưu = 0.0."""
    dao = FakeDao()
    r = chay(dao, "Sách mới", 0)
    ghi_actual(actual, r, dao)
    assert r.get("status") is True
    assert float(dao.da_them[0].PlatformFeePercent) == 0.0


def test_tc_bs_02_bien_tren_phi_san_50(actual):
    """TC-BS-02: phi_san = 50 (biên trên) -> được chấp nhận, phí sàn lưu = 50.0."""
    dao = FakeDao()
    r = chay(dao, "Sách mới", 50)
    ghi_actual(actual, r, dao)
    assert r.get("status") is True
    assert float(dao.da_them[0].PlatformFeePercent) == 50.0


def test_tc_bs_03_phi_san_nan_phai_bi_tu_choi(actual):
    """TC-BS-03: phi_san = "nan". 'nan' vượt qua cả hai phép so sánh (nan < 0 và nan > 50 đều sai)
    nên hiện bị chấp nhận -> test Fail = phát hiện lỗi."""
    dao = FakeDao()
    r = chay(dao, "Sách mới", "nan")
    ghi_actual(actual, r, dao)
    assert r.get("status") is False, "Giá trị 'nan' lại được chấp nhận"
    assert not dao.da_them, "Danh mục vẫn bị thêm vào CSDL"


# ============================================================
# CA MỞ RỘNG NGOÀI BÁO CÁO (không có mã TC, không ghi vào Excel)
# ============================================================
@pytest.mark.parametrize("phi", [
    pytest.param("inf", id="inf"),
    pytest.param(None, id="none"),
    pytest.param("", id="chuoi_rong"),
])
def test_mo_rong_phi_san_dac_biet_phai_bi_tu_choi(phi):
    dao = FakeDao()
    r = chay(dao, "Sách mới", phi)
    assert r.get("status") is False
    assert not dao.da_them