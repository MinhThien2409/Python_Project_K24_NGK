"""KIEM THU XOA SAN PHAM KHOI GIO - MySQL that, khong UI/HTTP API.

Ham can test: GioHangBus.xoa_khoi_gio, xoa_toan_bo_gio, xoa_cac_san_pham;
nhanh xoa cua GioHangBus.cap_nhat_so_luong(quantity=0).
11 ham ke thua va sua tu Downloads/test_gio_hang.py; 3 ham bo sung.
Day la test BUS-DAO-MySQL (integration cap nghiep vu), KHONG phai unit
test mock DAO. Chi chay voi DB test; set RUN_REAL_DB_CART_TESTS=1.
Khong sua gio co san; chi tao/xoa cart cua user seed khi chua co cart.
"""
import os
import pytest

from back_end.DBconnection import DBconnection
from back_end.DAO.GioHangDao import GioHangDao
from back_end.BUS.GioHangBus import GioHangBus


@pytest.fixture(scope="module", autouse=True)
def cho_phep_db_test():
    """Bao ve: khong ghi MySQL khi chua bat co test."""
    if os.getenv("RUN_REAL_DB_CART_TESTS") != "1":
        pytest.skip("Can RUN_REAL_DB_CART_TESTS=1 va database chi danh cho test")


def truy_van(sql, params=()):
    conn = DBconnection.get_connection()
    if conn is None:
        pytest.skip("Khong ket noi duoc database test")
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        return [tuple(r) for r in cur.fetchall()]
    finally:
        cur.close()
        conn.close()


def ghi_du_lieu(sql, params=()):
    conn = DBconnection.get_connection()
    assert conn is not None, "Khong ket noi duoc database test"
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def user_seed(ten):
    rows = truy_van("SELECT UserId FROM Accounts WHERE Username = ?", (ten,))
    return rows[0][0] if rows else None


def cart_id(uid):
    rows = truy_van("SELECT CartId FROM Carts WHERE UserId = ? LIMIT 1", (uid,))
    return rows[0][0] if rows else None


def san_pham_dang_ban(n):
    rows = truy_van(
        "SELECT ProductId, Price FROM Products "
        "WHERE IsActive = 1 AND Quantity >= 1 "
        "ORDER BY ProductId LIMIT ?", (n,)
    )
    if len(rows) < n:
        pytest.skip(f"Khong du {n} san pham mau dang ban")
    return rows


def dong_gio(cid):
    return truy_van(
        "SELECT ProductId, Quantity, UnitPrice FROM CartItems "
        "WHERE CartId = ? ORDER BY ProductId", (cid,)
    )


def ma_san_pham(cid):
    return {row[0] for row in dong_gio(cid)}


def tong_gio(cid):
    return float(truy_van("SELECT TotalAmount FROM Carts WHERE CartId = ?", (cid,))[0][0])


def tong_tinh_lai(cid):
    return float(truy_van(
        "SELECT COALESCE(SUM(Quantity * UnitPrice), 0) FROM CartItems WHERE CartId = ?",
        (cid,)
    )[0][0])


@pytest.fixture
def khach_xoa():
    """Khoi tao user seed CHUA co cart; chi don cart do fixture tao.


    """
    uid = None
    for ten in ("khach2", "khach3"):
        value = user_seed(ten)
        if value is not None and cart_id(value) is None:
            uid = value
            break
    if uid is None:
        pytest.skip("Khong co khach2/khach3 chua co gio; khong can thiep du lieu cu")
    try:
        yield uid
    finally:
        cid = cart_id(uid)
        if cid is not None:
            ghi_du_lieu("DELETE FROM CartItems WHERE CartId = ?", (cid,))
            ghi_du_lieu("DELETE FROM Carts WHERE CartId = ? AND UserId = ?", (cid, uid))


def tao_gio_voi_san_pham(uid, san_pham):
    """Chuan bi du lieu tu MySQL qua DAO that; moi san pham Quantity=1."""
    assert cart_id(uid) is None, "Chi duoc tao gio khi user chua co gio"
    dao = GioHangDao()
    cid = dao.lay_hoac_tao_gio_hang(uid)
    assert cid is not None
    for pid, gia in san_pham:
        assert dao.them_vao_gio_hang(cid, pid, 1, float(gia))
    assert dao.cap_nhat_tong_tien(cid)
    return cid


def assert_ket_qua(kq, status, message):
    assert kq["status"] is status
    assert kq["message"] == message


# NHOM A - XOA MOT SAN PHAM
def test_xoa_san_pham_co_trong_gio(khach_xoa):
    """TC_DEL_01 | BUS.xoa_khoi_gio; xoa 1/2 mon; mon khac phai con."""
    sp = san_pham_dang_ban(2)
    cid = tao_gio_voi_san_pham(khach_xoa, sp)
    can_xoa, giu_lai = sp[0][0], sp[1][0]
    kq = GioHangBus().xoa_khoi_gio(khach_xoa, can_xoa)
    assert_ket_qua(kq, True, "Đã xóa sản phẩm khỏi giỏ hàng!")
    assert ma_san_pham(cid) == {giu_lai}


def test_xoa_san_pham_khong_co_trong_gio(khach_xoa):
    """TC_DEL_02 | BUS.xoa_khoi_gio/_co_trong_gio; ID khong nam trong cart."""
    sp = san_pham_dang_ban(2)
    cid = tao_gio_voi_san_pham(khach_xoa, sp[:1])
    kq = GioHangBus().xoa_khoi_gio(khach_xoa, sp[1][0])
    assert_ket_qua(kq, False, "Không tìm thấy sản phẩm trong giỏ!")
    assert ma_san_pham(cid) == {sp[0][0]}


def test_xoa_san_pham_user_chua_co_gio(khach_xoa):
    """TC_DEL_03 | BUS.xoa_khoi_gio; khong co CartId thi tu choi, khong tao."""
    assert cart_id(khach_xoa) is None
    kq = GioHangBus().xoa_khoi_gio(khach_xoa, san_pham_dang_ban(1)[0][0])
    assert_ket_qua(kq, False, "Không tìm thấy giỏ hàng!")
    assert cart_id(khach_xoa) is None


@pytest.mark.parametrize("invalid_id", [None, "abc", ""])
def test_xoa_san_pham_product_id_khong_hop_le(khach_xoa, invalid_id):
    """TC_DEL_04 | BUS.xoa_khoi_gio/_co_trong_gio; ID sai, giu nguyen gio."""
    sp = san_pham_dang_ban(1)
    cid = tao_gio_voi_san_pham(khach_xoa, sp)
    kq = GioHangBus().xoa_khoi_gio(khach_xoa, invalid_id)
    assert_ket_qua(kq, False, "Không tìm thấy sản phẩm trong giỏ!")
    assert ma_san_pham(cid) == {sp[0][0]}


# NHOM B - XOA TOAN BO
def test_xoa_toan_bo_gio_co_san_pham(khach_xoa):
    """TC_DEL_05 | BUS.xoa_toan_bo_gio; xoa 3 dong, giu ban ghi Carts."""
    cid = tao_gio_voi_san_pham(khach_xoa, san_pham_dang_ban(3))
    assert len(ma_san_pham(cid)) == 3
    kq = GioHangBus().xoa_toan_bo_gio(khach_xoa)
    assert_ket_qua(kq, True, "Đã xóa giỏ hàng!")
    assert ma_san_pham(cid) == set()
    assert cart_id(khach_xoa) == cid


def test_xoa_toan_bo_gio_user_chua_co_gio(khach_xoa):
    """TC_DEL_06 | BUS.xoa_toan_bo_gio; user chua co cart bi tu choi."""
    assert cart_id(khach_xoa) is None
    kq = GioHangBus().xoa_toan_bo_gio(khach_xoa)
    assert_ket_qua(kq, False, "Không tìm thấy giỏ hàng!")
    assert cart_id(khach_xoa) is None


def test_xoa_toan_bo_gio_gio_dang_rong(khach_xoa):
    """TC_DEL_07 | BUS.xoa_toan_bo_gio; cart rong van xoa thanh cong."""
    cid = tao_gio_voi_san_pham(khach_xoa, [])
    assert dong_gio(cid) == []
    kq = GioHangBus().xoa_toan_bo_gio(khach_xoa)
    assert_ket_qua(kq, True, "Đã xóa giỏ hàng!")
    assert cart_id(khach_xoa) == cid


# NHOM C - XOA CAC SAN PHAM DA CHON
def test_xoa_cac_san_pham_giu_lai_mon_chua_chon(khach_xoa):
    """TC_DEL_08 | BUS.xoa_cac_san_pham; xoa 2/3 va giu mon chua chon."""
    sp = san_pham_dang_ban(3)
    cid = tao_gio_voi_san_pham(khach_xoa, sp)
    kq = GioHangBus().xoa_cac_san_pham(khach_xoa, [sp[0][0], sp[1][0]])
    assert_ket_qua(kq, True, "Đã xóa sản phẩm đã mua khỏi giỏ hàng!")
    assert ma_san_pham(cid) == {sp[2][0]}


def test_xoa_cac_san_pham_cap_nhat_tong_tien(khach_xoa):
    """TC_DEL_09 | BUS.xoa_cac_san_pham -> DAO.cap_nhat_tong_tien; tong dung."""
    sp = san_pham_dang_ban(3)
    cid = tao_gio_voi_san_pham(khach_xoa, sp)
    kq = GioHangBus().xoa_cac_san_pham(khach_xoa, [sp[0][0]])
    assert_ket_qua(kq, True, "Đã xóa sản phẩm đã mua khỏi giỏ hàng!")
    assert tong_gio(cid) == pytest.approx(tong_tinh_lai(cid))


@pytest.mark.parametrize("ds_sai", [[], None, ["abc"], [None, ""]])
def test_xoa_cac_san_pham_danh_sach_khong_hop_le(khach_xoa, ds_sai):
    """TC_DEL_10 | BUS.xoa_cac_san_pham; danh sach rong/sai dinh dang."""
    sp = san_pham_dang_ban(1)
    cid = tao_gio_voi_san_pham(khach_xoa, sp)
    kq = GioHangBus().xoa_cac_san_pham(khach_xoa, ds_sai)
    assert_ket_qua(kq, False, "Chưa chọn sản phẩm nào để xóa!")
    assert ma_san_pham(cid) == {sp[0][0]}


def test_xoa_cac_san_pham_khong_co_trong_gio(khach_xoa):
    """TC_DEL_11 | BUS.xoa_cac_san_pham; ID hop le nhung khong co trong gio."""
    sp = san_pham_dang_ban(2)
    cid = tao_gio_voi_san_pham(khach_xoa, sp[:1])
    kq = GioHangBus().xoa_cac_san_pham(khach_xoa, [sp[1][0]])
    assert_ket_qua(kq, False, "Lỗi xóa giỏ hàng!")
    assert ma_san_pham(cid) == {sp[0][0]}


# NHOM D - BO SUNG
def test_xoa_lap_lai_cung_san_pham(khach_xoa):
    """TC_DEL_12 | BUS.xoa_khoi_gio; xoa lan hai phai bao khong tim thay."""
    sp = san_pham_dang_ban(1)
    cid = tao_gio_voi_san_pham(khach_xoa, sp)
    bus = GioHangBus()
    assert_ket_qua(bus.xoa_khoi_gio(khach_xoa, sp[0][0]),
                   True, "Đã xóa sản phẩm khỏi giỏ hàng!")
    assert_ket_qua(bus.xoa_khoi_gio(khach_xoa, sp[0][0]),
                   False, "Không tìm thấy sản phẩm trong giỏ!")
    assert dong_gio(cid) == []


def test_xoa_khong_lam_anh_huong_gio_nguoi_khac(khach_xoa):
    """TC_DEL_13 | BUS.xoa_khoi_gio; khong xoa nham CartId cua user khac."""
    sp = san_pham_dang_ban(1)
    cid = tao_gio_voi_san_pham(khach_xoa, sp)
    other_uid = user_seed("khach1")
    if other_uid is None or other_uid == khach_xoa:
        pytest.skip("Khong co user khac de doi chieu")
    other_cid = cart_id(other_uid)
    other_before = dong_gio(other_cid) if other_cid is not None else []
    assert_ket_qua(GioHangBus().xoa_khoi_gio(khach_xoa, sp[0][0]),
                   True, "Đã xóa sản phẩm khỏi giỏ hàng!")
    assert dong_gio(cid) == []
    assert (dong_gio(other_cid) if other_cid is not None else []) == other_before


def test_cap_nhat_so_luong_0_se_xoa_san_pham(khach_xoa):
    """TC_DEL_14 | BUS.cap_nhat_so_luong(quantity=0) -> xoa_khoi_gio."""
    sp = san_pham_dang_ban(1)
    cid = tao_gio_voi_san_pham(khach_xoa, sp)
    kq = GioHangBus().cap_nhat_so_luong(khach_xoa, sp[0][0], 0)
    assert_ket_qua(kq, True, "Đã xóa sản phẩm khỏi giỏ hàng!")
    assert ma_san_pham(cid) == set()
