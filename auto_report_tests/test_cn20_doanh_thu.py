# -*- coding: utf-8 -*-
"""CN-20 — Doanh thu theo tháng của seller (DA)."""
import uuid

from test_cn15_gio_hang import _conn, tao_sp  # noqa: F401
from test_cn17_don_hang import tao_don  # noqa: F401


GIA_MAC_DINH = 10000.0  # giá sản phẩm do fixture tao_sp tạo


def _dat_created_at(oid, value):
    """Đặt CreatedAt của đơn để kiểm tra biên tháng/năm (không có API nào làm vậy)."""
    conn = _conn()
    cur = conn.cursor()
    try:
        cur.execute('UPDATE Orders SET CreatedAt=%s WHERE OrderId=%s', (value, oid))
        conn.commit()
    finally:
        cur.close()
        conn.close()


def _store_cua_order(oid):
    conn = _conn()
    cur = conn.cursor()
    try:
        cur.execute('SELECT DISTINCT p.StoreId FROM OrderItems oi '
                    'JOIN Products p ON p.ProductId=oi.ProductId WHERE oi.OrderId=%s',
                    (oid,))
        row = cur.fetchone()
        return int(row[0]) if row else None
    finally:
        cur.close()
        conn.close()


def _doanh_thu(client, login, year, username='sellertest'):
    login(username)
    r = client.get(f'/api/seller/thong-ke/doanh-thu-theo-thang?year={year}')
    return r, (r.get_json().get('data') or [])


def _tong_quan(client, login, username='sellertest'):
    login(username)
    r = client.get('/api/seller/thong-ke/tong-quan')
    return r, (r.get_json().get('data') or {})


def _thang(du_lieu, thang):
    return [x for x in du_lieu if int(x['thang']) == thang][0]


def _tong_nam(du_lieu):
    return sum(float(x['doanh_thu'] or 0) for x in du_lieu)


def _tao_seller_rong(client, login):
    """Tạo seller mới có store nhưng chưa có sản phẩm/đơn."""
    username = 'cn20sel_' + uuid.uuid4().hex[:10]
    ten_shop = 'CN20Shop_' + username
    assert client.post('/api/dang-ky', json={
        'ten_user': 'CN20 Seller', 'dia_chi': 'Hà Nội', 'sdt': '0123456789',
        'tendangnhap': username, 'mat_khau': '123456'}).get_json().get('status')
    login(username)
    assert client.post('/api/cap-nhat-profile', json={
        'ten_user': 'CN20 Seller', 'dia_chi': '12 ABC, P1, Hà Nội',
        'sdt': '0123456789', 'cmnd': '123456789'}).get_json().get('status')
    assert client.post('/api/dang-ky-gian-hang', json={
        'StoreName': ten_shop, 'Phone': '0123456789', 'Category': 'DT',
        'Description': 'wan', 'Address': 'Hà Nội'}).get_json().get('status')
    login('quanly1')
    reqs = client.get('/api/seller-requests').get_json().get('data') or []
    rid = [x['request_id'] for x in reqs if x['shop_name'] == ten_shop][0]
    assert client.post(f'/api/duyet-seller/{rid}').get_json().get('status')
    return username


def _doi_trang_thai(client, login, oid, status, seller='sellertest'):
    login(seller)
    return client.put(f'/api/seller/don-hang/{oid}/trang-thai',
                      json={'status': status})


def _hoan_thanh(client, login, oid, seller='sellertest'):
    for status in ('Confirmed', 'Shipping'):
        r = _doi_trang_thai(client, login, oid, status, seller)
        assert r.get_json().get('status'), f'{status}: {r.get_json()}'
    login('khach1')
    r = client.put(f'/api/don-hang/{oid}/xac-nhan-da-nhan')
    assert r.get_json().get('status'), f'xac nhan: {r.get_json()}'


def _dat_hang_nhieu(client, login, items):
    login('khach1')
    payload = {
        'ReceiverName': 'A', 'ReceiverPhone': '0123456789',
        'ShippingAddress': '12 Lê Lợi, Phường 1, TP.HCM',
        'PaymentMethod': 'COD',
        'Items': [{'ProductId': pid, 'Quantity': qty,
                   'ProductName': 'SP test', 'UnitPrice': 1, 'TotalPrice': 1}
                  for pid, qty in items],
    }
    return client.post('/api/don-hang/dat-hang', json=payload)


def _kiem_tra_bien(client, login, chk, actual, tao_don, nam, ngay,
                   thang_du_kien, nam_truy_van=None, thang_khac=None,
                   tang=True):
    """Tạo đơn Completed, dời CreatedAt tới ngay chỉ định, rồi so doanh thu."""
    nam_truy_van = nam_truy_van or nam
    truoc_r, truoc = _doanh_thu(client, login, nam_truy_van)
    chk.status(truoc_r, True, 'doanh thu trước: ')
    d = tao_don(status='Completed')
    _dat_created_at(d['oid'], ngay)
    sau_r, sau = _doanh_thu(client, login, nam_truy_van)
    chk.status(sau_r, True, 'doanh thu sau: ')
    actual(f'CreatedAt={ngay}; trước={truoc}; sau={sau}')
    delta = GIA_MAC_DINH if tang else 0.0
    assert float(_thang(sau, thang_du_kien)['doanh_thu']) == \
        float(_thang(truoc, thang_du_kien)['doanh_thu']) + delta
    assert _tong_nam(sau) == _tong_nam(truoc) + delta
    if thang_khac is not None:
        assert float(_thang(sau, thang_khac)['doanh_thu']) == \
            float(_thang(truoc, thang_khac)['doanh_thu']), \
            f'tháng {thang_khac} không được tính đơn này'


def test_tc106_giua_nam_2026(client, login, chk, actual, tao_don):
    _kiem_tra_bien(client, login, chk, actual, tao_don, 2026,
                   '2026-06-15 10:00:00', 6)


def test_tc107_bien_duoi_dong_2026(client, login, chk, actual, tao_don):
    _kiem_tra_bien(client, login, chk, actual, tao_don, 2026,
                   '2026-01-01 00:00:00', 1)


def test_tc108_ngoai_bien_duoi_2025(client, login, chk, actual, tao_don):
    _kiem_tra_bien(client, login, chk, actual, tao_don, 2025,
                   '2025-12-31 23:59:59', 12, nam_truy_van=2026, tang=False)
    _, nam2025 = _doanh_thu(client, login, 2025)
    actual(f'doanh thu 2025 tháng 12={_thang(nam2025, 12)}')
    assert float(_thang(nam2025, 12)['doanh_thu']) >= GIA_MAC_DINH


def test_tc109_bien_tren_thang_12_2026(client, login, chk, actual, tao_don):
    _kiem_tra_bien(client, login, chk, actual, tao_don, 2026,
                   '2026-12-31 23:59:59', 12)


def test_tc110_ngoai_bien_tren_2027(client, login, chk, actual, tao_don):
    _kiem_tra_bien(client, login, chk, actual, tao_don, 2027,
                   '2027-01-01 00:00:00', 1, nam_truy_van=2026, tang=False)
    _, nam2027 = _doanh_thu(client, login, 2027)
    actual(f'doanh thu 2027 tháng 1={_thang(nam2027, 1)}')
    assert float(_thang(nam2027, 1)['doanh_thu']) >= GIA_MAC_DINH


def test_tc111_gom_theo_created_at_khong_theo_ngay_hoan_thanh(client, login, chk,
                                                              actual, tao_don):
    _kiem_tra_bien(client, login, chk, actual, tao_don, 2026,
                   '2026-03-31 23:59:59', 3, thang_khac=4)
    actual('Kỳ vọng gốc ghi "chuyển Completed ngày 2026-04-02"; '
           'mã nguồn gom theo CreatedAt nên tháng 4 không đổi — không có cột ngày hoàn thành để giả lập.')


def test_tc112_gom_theo_created_at_april(client, login, chk, actual, tao_don):
    _kiem_tra_bien(client, login, chk, actual, tao_don, 2026,
                   '2026-04-01 00:00:00', 4, thang_khac=3)
    actual('Kỳ vọng gốc ghi "chuyển Completed ngày 2026-03-30"; '
           'mã nguồn gom theo CreatedAt nên tháng 3 không đổi.')


def test_tc113_nam_2025(client, login, chk, actual, tao_don):
    _kiem_tra_bien(client, login, chk, actual, tao_don, 2025,
                   '2025-06-15 10:00:00', 6)


def test_tc115_nam_abc(client, login, chk, actual):
    client.post('/api/dang-xuat')
    login('sellertest')
    r = client.get('/api/seller/thong-ke/doanh-thu-theo-thang?year=abc')
    chk.http(r, 400)
    chk.status(r, False)
    chk.msg(r, 'Năm không hợp lệ!')
    actual(f'body={r.get_json()}')


def test_tc116_ba_don_completed_thang_11(client, login, chk, actual, tao_don):
    ds = [tao_don(status='Completed') for _ in range(3)]
    for i, d in enumerate(ds, 1):
        _dat_created_at(d['oid'], f'2026-11-{i:02d} 10:00:00')
    r, du = _doanh_thu(client, login, 2026)
    chk.status(r, True)
    thang11 = _thang(du, 11)
    actual(f'doanh thu tháng 11={thang11}; data={du}')
    assert float(thang11['doanh_thu']) == 3 * GIA_MAC_DINH
    assert int(thang11['so_don']) == 3
    r2, tong = _tong_quan(client, login)
    chk.status(r2, True, 'tổng quan: ')
    actual(f'tong quan={tong}')
    assert float(tong['doanh_thu']) == 3 * GIA_MAC_DINH
    assert int(tong['tong_don']) == 3
    assert int(tong['hoan_thanh']) == 3
    top_ids = {int(x['id']) for x in (tong.get('top_san_pham') or [])}
    gan_ids = {int(x['order_id']) for x in (tong.get('don_gan_day') or [])}
    assert {d['pid'] for d in ds} <= top_ids, 'top sản phẩm phải gồm 3 SP đã bán'
    assert {d['oid'] for d in ds} <= gan_ids, 'đơn gần đây phải gồm 3 đơn vừa tạo'


def test_tc117_shop_moi_chua_co_don(client, login, chk, actual):
    username = _tao_seller_rong(client, login)
    r, tong = _tong_quan(client, login, username)
    chk.status(r, True)
    actual(f'seller={username}; tong quan={tong}')
    assert float(tong['doanh_thu']) == 0
    assert int(tong['tong_don']) == 0
    assert tong['top_san_pham'] == []
    assert tong['don_gan_day'] == []


def test_tc119_chua_dang_nhap_hoac_chua_co_store(client, login, chk, actual):
    client.post('/api/dang-xuat')
    r1 = client.get('/api/seller/thong-ke/tong-quan')
    chk.http(r1, 403, 'chưa đăng nhập: ')
    chk.msg(r1, 'Bạn chưa đăng nhập!')
    login('khach1')
    r2 = client.get('/api/seller/thong-ke/doanh-thu-theo-thang?year=2026')
    chk.http(r2, 403, 'customer: ')
    chk.status(r2, False)


def test_tc121_nam_khong_co_du_lieu(client, login, chk, actual):
    r, du = _doanh_thu(client, login, 1999, username='sellertest1')
    chk.status(r, True)
    actual(f'data={du}')
    assert len(du) == 12
    for x in du:
        assert float(x['doanh_thu']) == 0 and int(x['so_don']) == 0


def test_tc124_don_gop_2_shop_chi_tinh_shop_dang_dang_nhap(client, login, chk,
                                                          actual, tao_sp):
    a1, a2 = tao_sp(stock=10), tao_sp(stock=10)  # store 4
    b1 = tao_sp(stock=10, username='sellertest1')
    b2 = tao_sp(stock=10, username='sellertest1')  # store 5
    r = _dat_hang_nhieu(client, login, [(a1, 1), (a2, 1), (b1, 1), (b2, 1)])
    chk.status(r, True, 'dat hang: ')
    ids = (r.get_json().get('data') or {}).get('order_ids') or []
    actual(f'order_ids={ids}')
    assert len(ids) == 2
    for oid in ids:
        _dat_created_at(oid, '2026-08-10 10:00:00')
        store = _store_cua_order(oid)
        _hoan_thanh(client, login, oid, 'sellertest' if store == 4 else 'sellertest1')
    _, du4 = _doanh_thu(client, login, 2026, username='sellertest')
    _, du5 = _doanh_thu(client, login, 2026, username='sellertest1')
    actual(f'store4 thang8={_thang(du4, 8)}; store5 thang8={_thang(du5, 8)}')
    assert float(_thang(du4, 8)['doanh_thu']) == 2 * GIA_MAC_DINH
    assert int(_thang(du4, 8)['so_don']) == 1
    assert float(_thang(du5, 8)['doanh_thu']) == 2 * GIA_MAC_DINH
    assert int(_thang(du5, 8)['so_don']) == 1
