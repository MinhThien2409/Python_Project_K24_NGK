"""Kiem thu nghiep vu THEM SAN PHAM VAO GIO voi database MySQL that.

Ham chinh: GioHangBus.xu_ly_them_vao_gio(user_id, product_id, quantity,
                                         unit_price, force=False).
Ham phu: _ep_so_luong_nguyen, _kiem_kho, _so_luong_trong_gio;
DAO: SanPhamDao.lay_thong_tin_kho; GioHangDao.lay_hoac_tao_gio_hang,
them_vao_gio_hang, cap_nhat_tong_tien.
10 ham goc tu Downloads/test_gio_hang.py da duoc dieu chinh de khong xoa
du lieu gio hang co san. Day la integration test tang BUS-DAO-DB, khong phai
unit test co lap DAO. Khong kiem thu UI hoac HTTP API.

BAT BUOC chay voi DB test; set RUN_REAL_DB_CART_TESTS=1 de cho phep ghi DB.
Fixture chi su dung tai khoan seed khach3/khach2 khi CHUA co gio, sau do
xoa dung cart va CartItems do fixture tao. Khong thay doi Products.
"""
import os

import pytest

from back_end.BUS.GioHangBus import GioHangBus
from back_end.DAO.GioHangDao import GioHangDao
from back_end.DBconnection import DBconnection


@pytest.fixture(scope="module", autouse=True)
def cho_phep_database_test():
    """Chan ghi DB neu nguoi dung chua chu dong cho phep."""
    if os.getenv("RUN_REAL_DB_CART_TESTS") != "1":
        pytest.skip("Can RUN_REAL_DB_CART_TESTS=1 va MySQL danh rieng cho kiem thu")


def query(sql, params=()):
    conn = DBconnection.get_connection()
    if conn is None:
        pytest.skip("Khong ket noi duoc database kiem thu")
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        return [tuple(row) for row in cur.fetchall()]
    finally:
        cur.close()
        conn.close()


def execute(sql, params=()):
    conn = DBconnection.get_connection()
    assert conn is not None, "Mat ket noi database kiem thu"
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


def user_seed(username):
    rows = query("SELECT UserId FROM Accounts WHERE Username = ?", (username,))
    return rows[0][0] if rows else None


def cart_id(uid):
    rows = query("SELECT CartId FROM Carts WHERE UserId = ? LIMIT 1", (uid,))
    return rows[0][0] if rows else None


def cart_rows(cid):
    if cid is None:
        return []
    return query(
        "SELECT ProductId, Quantity, UnitPrice FROM CartItems "
        "WHERE CartId = ? ORDER BY ProductId", (cid,)
    )


def cart_total(cid):
    rows = query("SELECT TotalAmount FROM Carts WHERE CartId = ?", (cid,))
    return float(rows[0][0]) if rows else None


def cart_sum(cid):
    rows = query(
        "SELECT COALESCE(SUM(Quantity * UnitPrice),0) "
        "FROM CartItems WHERE CartId = ?", (cid,)
    )
    return float(rows[0][0])


def select_product(min_stock=1, active=True, exclude_store=None):
    sql = (
        "SELECT ProductId, Quantity, Price, StoreId FROM Products "
        "WHERE IsActive = ? AND Quantity >= ? AND StoreId IS NOT NULL"
    )
    params = [1 if active else 0, min_stock]
    if exclude_store is not None:
        sql += " AND StoreId <> ?"
        params.append(exclude_store)
    sql += " ORDER BY ProductId LIMIT 1"
    rows = query(sql, tuple(params))
    if not rows:
        pytest.skip("Khong co san pham seed phu hop")
    return rows[0]


@pytest.fixture
def nguoi_mua_gio_sach():
    """Chon mot user seed chua co gio; chi xoa gio do fixture tao moi."""
    uid = next((uid for name in ("khach3", "khach2")
                if (uid := user_seed(name)) is not None and cart_id(uid) is None), None)
    if uid is None:
        pytest.skip("Khong co khach2/khach3 chua co gio; khong can thiep gio cu")
    created = None
    try:
        yield uid
    finally:
        created = cart_id(uid)
        if created is not None:
            execute("DELETE FROM CartItems WHERE CartId = ?", (created,))
            execute("DELETE FROM Carts WHERE CartId = ? AND UserId = ?", (created, uid))


def assert_gio_rong(uid):
    cid = cart_id(uid)
    assert cid is None or cart_rows(cid) == []


def assert_them_thanh_cong(kq):
    assert kq == {"status": True, "message": "Đã thêm vào giỏ hàng!"}


def assert_tu_choi(kq, message):
    assert kq["status"] is False
    assert message in kq["message"]


def test_them_san_pham_dang_ban_con_hang_vao_gio_rong(nguoi_mua_gio_sach):
    """TC_ADD_01 | Ham: xu_ly_them_vao_gio; tao cart va them 3 mon moi."""
    uid = nguoi_mua_gio_sach
    pid, _, price, _ = select_product(3)
    assert cart_id(uid) is None
    kq = GioHangBus().xu_ly_them_vao_gio(uid, pid, 3, price)
    assert_them_thanh_cong(kq)
    assert cart_rows(cart_id(uid)) == [(pid, 3, pytest.approx(float(price)))]
    assert cart_total(cart_id(uid)) == pytest.approx(3 * float(price))


def test_them_san_pham_da_co_trong_gio_cong_don(nguoi_mua_gio_sach):
    """TC_ADD_02 | Ham: xu_ly_them_vao_gio; them 2 + 3 => 5, khong nhan doi dong."""
    uid = nguoi_mua_gio_sach
    pid, _, price, _ = select_product(5)
    bus = GioHangBus()
    assert_them_thanh_cong(bus.xu_ly_them_vao_gio(uid, pid, 2, price))
    assert_them_thanh_cong(bus.xu_ly_them_vao_gio(uid, pid, 3, price))
    rows = cart_rows(cart_id(uid))
    assert len(rows) == 1
    assert rows[0][0:2] == (pid, 5)


def test_them_san_pham_khong_ton_tai(nguoi_mua_gio_sach):
    """TC_ADD_03 | Ham: xu_ly_them_vao_gio/_kiem_kho; ID khong ton tai bi tu choi."""
    uid = nguoi_mua_gio_sach
    pid = int(query("SELECT COALESCE(MAX(ProductId),0) FROM Products")[0][0]) + 100000
    kq = GioHangBus().xu_ly_them_vao_gio(uid, pid, 1, 10000)
    assert_tu_choi(kq, "Sản phẩm không còn kinh doanh!")
    assert_gio_rong(uid)


def test_them_san_pham_bi_an_khong_con_kinh_doanh(nguoi_mua_gio_sach):
    """TC_ADD_04 | Ham: xu_ly_them_vao_gio/_kiem_kho; IsActive=0 bi tu choi."""
    uid = nguoi_mua_gio_sach
    pid, _, price, _ = select_product(0, active=False)
    kq = GioHangBus().xu_ly_them_vao_gio(uid, pid, 1, price)
    assert_tu_choi(kq, "Sản phẩm không còn kinh doanh!")
    assert_gio_rong(uid)


def test_them_san_pham_vuot_ton_kho(nguoi_mua_gio_sach):
    """TC_ADD_05 | Ham: xu_ly_them_vao_gio/_kiem_kho; them > kho bi tu choi."""
    uid = nguoi_mua_gio_sach
    pid, stock, price, _ = select_product()
    kq = GioHangBus().xu_ly_them_vao_gio(uid, pid, int(stock) + 1, price)
    assert_tu_choi(kq, "vượt tồn kho")
    assert_gio_rong(uid)


def test_them_san_pham_cong_don_vuot_ton_kho(nguoi_mua_gio_sach):
    """TC_ADD_06 | Ham: xu_ly_them_vao_gio/_so_luong_trong_gio; tong > kho."""
    uid = nguoi_mua_gio_sach
    pid, stock, price, _ = select_product(4)
    each = int(stock) // 2 + 1
    bus = GioHangBus()
    assert_them_thanh_cong(bus.xu_ly_them_vao_gio(uid, pid, each, price))
    kq = bus.xu_ly_them_vao_gio(uid, pid, each, price)
    assert_tu_choi(kq, "vượt tồn kho")
    assert cart_rows(cart_id(uid))[0][1] == each


@pytest.mark.parametrize("invalid_qty", [0, -1, "abc", "", None, 1.5, "1.5", True, float("nan"), float("inf")])
def test_them_san_pham_so_luong_khong_hop_le(nguoi_mua_gio_sach, invalid_qty):
    """TC_ADD_07 | Ham: xu_ly_them_vao_gio/_ep_so_luong_nguyen; reject input sai."""
    uid = nguoi_mua_gio_sach
    pid, _, price, _ = select_product()
    kq = GioHangBus().xu_ly_them_vao_gio(uid, pid, invalid_qty, price)
    assert_tu_choi(kq, "Thông tin sản phẩm không hợp lệ!")
    assert_gio_rong(uid)


def test_them_san_pham_thieu_user_id():
    """TC_ADD_08 | Ham: xu_ly_them_vao_gio; user_id None bi tu choi."""
    pid, _, price, _ = select_product()
    kq = GioHangBus().xu_ly_them_vao_gio(None, pid, 1, price)
    assert_tu_choi(kq, "Thông tin sản phẩm không hợp lệ!")


def test_them_san_pham_thieu_product_id(nguoi_mua_gio_sach):
    """TC_ADD_09 | Ham: xu_ly_them_vao_gio; ProductId None bi tu choi."""
    uid = nguoi_mua_gio_sach
    kq = GioHangBus().xu_ly_them_vao_gio(uid, None, 1, 10000)
    assert_tu_choi(kq, "Thông tin sản phẩm không hợp lệ!")
    assert_gio_rong(uid)


def test_them_san_pham_khi_user_chua_co_gio_hang(nguoi_mua_gio_sach):
    """TC_ADD_10 | Ham: xu_ly_them_vao_gio/lay_hoac_tao_gio_hang; tao cart moi."""
    uid = nguoi_mua_gio_sach
    pid, _, price, _ = select_product()
    assert cart_id(uid) is None
    assert_them_thanh_cong(GioHangBus().xu_ly_them_vao_gio(uid, pid, 1, price))
    assert cart_id(uid) is not None
    assert cart_rows(cart_id(uid))[0][0:2] == (pid, 1)


def test_them_dung_bang_ton_kho(nguoi_mua_gio_sach):
    """TC_ADD_11 | Ham: xu_ly_them_vao_gio/_kiem_kho; bien tren bang ton kho."""
    uid = nguoi_mua_gio_sach
    pid, stock, price, _ = select_product()
    assert_them_thanh_cong(GioHangBus().xu_ly_them_vao_gio(uid, pid, int(stock), price))
    assert cart_rows(cart_id(uid))[0][1] == int(stock)


def test_gia_client_khong_duoc_tin(nguoi_mua_gio_sach):
    """TC_ADD_12 | Ham: xu_ly_them_vao_gio; UnitPrice luu theo DB, khong theo client."""
    uid = nguoi_mua_gio_sach
    pid, _, price, _ = select_product()
    fake_price = -999999
    assert_them_thanh_cong(GioHangBus().xu_ly_them_vao_gio(uid, pid, 1, fake_price))
    assert float(cart_rows(cart_id(uid))[0][2]) == pytest.approx(float(price))


def test_them_san_pham_khac_shop(nguoi_mua_gio_sach):
    """TC_ADD_13 | Ham: xu_ly_them_vao_gio; cho phep hai shop trong mot gio."""
    uid = nguoi_mua_gio_sach
    pid1, _, price1, shop1 = select_product()
    pid2, _, price2, shop2 = select_product(exclude_store=shop1)
    bus = GioHangBus()
    assert_them_thanh_cong(bus.xu_ly_them_vao_gio(uid, pid1, 1, price1))
    assert_them_thanh_cong(bus.xu_ly_them_vao_gio(uid, pid2, 1, price2))
    assert {row[0] for row in cart_rows(cart_id(uid))} == {pid1, pid2}
    assert shop1 != shop2


def test_cap_nhat_tong_tien_sau_them(nguoi_mua_gio_sach):
    """TC_ADD_14 | Ham: xu_ly_them_vao_gio/cap_nhat_tong_tien; TotalAmount=SUM."""
    uid = nguoi_mua_gio_sach
    pid, _, price, _ = select_product(3)
    bus = GioHangBus()
    assert_them_thanh_cong(bus.xu_ly_them_vao_gio(uid, pid, 1, price))
    assert_them_thanh_cong(bus.xu_ly_them_vao_gio(uid, pid, 2, price))
    cid = cart_id(uid)
    assert cart_total(cid) == pytest.approx(cart_sum(cid))
    assert cart_total(cid) == pytest.approx(3 * float(price))


@pytest.mark.parametrize("valid_qty,expected", [(1, 1), ("2", 2), (" 3 ", 3), (2.0, 2)])
def test_so_luong_nguyen_hop_le(nguoi_mua_gio_sach, valid_qty, expected):
    """TC_ADD_15 | Ham: xu_ly_them_vao_gio/_ep_so_luong_nguyen; input nguyen hop le."""
    uid = nguoi_mua_gio_sach
    pid, _, price, _ = select_product(3)
    assert_them_thanh_cong(GioHangBus().xu_ly_them_vao_gio(uid, pid, valid_qty, price))
    assert cart_rows(cart_id(uid))[0][1] == expected
