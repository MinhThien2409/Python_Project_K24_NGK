"""Kiem thu XEM GIO HANG voi MySQL that (BUS -> DAO -> DB).

Ke thua va sua 4 test xem gio tu Downloads/test_gio_hang.py.
Pham vi: kiem thu nghiep vu Xem gio hang, khong kiem thu UI/HTTP API.
Vi ket noi MySQL that, day la integration test BUS-DAO-DB, khong phai unit test mock DAO.
Can cac tai khoan seed 'khach1', 'khach2' va san pham trong DB test.
Khong xoa hay thay doi gio hang co san cua nguoi dung.
Chi chay tren database test (khong chay voi database production).
Can dat RUN_REAL_DB_CART_TESTS=1 de xac nhan dung MySQL test.

DANH SACH CAC TEST:
  test_xem_gio_da_co_san_pham: TC01 - Xem gio da co san pham (test goc 1, da chinh sua).
  test_xem_gio_user_chua_co_gio: TC02 - Xem gio khi nguoi dung chua co gio (test goc 2, da chinh sua).
  test_so_luong_san_pham_trong_gio_hien_tai: TC03 - Doi chieu so dong san pham hien tai (test goc 3, da chinh sua).
  test_so_luong_san_pham_trong_gio_sau_khi_cap_nhat: TC04 - So dong tang sau khi them san pham moi (test goc 4, da chinh sua).
  test_xem_gio_da_ton_tai_nhung_rong: TC05 - Gio da ton tai nhung khong co san pham.
  test_xem_gio_dung_mot_san_pham_va_chi_tiet: TC06 - Xem gio co dung mot san pham va kiem tra thong tin.
  test_xem_gio_nhieu_gian_hang: TC07 - Xem san pham thuoc hai gian hang khac nhau.
  test_xem_gio_hai_nguoi_dung_tach_biet: TC08 - Du lieu gio hang duoc tach theo tung nguoi dung.
  test_xem_gio_nhieu_lan_khong_thay_doi_du_lieu: TC09 - Xem gio nhieu lan khong lam thay doi du lieu.
"""
import os
import pytest

from back_end.BUS.GioHangBus import GioHangBus
from back_end.DAO.GioHangDao import GioHangDao
from back_end.DBconnection import DBconnection


@pytest.fixture(scope="module", autouse=True)
def cho_phep_db_test():
    """Bao ve du lieu: khong ket noi/chinh sua MySQL khi chua bat co test."""
    if os.getenv("RUN_REAL_DB_CART_TESTS") != "1":
        pytest.skip("Can RUN_REAL_DB_CART_TESTS=1 va database MySQL danh rieng cho test")


def truy_van(sql, params=()):
    conn = DBconnection.get_connection()
    if conn is None:
        pytest.skip("Khong ket noi duoc MySQL test")
    cursor = conn.cursor()
    try:
        cursor.execute(sql, params)
        return [tuple(row) for row in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


def thuc_thi(sql, params=()):
    conn = DBconnection.get_connection()
    assert conn is not None, "Khong ket noi duoc MySQL test"
    cursor = conn.cursor()
    try:
        cursor.execute(sql, params)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def user_id(username):
    rows = truy_van("SELECT UserId FROM Accounts WHERE Username = ?", (username,))
    if not rows:
        pytest.skip(f"Chua co tai khoan seed {username!r} trong DB test")
    return rows[0][0]


def cart_id_cua(uid):
    rows = truy_van("SELECT CartId FROM Carts WHERE UserId = ? LIMIT 1", (uid,))
    return rows[0][0] if rows else None


def product_ids(cart_id):
    return {r[0] for r in truy_van(
        "SELECT ProductId FROM CartItems WHERE CartId = ?", (cart_id,)
    )}


def san_pham_mau(so_luong=1, nhieu_shop=False):
    rows = truy_van(
        "SELECT ProductId, Price, StoreId FROM Products "
        "WHERE IsActive = 1 AND Quantity >= 1 AND StoreId IS NOT NULL "
        "ORDER BY StoreId, ProductId"
    )
    if nhieu_shop:
        theo_shop = {}
        for row in rows:
            theo_shop.setdefault(row[2], row)
        rows = list(theo_shop.values())
    if len(rows) < so_luong:
        pytest.skip(f"Can it nhat {so_luong} san pham phu hop trong DB test")
    return rows[:so_luong]


@pytest.fixture
def khach1():
    return user_id("khach1")


@pytest.fixture
def khach2():
    return user_id("khach2")


@pytest.fixture
def gio_tam(khach2):
    """Chi dung khach2 neu CHUA co cart. Xoa duy nhat cart duoc tao boi fixture."""
    assert khach2 is not None
    if cart_id_cua(khach2) is not None:
        pytest.skip("khach2 da co gio: khong duoc ghi de/xoa du lieu co san")
    created_cart_id = None
    try:
        created_cart_id = GioHangDao().lay_hoac_tao_gio_hang(khach2)
        assert created_cart_id is not None
        yield khach2, created_cart_id
    finally:
        if created_cart_id is not None:
            # Chi don dung gio moi do fixture tao, khong xoa cart khac.
            thuc_thi("DELETE FROM CartItems WHERE CartId = ?", (created_cart_id,))
            thuc_thi("DELETE FROM Carts WHERE CartId = ? AND UserId = ?",
                      (created_cart_id, khach2))


def them_sp(cart_id, san_pham, so_luong=1):
    pid, gia, _shop_id = san_pham
    assert GioHangDao().them_vao_gio_hang(cart_id, pid, so_luong, float(gia))


def test_xem_gio_da_co_san_pham(khach1):
    """TC01 - Xem gio da co san pham (test goc 1, da chinh sua).
    Ham duoc test: GioHangBus.lay_thong_tin_gio_hang(user_id).
    Ham DAO doi chieu: GioHangDao.lay_gio_hang_id(user_id).
    Dieu kien: khach1 da co gio va it nhat mot dong san pham trong MySQL.
    Kiem tra: BUS tra thanh cong; ma san pham trung DB; du cot thong tin; CartId dung.
    Khong sua du lieu trong gio khach1.
    """
    cart_id = cart_id_cua(khach1)
    if cart_id is None or not product_ids(cart_id):
        pytest.skip("khach1 chua co gio voi san pham de doi chieu")
    assert GioHangDao().lay_gio_hang_id(khach1) == cart_id

    kq = GioHangBus().lay_thong_tin_gio_hang(khach1)

    assert kq["status"] is True
    assert kq["message"] == "Thành công"
    assert {row["ProductId"] for row in kq["data"]} == product_ids(cart_id)
    for row in kq["data"]:
        assert {"CartId", "ProductId", "Quantity", "UnitPrice",
                "ProductName", "StoreId", "StoreName"} <= row.keys()
        assert row["CartId"] == cart_id


def test_xem_gio_user_chua_co_gio(khach2):
    """TC02 - Xem gio khi nguoi dung chua co gio (test goc 2, da chinh sua).
    Ham duoc test: GioHangBus.lay_thong_tin_gio_hang(user_id).
    Dieu kien: khach2 chua co ban ghi Carts.
    Kiem tra: status True, thong bao gio trong, data []; xem gio khong tu tao cart.
    """
    if cart_id_cua(khach2) is not None:
        pytest.skip("khach2 da co gio, khong xoa du lieu co san")
    kq = GioHangBus().lay_thong_tin_gio_hang(khach2)
    assert kq == {"status": True, "message": "Giỏ hàng trống", "data": []}
    assert cart_id_cua(khach2) is None


def test_so_luong_san_pham_trong_gio_hien_tai(khach1):
    """TC03 - Doi chieu so dong san pham hien tai (test goc 3, da chinh sua).
    Ham duoc test: GioHangBus.lay_thong_tin_gio_hang(user_id).
    Dieu kien: khach1 da co ban ghi Carts.
    Kiem tra: len(data) cua BUS bang COUNT(*) trong CartItems.
    Khong dung gia tri co dinh 4 vi DB that co the thay doi.
    """
    cart_id = cart_id_cua(khach1)
    if cart_id is None:
        pytest.skip("khach1 chua co cart")
    so_dong_db = truy_van(
        "SELECT COUNT(*) FROM CartItems WHERE CartId = ?", (cart_id,)
    )[0][0]
    kq = GioHangBus().lay_thong_tin_gio_hang(khach1)
    assert kq["status"] is True
    assert len(kq["data"]) == so_dong_db


def test_so_luong_san_pham_trong_gio_sau_khi_cap_nhat(gio_tam):
    """TC04 - So dong tang sau khi them san pham moi (test goc 4, da chinh sua).
    Ham duoc test: GioHangBus.lay_thong_tin_gio_hang(user_id).
    Ham DAO chuan bi: GioHangDao.them_vao_gio_hang(...).
    Dieu kien: gio test ban dau rong; co hai san pham dang ban khac nhau.
    Thao tac: them san pham thu nhat, doc gio; them san pham thu hai, doc lai.
    Kiem tra: so dong tu 1 thanh 2, dung hai ProductId; fixture don du lieu.
    """
    uid, cart_id = gio_tam
    sp1, sp2 = san_pham_mau(2)
    them_sp(cart_id, sp1)
    truoc = GioHangBus().lay_thong_tin_gio_hang(uid)
    assert len(truoc["data"]) == 1

    them_sp(cart_id, sp2)
    sau = GioHangBus().lay_thong_tin_gio_hang(uid)
    assert sau["status"] is True
    assert len(sau["data"]) == len(truoc["data"]) + 1
    assert {x["ProductId"] for x in sau["data"]} == {sp1[0], sp2[0]}


def test_xem_gio_da_ton_tai_nhung_rong(gio_tam):
    """TC05 - Gio da ton tai nhung khong co san pham.
    Ham duoc test: GioHangBus.lay_thong_tin_gio_hang(user_id).
    Dieu kien: co CartId nhung khong co dong CartItems.
    Kiem tra: status True, message 'Thanh cong', data []; CartId duoc giu nguyen.
    """
    uid, cart_id = gio_tam
    kq = GioHangBus().lay_thong_tin_gio_hang(uid)
    assert kq == {"status": True, "message": "Thành công", "data": []}
    assert cart_id_cua(uid) == cart_id


def test_xem_gio_dung_mot_san_pham_va_chi_tiet(gio_tam):
    """TC06 - Xem gio co dung mot san pham va kiem tra thong tin.
    Ham duoc test: GioHangBus.lay_thong_tin_gio_hang(user_id).
    Dieu kien: tao gio test va them mot san pham voi so luong 2.
    Kiem tra: dung mot dong, ProductId, Quantity, UnitPrice, StoreId va ProductName.
    Gia mong doi lay tu san pham trong MySQL, khong hard-code.
    """
    uid, cart_id = gio_tam
    sp = san_pham_mau(1)[0]
    them_sp(cart_id, sp, so_luong=2)
    kq = GioHangBus().lay_thong_tin_gio_hang(uid)
    assert kq["status"] is True
    assert len(kq["data"]) == 1
    dong = kq["data"][0]
    assert dong["ProductId"] == sp[0]
    assert dong["Quantity"] == 2
    assert float(dong["UnitPrice"]) == pytest.approx(float(sp[1]))
    assert dong["StoreId"] == sp[2]
    assert dong["ProductName"] is not None


def test_xem_gio_nhieu_gian_hang(gio_tam):
    """TC07 - Xem san pham thuoc hai gian hang khac nhau.
    Ham duoc test: GioHangBus.lay_thong_tin_gio_hang(user_id).
    Dieu kien: DB co it nhat hai san pham thuoc hai StoreId khac nhau.
    Kiem tra: BUS tra du ca hai ProductId va StoreId; khong bo sot gian hang.
    """
    uid, cart_id = gio_tam
    sp1, sp2 = san_pham_mau(2, nhieu_shop=True)
    them_sp(cart_id, sp1)
    them_sp(cart_id, sp2)
    kq = GioHangBus().lay_thong_tin_gio_hang(uid)
    assert kq["status"] is True
    assert {dong["ProductId"] for dong in kq["data"]} == {sp1[0], sp2[0]}
    assert {dong["StoreId"] for dong in kq["data"]} == {sp1[2], sp2[2]}


def test_xem_gio_hai_nguoi_dung_tach_biet(gio_tam, khach1):
    """TC08 - Du lieu gio hang duoc tach theo tung nguoi dung.
    Ham duoc test: GioHangBus.lay_thong_tin_gio_hang(user_id).
    Dieu kien: khach1 va khach2 la hai user khac nhau; them SP vao gio tam khach2.
    Kiem tra: gio khach2 co CartId cua khach2; gio khach1 khong lan CartId do.
    Chi xac nhan tach du lieu BUS/DAO; khong kiem tra phan quyen API.
    """
    uid, cart_id = gio_tam
    if uid == khach1:
        pytest.skip("Hai tai khoan seed trung UserId")
    sp = san_pham_mau(1)[0]
    them_sp(cart_id, sp)
    gio_a = GioHangBus().lay_thong_tin_gio_hang(uid)
    gio_b = GioHangBus().lay_thong_tin_gio_hang(khach1)
    assert {r["CartId"] for r in gio_a["data"]} == {cart_id}
    other_id = cart_id_cua(khach1)
    if other_id is None:
        assert gio_b["data"] == []
    else:
        assert all(r["CartId"] == other_id for r in gio_b["data"])
        assert other_id != cart_id


def test_xem_gio_nhieu_lan_khong_thay_doi_du_lieu(gio_tam):
    """TC09 - Xem gio nhieu lan khong lam thay doi du lieu.
    Ham duoc test: GioHangBus.lay_thong_tin_gio_hang(user_id).
    Dieu kien: gio test co mot san pham.
    Thao tac: goi lay_thong_tin_gio_hang hai lan lien tiep.
    Kiem tra: hai ket qua giong nhau; ProductId va CartId trong DB khong doi.
    """
    uid, cart_id = gio_tam
    them_sp(cart_id, san_pham_mau(1)[0])
    ids_truoc = product_ids(cart_id)
    lan_1 = GioHangBus().lay_thong_tin_gio_hang(uid)
    lan_2 = GioHangBus().lay_thong_tin_gio_hang(uid)
    assert lan_1 == lan_2
    assert product_ids(cart_id) == ids_truoc
    assert cart_id_cua(uid) == cart_id