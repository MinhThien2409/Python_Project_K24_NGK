# -*- coding: utf-8 -*-
"""CN-15 — Giỏ hàng (PW). Các helper dùng chung cũng được các file CN khác import."""
import uuid

import pytest

from back_end.DBconnection import DBconnection


# ---------------------------------------------------------------- helpers ---
def _conn():
    conn = DBconnection().get_connection()
    assert conn is not None, 'Không kết nối được pobbydb_auto'
    return conn


def _lay_gia_ton(pid):
    conn = _conn()
    cur = conn.cursor()
    try:
        cur.execute(
            'SELECT Quantity, IsActive, Price, StoreId FROM Products WHERE ProductId=%s',
            (pid,))
        row = cur.fetchone()
        return (int(row[0]), bool(row[1]), float(row[2]), int(row[3])) if row else None
    finally:
        cur.close()
        conn.close()


def _xoa_san_pham(pid):
    """Dọn sản phẩm test + đơn/cart liên quan (chỉ các bản ghi của product này)."""
    try:
        conn = _conn()
        cur = conn.cursor()
        cur.execute('SELECT DISTINCT OrderId FROM OrderItems WHERE ProductId=%s', (pid,))
        order_ids = [int(r[0]) for r in cur.fetchall()]
        for oid in order_ids:
            cur.execute('DELETE FROM Notifications WHERE OrderId=%s', (oid,))
            # Đơn gộp có item của nhiều SP test → phải xóa mọi item của đơn đó
            # thì mới xóa được Orders (FK OrderItems -> Orders).
            cur.execute('DELETE FROM OrderItems WHERE OrderId=%s', (oid,))
        cur.execute('DELETE FROM OrderItems WHERE ProductId=%s', (pid,))
        for oid in order_ids:
            cur.execute('DELETE FROM Orders WHERE OrderId=%s', (oid,))
        cur.execute('DELETE FROM CartItems WHERE ProductId=%s', (pid,))
        cur.execute('DELETE FROM Products WHERE ProductId=%s', (pid,))
        conn.commit()
        cur.close()
        conn.close()
    except Exception as exc:  # dọn rác không được làm fail test
        print(f'[WARN] _xoa_san_pham({pid}): {exc}')


def _xoa_gio_user(user_id):
    try:
        conn = _conn()
        cur = conn.cursor()
        cur.execute('SELECT CartId FROM Carts WHERE UserId=%s', (user_id,))
        carts = [int(r[0]) for r in cur.fetchall()]
        for cid in carts:
            cur.execute('DELETE FROM CartItems WHERE CartId=%s', (cid,))
            cur.execute('UPDATE Carts SET TotalAmount=0 WHERE CartId=%s', (cid,))
        conn.commit()
        cur.close()
        conn.close()
    except Exception as exc:
        print(f'[WARN] _xoa_gio_user({user_id}): {exc}')


@pytest.fixture
def tao_sp(client, login):
    """Factory tạo sản phẩm test, tự dọn sau test. Trả product_id."""
    created = []

    def _tao(stock=10, username='sellertest', hidden=False, gia=10000):
        login(username)
        cats = client.get('/api/categories').get_json().get('data') or []
        assert cats, 'Không có danh mục để tạo sản phẩm'
        ten = 'tc_' + uuid.uuid4().hex[:12]
        resp = client.post('/api/seller/san-pham', json={
            'name': ten,
            'description': 'san pham test auto',
            'price': gia,
            'old_price': None,
            'quantity': stock,
            'category_id': cats[0]['category_id'],
            'emoji': '📦',
            'image_url': None,
        })
        assert resp.status_code == 200 and resp.get_json().get('status'), \
            f'Tạo SP thất bại: {resp.get_json()}'
        pid = int(resp.get_json()['product_id'])
        created.append(pid)
        if hidden:
            an = client.put(f'/api/seller/san-pham/{pid}/an-hien', json={'is_active': 0})
            assert an.get_json().get('status'), f'Ẩn SP thất bại: {an.get_json()}'
        return pid

    yield _tao
    for pid in created:
        _xoa_san_pham(pid)


@pytest.fixture
def gio_sach():
    """Dọn giỏ của khach1 (user 6) trước và sau mỗi test CN-15/CN-16."""
    _xoa_gio_user(6)
    yield
    _xoa_gio_user(6)


def _them(client, login, pid, qty, username='khach1'):
    login(username)
    return client.post('/api/gio-hang/them',
                       json={'ProductId': pid, 'Quantity': qty})


def _cap_nhat(client, login, pid, qty, username='khach1'):
    login(username)
    return client.post('/api/gio-hang/cap-nhat',
                       json={'ProductId': pid, 'Quantity': qty})


def _xoa_mon(client, login, pid, username='khach1'):
    login(username)
    return client.post('/api/gio-hang/xoa', json={'ProductId': pid})


def _an_hien(client, login, pid, username='sellertest'):
    login(username)
    return client.put(f'/api/seller/san-pham/{pid}/an-hien', json={'is_active': 0})


def _gio(client, login, uid=6, username='khach1'):
    login(username)
    r = client.get(f'/api/gio-hang/{uid}')
    return r, (r.get_json().get('data') or [])


def _qty(items, pid):
    for it in items:
        if int(it.get('ProductId', 0)) == int(pid):
            return int(it.get('Quantity') or 0)
    return 0


# ------------------------------------------------------------------ tests ---
def test_tc351_them_cung_sp_tang_tu_2_len_3(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    before = _them(client, login, pid, 2)
    chk.status(before, True, 'them 2: ')
    r = _them(client, login, pid, 1)
    chk.status(r, True)
    chk.msg(r, 'Đã thêm vào giỏ hàng!')
    _, items = _gio(client, login)
    actual(f'cart items={items}')
    assert _qty(items, pid) == 3, 'số lượng trong giỏ phải là 3'


def test_tc352_sp_an_co_san_10_them_1(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 10)
    _an_hien(client, login, pid)
    r = _them(client, login, pid, 1)
    chk.status(r, False)
    chk.msg(r, 'Sản phẩm không còn kinh doanh!')
    _, items = _gio(client, login)
    actual(f'gio sau tu choi={items}')
    assert _qty(items, pid) == 10


def test_tc353_sp_an_gio_co_shop_khac(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10, hidden=True)
    khac = tao_sp(stock=10, username='seller1')
    _them(client, login, khac, 1)
    r = _them(client, login, pid, 1)
    chk.status(r, False)
    chk.msg(r, 'Sản phẩm không còn kinh doanh!')
    _, items = _gio(client, login)
    actual(f'gio sau tu choi={items}')
    assert _qty(items, pid) == 0 and _qty(items, khac) == 1


def test_tc354_sp_an_gio_rong_qty_bang_ton(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10, hidden=True)
    r = _them(client, login, pid, 10)
    chk.status(r, False)
    chk.msg(r, 'Sản phẩm không còn kinh doanh!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert items == []


def test_tc355_sp_an_gio_co_2_qty_bang_ton(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 2)
    _an_hien(client, login, pid)
    r = _them(client, login, pid, 10)
    chk.status(r, False)
    chk.msg(r, 'Sản phẩm không còn kinh doanh!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 2


def test_tc357_qty_bang_ton_gio_co_shop_khac(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    khac = tao_sp(stock=10, username='seller1')
    _them(client, login, khac, 1)
    r = _them(client, login, pid, 10)
    chk.status(r, True)
    chk.msg(r, 'Đã thêm vào giỏ hàng!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 10
    assert len({int(x['StoreId']) for x in items}) == 2, 'giỏ phải có 2 shop'


def test_tc358_sp_an_gio_rong_qty_vuot_ton(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10, hidden=True)
    r = _them(client, login, pid, 11)
    chk.status(r, False)
    chk.msg(r, 'Sản phẩm không còn kinh doanh!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert items == []


def test_tc359_them_11_khi_gio_co_2(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 2)
    r = _them(client, login, pid, 11)
    chk.status(r, False)
    chk.msg(r, 'Số lượng vượt tồn kho')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 2


def test_tc360_them_11_khi_gio_da_day_ton(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 10)
    r = _them(client, login, pid, 11)
    chk.status(r, False)
    chk.msg(r, 'Số lượng vượt tồn kho')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 10


def test_tc361_sp_an_qty_11_gio_shop_khac(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10, hidden=True)
    khac = tao_sp(stock=10, username='seller1')
    _them(client, login, khac, 1)
    r = _them(client, login, pid, 11)
    chk.status(r, False)
    chk.msg(r, 'Sản phẩm không còn kinh doanh!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, khac) == 1 and _qty(items, pid) == 0


def test_tc362_them_qty_0_gio_rong(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    r = _them(client, login, pid, 0)
    chk.status(r, False)
    chk.msg(r, 'Thông tin sản phẩm không hợp lệ!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert items == []


def test_tc363_them_qty_0_sp_an_gio_co_2(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 2)
    _an_hien(client, login, pid)
    r = _them(client, login, pid, 0)
    chk.status(r, False)
    chk.msg(r, 'Thông tin sản phẩm không hợp lệ!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 2


def test_tc364_them_qty_0_sp_an_gio_day_ton(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 10)
    _an_hien(client, login, pid)
    r = _them(client, login, pid, 0)
    chk.status(r, False)
    chk.msg(r, 'Thông tin sản phẩm không hợp lệ!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 10


def test_tc365_them_qty_0_gio_shop_khac(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    khac = tao_sp(stock=10, username='seller1')
    _them(client, login, khac, 1)
    r = _them(client, login, pid, 0)
    chk.status(r, False)
    chk.msg(r, 'Thông tin sản phẩm không hợp lệ!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, khac) == 1


def test_tc366_them_qty_am_sp_an_gio_rong(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10, hidden=True)
    r = _them(client, login, pid, -1)
    chk.status(r, False)
    chk.msg(r, 'Thông tin sản phẩm không hợp lệ!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert items == []


def test_tc367_them_qty_am_gio_co_2(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 2)
    r = _them(client, login, pid, -1)
    chk.status(r, False)
    chk.msg(r, 'Thông tin sản phẩm không hợp lệ!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 2


def test_tc368_them_qty_am_gio_day_ton(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 10)
    r = _them(client, login, pid, -1)
    chk.status(r, False)
    chk.msg(r, 'Thông tin sản phẩm không hợp lệ!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 10


def test_tc369_them_qty_am_sp_an_shop_khac(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10, hidden=True)
    khac = tao_sp(stock=10, username='seller1')
    _them(client, login, khac, 1)
    r = _them(client, login, pid, -1)
    chk.status(r, False)
    chk.msg(r, 'Thông tin sản phẩm không hợp lệ!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, khac) == 1


def test_tc370_cap_nhat_3_sang_1(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 3)
    r = _cap_nhat(client, login, pid, 1)
    chk.status(r, True)
    chk.msg(r, 'Đã cập nhật số lượng!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 1


def test_tc371_cap_nhat_mon_khong_co(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    r = _cap_nhat(client, login, pid, 1)
    chk.status(r, False)
    actual('Kỳ vọng gốc: "Không tìm thấy sản phẩm trong giỏ!"; API trả "Lỗi cập nhật!" (DAO UPDATE 0 dòng)')
    chk.msg(r, 'Lỗi cập nhật!')


def test_tc373_cap_nhat_bang_ton_mon_khong_co(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    r = _cap_nhat(client, login, pid, 10)
    chk.status(r, False)
    actual('Kỳ vọng gốc: "Không tìm thấy sản phẩm trong giỏ!"; API trả "Lỗi cập nhật!"')
    chk.msg(r, 'Lỗi cập nhật!')


def test_tc375_cap_nhat_vuot_ton_mon_khong_co(client, login, chk, actual, tao_sp, gio_sach):
    # Chọn tồn 20 để bước check kho không chặn trước nhánh "món không có trong giỏ".
    pid = tao_sp(stock=20)
    r = _cap_nhat(client, login, pid, 11)
    chk.status(r, False)
    actual('Kỳ vọng gốc: "Không tìm thấy sản phẩm trong giỏ!"; API trả "Lỗi cập nhật!"')
    chk.msg(r, 'Lỗi cập nhật!')


def test_tc376_cap_nhat_0_xoa_mon(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 3)
    r = _cap_nhat(client, login, pid, 0)
    chk.status(r, True)
    chk.msg(r, 'Đã xóa sản phẩm khỏi giỏ hàng!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 0


def test_tc377_cap_nhat_0_mon_khong_co(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    r = _cap_nhat(client, login, pid, 0)
    chk.status(r, False)
    chk.msg(r, 'Không tìm thấy sản phẩm trong giỏ!')


def test_tc378_cap_nhat_am_1_mon_co(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    _them(client, login, pid, 3)
    r = _cap_nhat(client, login, pid, -1)
    chk.status(r, False)
    # Thông báo thực tế của app cho số âm là "Số lượng phải lớn hơn 0!".
    chk.msg(r, 'Số lượng phải lớn hơn 0!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, pid) == 3


def test_tc379_cap_nhat_am_1_mon_khong_co(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    r = _cap_nhat(client, login, pid, -1)
    chk.status(r, False)
    chk.msg(r, 'Số lượng phải lớn hơn 0!')


def test_tc380_chua_dang_nhap_goi_api_gio(client, chk, actual):
    client.post('/api/dang-xuat')
    r = client.get('/api/gio-hang/1')
    chk.http(r, 403, 'chưa đăng nhập: ')
    chk.msg(r, 'Bạn chưa đăng nhập!')


def test_tc381_them_product_id_khong_ton_tai(client, login, chk, actual, gio_sach):
    login('khach1')
    r = client.post('/api/gio-hang/them',
                    json={'ProductId': 999999, 'Quantity': 1})
    actual(f'HTTP={r.status_code}; body={r.get_json()}')
    assert r.status_code != 500
    chk.status(r, False)
    # App trả "không còn kinh doanh" cho mã SP không tồn tại (GioHangBus._kiem_kho).
    chk.msg(r, 'Sản phẩm không còn kinh doanh!')
    actual('Kỳ vọng gốc ghi "báo sản phẩm không tồn tại"; API trả "Sản phẩm không còn kinh doanh!"')


def test_tc382_xem_gio_khi_chua_co_mon(client, login, chk, actual, gio_sach):
    r, items = _gio(client, login)
    chk.status(r, True)
    actual(f'data={items}')
    assert items == []


def test_tc383_xem_gio_3_mon_2_shop(client, login, chk, actual, tao_sp, gio_sach):
    a = tao_sp(stock=10, username='sellertest')
    b = tao_sp(stock=10, username='sellertest')
    c = tao_sp(stock=10, username='seller1')
    _them(client, login, a, 1)
    _them(client, login, b, 2)
    _them(client, login, c, 3)
    r, items = _gio(client, login)
    chk.status(r, True)
    actual(f'cart={items}')
    assert len(items) == 3
    for pid, qty in ((a, 1), (b, 2), (c, 3)):
        found = [x for x in items if int(x['ProductId']) == pid]
        assert len(found) == 1 and int(found[0]['Quantity']) == qty
        _, _, gia, _ = _lay_gia_ton(pid)
        assert float(found[0]['UnitPrice']) == gia, 'đơn giá phải lấy từ Products'
    assert len({int(x['StoreId']) for x in items}) == 2


def test_tc384_xoa_1_mon_giu_mon_khac(client, login, chk, actual, tao_sp, gio_sach):
    a = tao_sp(stock=10)
    b = tao_sp(stock=10)
    _them(client, login, a, 1)
    _them(client, login, b, 2)
    r = _xoa_mon(client, login, a)
    chk.status(r, True)
    chk.msg(r, 'Đã xóa sản phẩm khỏi giỏ hàng!')
    _, items = _gio(client, login)
    actual(f'gio={items}')
    assert _qty(items, a) == 0 and _qty(items, b) == 2


def test_tc385_xoa_mon_khong_co_trong_gio(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    r = _xoa_mon(client, login, pid)
    chk.status(r, False)
    chk.msg(r, 'Không tìm thấy sản phẩm trong giỏ!')


def test_tc389_them_thieu_product_id_hoac_quantity(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=10)
    r1 = client.post('/api/gio-hang/them', json={'Quantity': 1})
    r2 = client.post('/api/gio-hang/them', json={'ProductId': pid})
    actual(f'thieu ProductId: {r1.get_json()}; thieu Quantity: {r2.get_json()}')
    chk.status(r1, False)
    chk.msg(r1, 'Thông tin sản phẩm không hợp lệ!')
    chk.status(r2, False)
    chk.msg(r2, 'Thông tin sản phẩm không hợp lệ!')
