"""
KIỂM THỬ HỘP TRẮNG – DÒNG ĐIỀU KHIỂN (đường cơ bản)
Hàm: DonHangBus.huy_don_hang_cua_customer   (V(G) = 10  ->  10 đường độc lập)

Mã test case KHỚP BÁO CÁO:  TC-CB-01 .. TC-CB-10 (đường cơ bản P1..P10), TC-BS-01 (bổ sung).

LƯU Ý: KHÔNG đổi tên file thành test_tc... vì conftest.py dò TC ID bằng regex
trên cả nodeid (có tên file) -> sẽ gán sai TC cho mọi test.
Tên hàm test phải có dạng test_tc_cb_NN_... hoặc test_tc_bs_NN_... (NN gồm 2 chữ số).

Chạy (không cần bật Flask, không cần MySQL, không cần trình duyệt):
    pytest test_hop_trang_huy_don.py -v

Yêu cầu: pytest + conftest.py đi kèm. Đặt file này cùng thư mục với conftest.py,
bên trong (hoặc cạnh) thư mục chứa back_end/.

Ghi chú thiết kế:
- Test gọi trực tiếp lớp BUS thật; DAO được thay bằng DAO giả (FakeDao) nên không
  đụng vào CSDL. DonHangBus() được tạo bằng __new__ để bỏ qua __init__ (không mở kết nối).
- Mọi nhánh từ chối trả status = False được xem là MỘT kết quả chung (nút 15), nên
  chỉ kiểm tra status/ghi CSDL; nội dung message được ghi vào Actual Result.
- Quy ước đồ thị: nút 1 = khai báo; 2 = if not user_id; 3 = try int(order_id);
  4 = gọi DAO; 5, 6 = hai vị từ của "not chi_tiet or not chi_tiet.get('don')";
  7, 8 = try/except UserId; 9 = if chu_don != int(user_id); 10 = kiểm tra trạng thái;
  11 = ghi trạng thái; 12 = if da_thanh_toan; 13/14 = return True; 15 = return False; 16 = kết thúc.
"""
import importlib
import os
import sys

import pytest


# ============================================================
# HẠ TẦNG: tìm thư mục gốc dự án và nạp DonHangBus
# ============================================================
def _them_goc_du_an_vao_path():
    """Đi ngược lên từ thư mục hiện tại, thấy thư mục có back_end/ thì thêm vào sys.path."""
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(6):
        if os.path.isdir(os.path.join(cur, "back_end")):
            if cur not in sys.path:
                sys.path.insert(0, cur)
            return cur
        cur = os.path.dirname(cur)
    return None


_them_goc_du_an_vao_path()
try:
    DonHangBus = importlib.import_module("back_end.BUS.DonHangBus").DonHangBus
except ModuleNotFoundError as e:  # báo lỗi rõ ràng thay vì lỗi import khó hiểu
    pytest.skip(f"Không nạp được back_end.BUS.DonHangBus ({e}). "
                f"Hãy đặt file test trong/cạnh thư mục dự án có back_end/.",
                allow_module_level=True)


class FakeDao:
    """DAO giả: chỉ trả đúng dữ liệu mà từng test case cần."""

    def __init__(self, don=None, khong_co_don=False, ghi_ok=True):
        self.don, self.khong_co_don, self.ghi_ok = don, khong_co_don, ghi_ok
        self.lan_ghi, self.thong_bao = [], []

    def lay_chi_tiet_don_hang(self, order_id):
        if self.khong_co_don:
            return None                      # DAO không tìm thấy đơn
        return {"don": self.don, "items": []}

    def cap_nhat_trang_thai(self, order_id, new_status, expected_status=None):
        self.lan_ghi.append((order_id, new_status, expected_status))
        return self.ghi_ok

    def lay_trang_thai(self, order_id):
        return (self.don or {}).get("Status")

    def tao_thong_bao(self, user_id, noi_dung, order_id=None):
        self.thong_bao.append(noi_dung)


def don(user_id=7, status="Pending"):
    return {"OrderId": 1, "UserId": user_id, "Status": status, "TotalAmount": 100000}


def chay(dao, user_id, order_id):
    bus = DonHangBus.__new__(DonHangBus)    # bỏ qua __init__ (không tạo DAO thật)
    bus.dao = dao
    return bus.huy_don_hang_cua_customer(user_id, order_id)


def msg(r):
    return (r.get("message") if isinstance(r, dict) else "") or ""


def ghi_actual(actual, r, dao):
    actual(f"status={r.get('status')}, message='{msg(r)}', ghi_DB={'Có' if dao.lan_ghi else 'Không'}, "
           f"thông báo={len(dao.thong_bao)}")


def assert_tu_choi(r, dao, da_ghi=False):
    assert r.get("status") is False
    assert bool(dao.lan_ghi) == da_ghi, "Trạng thái ghi CSDL không như mong đợi"
    assert not dao.thong_bao, "Không được gửi thông báo khi từ chối"


# ============================================================
# 10 ĐƯỜNG CƠ BẢN (P1 .. P10)  ->  TC-CB-01 .. TC-CB-10
# ============================================================
def test_tc_cb_01_p1_thieu_user_id(actual):
    """TC-CB-01 / P1: 1-2-15-16. user_id rỗng/None."""
    dao = FakeDao(don())
    r = chay(dao, None, 1)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_02_p2_order_id_khong_phai_so(actual):
    """TC-CB-02 / P2: 1-2-3-15-16. order_id = 'abc' -> int() lỗi -> except."""
    dao = FakeDao(don())
    r = chay(dao, 7, "abc")
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_03_p3_dao_khong_tim_thay_don(actual):
    """TC-CB-03 / P3: 1-2-3-4-5-15-16. DAO trả None -> 'not chi_tiet' đúng."""
    dao = FakeDao(khong_co_don=True)
    r = chay(dao, 7, 1)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_04_p4_chi_tiet_thieu_don(actual):
    """TC-CB-04 / P4: 1-2-3-4-5-6-15-16. DAO trả về nhưng trường 'don' rỗng."""
    dao = FakeDao(don=None)
    r = chay(dao, 7, 1)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_05_p5_don_cua_khach_khac(actual):
    """TC-CB-05 / P5: 1-2-3-4-5-6-7-9-15-16. UserId của đơn = 8, người gọi = 7."""
    dao = FakeDao(don(user_id=8))
    r = chay(dao, 7, 1)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_06_p6_userid_cua_don_khong_doc_duoc(actual):
    """TC-CB-06 / P6: 1-...-7-8-9-15-16. UserId của đơn = None -> int() lỗi -> chu_don = 0 -> khác user_id."""
    dao = FakeDao(don(user_id=None))
    r = chay(dao, 7, 1)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_07_p7_don_dang_giao_khong_huy_duoc(actual):
    """TC-CB-07 / P7: 1-...-9-10-15-16. Trạng thái Shipping."""
    dao = FakeDao(don(status="Shipping"))
    r = chay(dao, 7, 1)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)


def test_tc_cb_08_p8_ghi_trang_thai_that_bai(actual):
    """TC-CB-08 / P8: 1-...-10-11-15-16. Đơn Pending nhưng DAO ghi thất bại (vd. vừa bị đổi trạng thái)."""
    dao = FakeDao(don(status="Pending"), ghi_ok=False)
    r = chay(dao, 7, 1)
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao, da_ghi=True)     # có thử ghi nhưng thất bại, không gửi thông báo


def test_tc_cb_09_p9_huy_don_pending_thanh_cong(actual):
    """TC-CB-09 / P9: 1-...-11-12-14-16. Đơn Pending -> hủy thành công, thông báo thường."""
    dao = FakeDao(don(status="Pending"))
    r = chay(dao, 7, 1)
    ghi_actual(actual, r, dao)
    assert r.get("status") is True
    assert dao.lan_ghi == [(1, "Cancelled", "Pending")], f"Ghi sai: {dao.lan_ghi}"
    assert len(dao.thong_bao) == 1
    assert "hoàn tiền" not in msg(r).lower(), "Đơn Pending không được báo hoàn tiền"


def test_tc_cb_10_p10_huy_don_paid_thanh_cong(actual):
    """TC-CB-10 / P10: 1-...-11-12-13-16. Đơn Paid -> hủy thành công và báo hoàn tiền."""
    dao = FakeDao(don(status="Paid"))
    r = chay(dao, 7, 1)
    ghi_actual(actual, r, dao)
    assert r.get("status") is True
    assert dao.lan_ghi == [(1, "Cancelled", "Paid")], f"Ghi sai: {dao.lan_ghi}"
    assert len(dao.thong_bao) == 1
    assert "hoàn tiền" in msg(r).lower(), f"Thiếu thông báo hoàn tiền: '{msg(r)}'"


# ============================================================
# KIỂM THỬ BỔ SUNG (ngoài tập đường cơ bản)  ->  TC-BS-01
# ============================================================
def test_tc_bs_01_user_id_khong_phai_so(actual):
    """TC-BS-01: cạnh ngoại lệ ở nút 9: int(user_id) không nằm trong try/except.
    Kỳ vọng: trả status False (không ném ngoại lệ). Nếu ném ValueError -> test Fail (phát hiện lỗi)."""
    dao = FakeDao(don(status="Pending"))
    try:
        r = chay(dao, "abc", 1)
    except Exception as e:
        actual(f"Ném ngoại lệ {type(e).__name__}: {e}")
        pytest.fail(f"Hàm ném {type(e).__name__} thay vì trả status False")
    ghi_actual(actual, r, dao)
    assert_tu_choi(r, dao)