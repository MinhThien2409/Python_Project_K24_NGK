import pytest
from back_end.DAO.GioHangDao import GioHangDao
from back_end.BUS.GioHangBus import GioHangBus
from back_end.DBconnection import DBconnection


SO_SAN_PHAM_HIEN_TAI = 4


@pytest.fixture
def khach2():
    user_id = lay_user_id("khach2")
    def don():
        cart_id = lay_cart_id_tu_db(user_id)
        if cart_id:
            _truy_van("DELETE FROM CartItems WHERE CartId = ?", (cart_id,))
            _truy_van("DELETE FROM Carts WHERE CartId = ?", (cart_id,))
    don()          # đảm bảo sạch trước test
    yield user_id
    don()          # dọn sau test, kể cả khi test fail


def _truy_van(sql, params=()):
    conn = DBconnection.get_connection()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        if sql.lstrip().upper().startswith("SELECT"):
            return [tuple(r) for r in cur.fetchall()]
        conn.commit()
        return []
    finally:
        cur.close()
        conn.close()

def lay_user_id(username):
    rows = _truy_van("SELECT UserId FROM Accounts WHERE Username = ?", (username,))
    assert rows, f"Không có username '{username}' trong DB"
    return rows[0][0]


def lay_cart_id_tu_db(user_id):
    rows = _truy_van("SELECT CartId FROM Carts WHERE UserId = ?", (user_id,))
    return rows[0][0] if rows else None


def lay_san_pham_tu_db(cart_id):
    rows = _truy_van("SELECT ProductId FROM CartItems WHERE CartId = ?", (cart_id,))
    return {r[0] for r in rows}

def lay_n_san_pham_dang_ban(n):
    """Lấy n sản phẩm IsActive=1, còn hàng; không đủ thì skip test."""
    rows = _truy_van(
        "SELECT ProductId, Price FROM Products "
        "WHERE IsActive = 1 AND Quantity >= 1 ORDER BY ProductId LIMIT ?",
        (n,),
    )
    if len(rows) < n:
        pytest.skip(f"Không đủ {n} sản phẩm IsActive=1 còn hàng trong DB test")
    return rows
def tao_gio_voi_san_pham(user_id, danh_sach_sp):
    """Dựng sẵn giỏ cho user bằng DAO, mỗi sản phẩm số lượng 1. Trả về cart_id."""
    dao = GioHangDao()
    cart_id = dao.lay_hoac_tao_gio_hang(user_id)
    assert cart_id, "Chuẩn bị sai: không tạo được giỏ"
    for product_id, gia in danh_sach_sp:
        assert dao.them_vao_gio_hang(cart_id, product_id, 1, float(gia))
    dao.cap_nhat_tong_tien(cart_id)
    return cart_id
def don_gio(user_id):
    """Xoá sạch CartItems và Carts của user (dùng trước và sau test)."""
    cart_id = lay_cart_id_tu_db(user_id)
    if cart_id:
        _truy_van("DELETE FROM CartItems WHERE CartId = ?", (cart_id,))
        _truy_van("DELETE FROM Carts WHERE CartId = ?", (cart_id,))

@pytest.fixture
def khach1():
    return lay_user_id("khach1")


@pytest.fixture
def khach2():
    return lay_user_id("khach2")   # tài khoản chưa có giỏ


@pytest.fixture
def khach3():
    return lay_user_id("khach3")
@pytest.fixture
def khach_xoa():
    """khach2 bắt đầu và kết thúc mỗi test ở trạng thái chưa có giỏ,
    nên không ảnh hưởng các test xem giỏ (khach1) hay test thêm giỏ (khach3)."""
    user_id = lay_user_id("khach2")
    don_gio(user_id)
    yield user_id
    don_gio(user_id)


def test_xem_gio_da_co_san_pham(khach1):
    cart_id_db = lay_cart_id_tu_db(khach1)
    assert cart_id_db is not None, "khach1 chưa có giỏ trong DB"
    assert GioHangDao().lay_gio_hang_id(khach1) == cart_id_db

    kq = GioHangBus().lay_thong_tin_gio_hang(khach1)

    assert kq["status"] is True
    assert len(kq["data"]) > 0, "Giỏ có sản phẩm nhưng BUS trả rỗng"
    assert {d["ProductId"] for d in kq["data"]} == lay_san_pham_tu_db(cart_id_db)
    for dong in kq["data"]:
        assert {"CartId", "ProductId", "Quantity", "UnitPrice", "ProductName"} <= dong.keys()
        assert dong["CartId"] == cart_id_db


def test_xem_gio_user_chua_co_gio(khach2):
    assert lay_cart_id_tu_db(khach2) is None, "Chuẩn bị sai: khach2 đã có giỏ"
    assert GioHangDao().lay_gio_hang_id(khach2) is None

    kq = GioHangBus().lay_thong_tin_gio_hang(khach2)
    assert kq["status"] is True
    assert kq["data"] == []
    assert lay_cart_id_tu_db(khach2) is None



def test_so_luong_san_pham_trong_gio_hien_tai(khach1):

    kq = GioHangBus().lay_thong_tin_gio_hang(khach1)
    assert kq["status"] is True
    assert len(kq["data"]) == SO_SAN_PHAM_HIEN_TAI


def test_so_luong_san_pham_trong_gio_sau_khi_cap_nhat(khach1):

    kq = GioHangBus().lay_thong_tin_gio_hang(khach1)
    assert kq["status"] is True
    assert len(kq["data"]) == SO_SAN_PHAM_HIEN_TAI + 1


    #tăng sl sản phẩm trong giỏ hàng khi chưa cs sản phẩm



def lay_so_luong_trong_gio(cart_id, product_id):
    rows = _truy_van(
        "SELECT Quantity FROM CartItems WHERE CartId = ? AND ProductId = ?",
        (cart_id, product_id),
    )
    return rows[0][0] if rows else None


def lay_san_pham_dang_ban_con_hang(ton_kho_toi_thieu=5):
    """Tìm 1 ProductId đang active, IsActive=1, Quantity >= ngưỡng."""
    rows = _truy_van(
        "SELECT ProductId, Quantity, Price FROM Products "
        "WHERE IsActive = 1 AND Quantity >= ? ORDER BY ProductId LIMIT 1",
        (ton_kho_toi_thieu,),
    )
    return rows[0] if rows else None


def lay_san_pham_bi_an():
    """Tìm 1 ProductId có IsActive = 0."""
    rows = _truy_van(
        "SELECT ProductId, Quantity, Price FROM Products WHERE IsActive = 0 LIMIT 1"
    )
    return rows[0] if rows else None


def lay_product_id_khong_ton_tai():
    rows = _truy_van("SELECT COALESCE(MAX(ProductId), 0) FROM Products")
    return int(rows[0][0]) + 100000


def xoa_cart_item(cart_id, product_id):
    _truy_van(
        "DELETE FROM CartItems WHERE CartId = ? AND ProductId = ?",
        (cart_id, product_id),
    )


def dat_lai_so_luong_san_pham(product_id, quantity):
    """Khôi phục Quantity gốc của sản phẩm sau khi test trừ/cộng kho."""
    _truy_van(
        "UPDATE Products SET Quantity = ? WHERE ProductId = ?",
        (quantity, product_id),
    )


def test_them_san_pham_dang_ban_con_hang_vao_gio_rong(khach3):
    sp = lay_san_pham_dang_ban_con_hang(ton_kho_toi_thieu=5)
    if not sp:
        pytest.skip("Không có sản phẩm IsActive=1 với Quantity>=5 trong DB test")
    product_id, _ton_kho, gia = sp

    cart_id_truoc = lay_cart_id_tu_db(khach3)
    if cart_id_truoc:
        xoa_cart_item(cart_id_truoc, product_id)

    try:
        kq = GioHangBus().xu_ly_them_vao_gio(khach3, product_id, 3, float(gia))

        assert kq["status"] is True
        cart_id = lay_cart_id_tu_db(khach3)
        assert cart_id is not None
        assert lay_so_luong_trong_gio(cart_id, product_id) == 3
    finally:
        cart_id = lay_cart_id_tu_db(khach3)
        if cart_id:
            xoa_cart_item(cart_id, product_id)


def test_them_san_pham_da_co_trong_gio_cong_don(khach3):
    sp = lay_san_pham_dang_ban_con_hang(ton_kho_toi_thieu=10)
    if not sp:
        pytest.skip("Không có sản phẩm IsActive=1 với Quantity>=10 trong DB test")
    product_id, _ton_kho, gia = sp

    cart_id_truoc = lay_cart_id_tu_db(khach3)
    if cart_id_truoc:
        xoa_cart_item(cart_id_truoc, product_id)

    try:
        bus = GioHangBus()
        bus.xu_ly_them_vao_gio(khach3, product_id, 2, float(gia))
        kq = bus.xu_ly_them_vao_gio(khach3, product_id, 3, float(gia))

        assert kq["status"] is True
        cart_id = lay_cart_id_tu_db(khach3)
        assert lay_so_luong_trong_gio(cart_id, product_id) == 5
    finally:
        cart_id = lay_cart_id_tu_db(khach3)
        if cart_id:
            xoa_cart_item(cart_id, product_id)


def test_them_san_pham_khong_ton_tai(khach3):
    product_id = lay_product_id_khong_ton_tai()
    cart_id_truoc = lay_cart_id_tu_db(khach3)
    sl_truoc = len(lay_san_pham_tu_db(cart_id_truoc)) if cart_id_truoc else 0

    kq = GioHangBus().xu_ly_them_vao_gio(khach3, product_id, 1, 10000.0)

    assert kq["status"] is False
    assert kq["message"] == "Sản phẩm không còn kinh doanh!"
    cart_id = lay_cart_id_tu_db(khach3)
    if cart_id:
        assert len(lay_san_pham_tu_db(cart_id)) == sl_truoc


def test_them_san_pham_bi_an_khong_con_kinh_doanh(khach3):
    sp = lay_san_pham_bi_an()
    if not sp:
        pytest.skip("Không có sản phẩm IsActive=0 trong DB test")
    product_id, _ton_kho, gia = sp

    kq = GioHangBus().xu_ly_them_vao_gio(khach3, product_id, 1, float(gia))

    assert kq["status"] is False
    assert kq["message"] == "Sản phẩm không còn kinh doanh!"


def test_them_san_pham_vuot_ton_kho(khach3):
    sp = lay_san_pham_dang_ban_con_hang(ton_kho_toi_thieu=1)
    if not sp:
        pytest.skip("Không có sản phẩm IsActive=1 với Quantity>=1 trong DB test")
    product_id, ton_kho, gia = sp

    cart_id_truoc = lay_cart_id_tu_db(khach3)
    if cart_id_truoc:
        xoa_cart_item(cart_id_truoc, product_id)

    try:
        kq = GioHangBus().xu_ly_them_vao_gio(khach3, product_id, ton_kho + 1, float(gia))

        assert kq["status"] is False
        assert "vượt tồn kho" in kq["message"]
        assert str(ton_kho) in kq["message"]
        cart_id = lay_cart_id_tu_db(khach3)
        if cart_id:
            assert lay_so_luong_trong_gio(cart_id, product_id) is None
    finally:
        cart_id = lay_cart_id_tu_db(khach3)
        if cart_id:
            xoa_cart_item(cart_id, product_id)


def test_them_san_pham_cong_don_vuot_ton_kho(khach3):
    sp = lay_san_pham_dang_ban_con_hang(ton_kho_toi_thieu=4)
    if not sp:
        pytest.skip("Không có sản phẩm IsActive=1 với Quantity>=4 trong DB test")
    product_id, ton_kho, gia = sp
    # Mỗi lần thêm bằng khoảng nửa tồn kho, cộng dồn sẽ vượt
    moi_lan = (ton_kho // 2) + 1

    cart_id_truoc = lay_cart_id_tu_db(khach3)
    if cart_id_truoc:
        xoa_cart_item(cart_id_truoc, product_id)

    try:
        bus = GioHangBus()
        kq1 = bus.xu_ly_them_vao_gio(khach3, product_id, moi_lan, float(gia))
        kq2 = bus.xu_ly_them_vao_gio(khach3, product_id, moi_lan, float(gia))

        assert kq1["status"] is True
        assert kq2["status"] is False
        assert "vượt tồn kho" in kq2["message"]
        cart_id = lay_cart_id_tu_db(khach3)
        assert lay_so_luong_trong_gio(cart_id, product_id) == moi_lan
    finally:
        cart_id = lay_cart_id_tu_db(khach3)
        if cart_id:
            xoa_cart_item(cart_id, product_id)


@pytest.mark.parametrize("so_luong_khong_hop_le", [0, -1, "abc", "", None, 1.5, "1.5"])
def test_them_san_pham_so_luong_khong_hop_le(khach3, so_luong_khong_hop_le):
    sp = lay_san_pham_dang_ban_con_hang(ton_kho_toi_thieu=1)
    if not sp:
        pytest.skip("Không có sản phẩm IsActive=1 với Quantity>=1 trong DB test")
    product_id, _ton_kho, gia = sp

    kq = GioHangBus().xu_ly_them_vao_gio(khach3, product_id, so_luong_khong_hop_le, float(gia))

    assert kq["status"] is False
    assert kq["message"] == "Thông tin sản phẩm không hợp lệ!"


def test_them_san_pham_thieu_user_id():
    sp = lay_san_pham_dang_ban_con_hang(ton_kho_toi_thieu=1)
    if not sp:
        pytest.skip("Không có sản phẩm IsActive=1 với Quantity>=1 trong DB test")
    product_id, _ton_kho, gia = sp

    kq = GioHangBus().xu_ly_them_vao_gio(None, product_id, 1, float(gia))

    assert kq["status"] is False
    assert kq["message"] == "Thông tin sản phẩm không hợp lệ!"


def test_them_san_pham_thieu_product_id(khach3):
    kq = GioHangBus().xu_ly_them_vao_gio(khach3, None, 1, 10000.0)

    assert kq["status"] is False
    assert kq["message"] == "Thông tin sản phẩm không hợp lệ!"


def test_them_san_pham_khi_user_chua_co_gio_hang(khach2):
    assert lay_cart_id_tu_db(khach2) is None, "Chuẩn bị sai: khach2 đã có giỏ"
    sp = lay_san_pham_dang_ban_con_hang(ton_kho_toi_thieu=1)
    if not sp:
        pytest.skip("Không có sản phẩm IsActive=1 với Quantity>=1 trong DB test")
    product_id, _ton_kho, gia = sp

    try:
        kq = GioHangBus().xu_ly_them_vao_gio(khach2, product_id, 1, float(gia))

        assert kq["status"] is True
        cart_id_moi = lay_cart_id_tu_db(khach2)
        assert cart_id_moi is not None
        assert lay_so_luong_trong_gio(cart_id_moi, product_id) == 1
    finally:
        cart_id = lay_cart_id_tu_db(khach2)
        if cart_id:
            _truy_van("DELETE FROM CartItems WHERE CartId = ?", (cart_id,))
            _truy_van("DELETE FROM Carts WHERE CartId = ?", (cart_id,))


# ───────────── xoa_khoi_gio ─────────────

def test_xoa_san_pham_co_trong_gio(khach_xoa):
    sp = lay_n_san_pham_dang_ban(2)
    cart_id = tao_gio_voi_san_pham(khach_xoa, sp)
    can_xoa, giu_lai = sp[0][0], sp[1][0]

    kq = GioHangBus().xoa_khoi_gio(khach_xoa, can_xoa)

    assert kq["status"] is True
    assert kq["message"] == "Đã xóa sản phẩm khỏi giỏ hàng!"
    assert lay_san_pham_tu_db(cart_id) == {giu_lai}


def test_xoa_san_pham_khong_co_trong_gio(khach_xoa):
    sp = lay_n_san_pham_dang_ban(2)
    cart_id = tao_gio_voi_san_pham(khach_xoa, sp[:1])
    khong_co = sp[1][0]

    kq = GioHangBus().xoa_khoi_gio(khach_xoa, khong_co)

    assert kq["status"] is False
    assert kq["message"] == "Không tìm thấy sản phẩm trong giỏ!"
    assert lay_san_pham_tu_db(cart_id) == {sp[0][0]}


def test_xoa_san_pham_user_chua_co_gio(khach_xoa):
    assert lay_cart_id_tu_db(khach_xoa) is None, "Chuẩn bị sai: user đã có giỏ"
    sp = lay_n_san_pham_dang_ban(1)

    kq = GioHangBus().xoa_khoi_gio(khach_xoa, sp[0][0])

    assert kq["status"] is False
    assert kq["message"] == "Không tìm thấy giỏ hàng!"
    assert lay_cart_id_tu_db(khach_xoa) is None


@pytest.mark.parametrize("product_id_khong_hop_le", [None, "abc", ""])
def test_xoa_san_pham_product_id_khong_hop_le(khach_xoa, product_id_khong_hop_le):
    sp = lay_n_san_pham_dang_ban(1)
    cart_id = tao_gio_voi_san_pham(khach_xoa, sp)

    kq = GioHangBus().xoa_khoi_gio(khach_xoa, product_id_khong_hop_le)

    assert kq["status"] is False
    assert kq["message"] == "Không tìm thấy sản phẩm trong giỏ!"
    assert lay_san_pham_tu_db(cart_id) == {sp[0][0]}


# ───────────── xoa_toan_bo_gio ─────────────

def test_xoa_toan_bo_gio_co_san_pham(khach_xoa):
    cart_id = tao_gio_voi_san_pham(khach_xoa, lay_n_san_pham_dang_ban(3))
    assert len(lay_san_pham_tu_db(cart_id)) == 3

    kq = GioHangBus().xoa_toan_bo_gio(khach_xoa)

    assert kq["status"] is True
    assert kq["message"] == "Đã xóa giỏ hàng!"
    assert lay_san_pham_tu_db(cart_id) == set()
    # Hàm chỉ xoá CartItems, bản ghi Carts vẫn còn
    assert lay_cart_id_tu_db(khach_xoa) == cart_id


def test_xoa_toan_bo_gio_user_chua_co_gio(khach_xoa):
    assert lay_cart_id_tu_db(khach_xoa) is None, "Chuẩn bị sai: user đã có giỏ"

    kq = GioHangBus().xoa_toan_bo_gio(khach_xoa)

    assert kq["status"] is False
    assert kq["message"] == "Không tìm thấy giỏ hàng!"


def test_xoa_toan_bo_gio_gio_dang_rong(khach_xoa):
    cart_id = GioHangDao().lay_hoac_tao_gio_hang(khach_xoa)
    assert lay_san_pham_tu_db(cart_id) == set()

    kq = GioHangBus().xoa_toan_bo_gio(khach_xoa)

    assert kq["status"] is True
    assert kq["message"] == "Đã xóa giỏ hàng!"


# ───────────── xoa_cac_san_pham ─────────────

def test_xoa_cac_san_pham_giu_lai_mon_chua_chon(khach_xoa):
    sp = lay_n_san_pham_dang_ban(3)
    cart_id = tao_gio_voi_san_pham(khach_xoa, sp)
    can_xoa = [sp[0][0], sp[1][0]]
    giu_lai = sp[2][0]

    kq = GioHangBus().xoa_cac_san_pham(khach_xoa, can_xoa)

    assert kq["status"] is True
    assert kq["message"] == "Đã xóa sản phẩm đã mua khỏi giỏ hàng!"
    assert lay_san_pham_tu_db(cart_id) == {giu_lai}


def test_xoa_cac_san_pham_cap_nhat_tong_tien(khach_xoa):
    sp = lay_n_san_pham_dang_ban(3)
    cart_id = tao_gio_voi_san_pham(khach_xoa, sp)

    kq = GioHangBus().xoa_cac_san_pham(khach_xoa, [sp[0][0]])

    assert kq["status"] is True
    tong_gio = _truy_van("SELECT TotalAmount FROM Carts WHERE CartId = ?", (cart_id,))[0][0]
    tong_thuc = _truy_van(
        "SELECT COALESCE(SUM(Quantity * UnitPrice), 0) FROM CartItems WHERE CartId = ?",
        (cart_id,),
    )[0][0]
    assert float(tong_gio) == float(tong_thuc)


@pytest.mark.parametrize("ds_khong_hop_le", [[], None, ["abc"], [None, ""]])
def test_xoa_cac_san_pham_danh_sach_khong_hop_le(khach_xoa, ds_khong_hop_le):
    sp = lay_n_san_pham_dang_ban(1)
    cart_id = tao_gio_voi_san_pham(khach_xoa, sp)

    kq = GioHangBus().xoa_cac_san_pham(khach_xoa, ds_khong_hop_le)

    assert kq["status"] is False
    assert kq["message"] == "Chưa chọn sản phẩm nào để xóa!"
    assert lay_san_pham_tu_db(cart_id) == {sp[0][0]}


def test_xoa_cac_san_pham_khong_co_trong_gio(khach_xoa):
    sp = lay_n_san_pham_dang_ban(2)
    cart_id = tao_gio_voi_san_pham(khach_xoa, sp[:1])

    kq = GioHangBus().xoa_cac_san_pham(khach_xoa, [sp[1][0]])

    assert kq["status"] is False
    assert kq["message"] == "Lỗi xóa giỏ hàng!"
    assert lay_san_pham_tu_db(cart_id) == {sp[0][0]}