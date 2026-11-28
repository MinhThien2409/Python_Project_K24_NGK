# -*- coding: utf-8 -*-
"""CN-17 — Đơn hàng của khách (EP)."""
import uuid

import pytest

from test_cn15_gio_hang import tao_sp  # noqa: F401
from test_cn16_dat_hang import _dat_hang


def _chuyen_seller(client, login, oid, status, seller='sellertest'):
    login(seller)
    return client.put(f'/api/seller/don-hang/{oid}/trang-thai',
                      json={'status': status})


def _xac_nhan_khach(client, login, oid, username='khach1'):
    login(username)
    return client.put(f'/api/don-hang/{oid}/xac-nhan-da-nhan')


def _user_id(client, login, username):
    login(username)
    return int(client.get('/api/phien').get_json()['data']['ma_user'])


def _tai_khoan_moi(client, login):
    """Đăng ký customer mới (không có đơn) để test dữ liệu rỗng / user khác."""
    username = 'tc_' + uuid.uuid4().hex[:12]
    r = client.post('/api/dang-ky', json={
        'ten_user': 'Khách test', 'dia_chi': 'Hà Nội',
        'sdt': '0123456789', 'tendangnhap': username, 'mat_khau': '123456'})
    assert r.get_json().get('status'), f'Đăng ký thất bại: {r.get_json()}'
    return username, _user_id(client, login, username)


@pytest.fixture
def tao_don(client, login, tao_sp):
    """Factory tạo đơn test; tự dọn sản phẩm + đơn khi kết thúc test."""
    created = []

    def _f(status='Pending', payment='COD', username='khach1',
           seller='sellertest', qty=1):
        pid = tao_sp(stock=5, username=seller)
        r = _dat_hang(client, login, pid, qty, username=username,
                      PaymentMethod=payment)
        assert r.get_json().get('status'), f'Tạo đơn thất bại: {r.get_json()}'
        oid = int((r.get_json()['data'])['order_ids'][0])
        created.append((pid, oid))
        if status in ('Paid', 'Confirmed', 'Shipping', 'Completed'):
            if payment == 'Bank':
                kq = _chuyen_seller(client, login, oid, 'Paid', seller)
            else:
                kq = _chuyen_seller(client, login, oid, 'Confirmed', seller)
            assert kq.get_json().get('status'), f'Chuyển Paid/Confirmed: {kq.get_json()}'
        if status in ('Shipping', 'Completed'):
            kq = _chuyen_seller(client, login, oid, 'Shipping', seller)
            assert kq.get_json().get('status'), f'Chuyển Shipping: {kq.get_json()}'
        if status == 'Completed':
            kq = _xac_nhan_khach(client, login, oid, username)
            assert kq.get_json().get('status'), f'Xác nhận nhận hàng: {kq.get_json()}'
        if status == 'Cancelled':
            kq = _chuyen_seller(client, login, oid, 'Cancelled', seller)
            assert kq.get_json().get('status'), f'Hủy đơn: {kq.get_json()}'
        return {'pid': pid, 'oid': oid, 'username': username,
                'user_id': _user_id(client, login, username), 'status': status}

    yield _f


def _hoa_don(client, login, oid, username='khach1'):
    login(username)
    return client.get(f'/api/don-hang/hoa-don/{oid}')


def test_tc028_chua_dang_nhap_xem_don(client, chk, actual):
    client.post('/api/dang-xuat')
    r = client.get('/api/don-hang/cua-toi/1')
    chk.http(r, 403, 'chưa đăng nhập: ')
    chk.msg(r, 'Bạn chưa đăng nhập!')


def test_tc029_customer_chua_co_don(client, login, chk, actual):
    username, uid = _tai_khoan_moi(client, login)
    r = client.get(f'/api/don-hang/cua-toi/{uid}')
    chk.status(r, True)
    actual(f'user={username}; uid={uid}; data={r.get_json().get("data")}')
    assert r.get_json().get('data') == []


def test_tc030_hoa_don_dung_items_gia_tong(client, login, chk, actual, tao_don):
    d = tao_don(qty=2)
    r = _hoa_don(client, login, d['oid'])
    chk.status(r, True)
    don = r.get_json()['data']
    items = don.get('Items') or []
    actual(f'don={ {k: don.get(k) for k in ("OrderId","Status","SubTotal","TotalAmount")} }; items={items}')
    assert len(items) == 1
    assert int(items[0]['ProductId']) == d['pid']
    assert int(items[0]['Quantity']) == 2
    assert float(items[0]['UnitPrice']) == 10000.0
    assert float(items[0]['TotalPrice']) == 20000.0
    assert float(don['SubTotal']) == 20000.0
    assert float(don['TotalAmount']) == float(items[0]['TotalPrice']) + float(don['ShippingFee'])


def test_tc031_xem_hoa_don_nguoi_khac(client, login, chk, tao_don):
    d = tao_don()
    r = _hoa_don(client, login, d['oid'], username='khach2')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn không có quyền xem hóa đơn này!')


def test_tc033_xac_nhan_don_shipping(client, login, chk, actual, tao_don):
    d = tao_don(status='Shipping')
    r = _xac_nhan_khach(client, login, d['oid'])
    chk.status(r, True)
    chk.msg(r, f'Đã xác nhận nhận hàng đơn #{d["oid"]}. Cảm ơn bạn!')
    chi_tiet = _hoa_don(client, login, d['oid'])
    actual(f'trang thai sau xac nhan={chi_tiet.get_json()["data"]["Status"]}')
    assert chi_tiet.get_json()['data']['Status'] == 'Completed'


def test_tc034_xac_nhan_don_pending(client, login, chk, tao_don):
    d = tao_don(status='Pending')
    r = _xac_nhan_khach(client, login, d['oid'])
    chk.status(r, False)
    chk.msg(r, 'Đơn hàng chưa được giao, chưa thể xác nhận đã nhận!')


def test_tc035_xac_nhan_don_completed(client, login, chk, tao_don):
    d = tao_don(status='Completed')
    r = _xac_nhan_khach(client, login, d['oid'])
    chk.status(r, False)
    chk.msg(r, 'Đơn hàng đã được xác nhận hoàn thành trước đó!')


def test_tc036_xac_nhan_don_cancelled(client, login, chk, tao_don):
    d = tao_don(status='Cancelled')
    r = _xac_nhan_khach(client, login, d['oid'])
    chk.status(r, False)
    chk.msg(r, 'Đơn hàng đã bị hủy, không thể xác nhận nhận hàng!')


def test_tc037_xac_nhan_don_cua_user_khac(client, login, chk, tao_don):
    d = tao_don(status='Shipping')
    r = _xac_nhan_khach(client, login, d['oid'], username='khach2')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn không có quyền xác nhận đơn hàng này!')
