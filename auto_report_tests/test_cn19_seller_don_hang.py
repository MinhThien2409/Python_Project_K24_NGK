# -*- coding: utf-8 -*-
"""CN-19 — Seller quản lý đơn hàng (ST)."""
from concurrent.futures import ThreadPoolExecutor

import app as app_module
from test_cn15_gio_hang import tao_sp  # noqa: F401
from test_cn17_don_hang import tao_don  # noqa: F401


def _doi_trang_thai(client, login, oid, status, seller='sellertest'):
    login(seller)
    return client.put(f'/api/seller/don-hang/{oid}/trang-thai',
                      json={'status': status})


def _trang_thai(client, login, oid, username='khach1'):
    login(username)
    r = client.get(f'/api/don-hang/hoa-don/{oid}')
    return (r.get_json().get('data') or {}).get('Status')


def _thong_bao(client, login, username='khach1'):
    login(username)
    r = client.get('/api/thong-bao/cua-toi')
    return r.get_json().get('data') or []


def _doi_tren_client(cl, oid, status='Paid'):
    cl.post('/api/dang-xuat')
    cl.post('/api/dang-nhap', json={'tendangnhap': 'sellertest', 'mat_khau': '123456'})
    return cl.put(f'/api/seller/don-hang/{oid}/trang-thai', json={'status': status})


def test_tc418_seller_xem_don_cua_shop_khac(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending')  # đơn thuộc store 4 (sellertest)
    r = _doi_trang_thai(client, login, d['oid'], 'Confirmed', seller='seller1')
    chk.status(r, False)
    chk.msg(r, 'Đơn hàng không thuộc gian hàng của bạn!')
    actual(f'status đơn sau cố tình đổi={_trang_thai(client, login, d["oid"])}')
    # Endpoint GET chỉ liệt kê đơn của chính shop; message trên đến từ PUT trạng thái.
    login('seller1')
    danh = client.get('/api/seller/don-hang').get_json().get('data') or []
    actual(f'số đơn seller1 thấy={len(danh)} (không chứa đơn #{d["oid"]})')
    assert all(int(x['OrderId']) != int(d['oid']) for x in danh)


def test_tc419_chua_dang_nhap_hoac_chua_co_store(client, login, chk, actual):
    client.post('/api/dang-xuat')
    r1 = client.get('/api/seller/don-hang')
    chk.http(r1, 403, 'chưa đăng nhập: ')
    chk.msg(r1, 'Bạn chưa đăng nhập!')
    login('khach1')
    r2 = client.get('/api/seller/don-hang')
    chk.http(r2, 403, 'customer không có store: ')
    chk.msg(r2, 'Bạn không có quyền thực hiện chức năng này!')
    actual(f'body khach1={r2.get_json()}')


def test_tc422_pending_bank_sang_paid(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending', payment='Bank')
    r = _doi_trang_thai(client, login, d['oid'], 'Paid')
    chk.status(r, True)
    chk.msg(r, 'Đã chuyển đơn hàng sang: Paid')
    actual(f'status sau doi={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Paid'


def test_tc423_pending_cod_sang_paid_bi_tu_choi(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending', payment='COD')
    r = _doi_trang_thai(client, login, d['oid'], 'Paid')
    chk.status(r, False)
    chk.msg(r, 'Chỉ đơn chuyển khoản mới có trạng thái Đã thanh toán!')
    actual(f'status sau tu choi={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Pending'


def test_tc424_pending_bank_sang_confirmed_bi_tu_choi(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending', payment='Bank')
    r = _doi_trang_thai(client, login, d['oid'], 'Confirmed')
    chk.status(r, False)
    chk.msg(r, 'Đơn chuyển khoản cần xác nhận đã nhận tiền trước!')
    actual(f'status sau tu choi={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Pending'


def test_tc425_paid_sang_shipping(client, login, chk, actual, tao_don):
    d = tao_don(status='Paid', payment='Bank')
    r = _doi_trang_thai(client, login, d['oid'], 'Shipping')
    chk.status(r, True)
    chk.msg(r, 'Đã chuyển đơn hàng sang: Shipping')
    actual(f'status sau doi={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Shipping'


def test_tc426_paid_sang_cancelled_co_thong_bao_hoan_tien(client, login, chk, actual, tao_don):
    d = tao_don(status='Paid', payment='Bank')
    r = _doi_trang_thai(client, login, d['oid'], 'Cancelled')
    chk.status(r, True)
    chk.msg(r, 'Đã chuyển đơn hàng sang: Cancelled')
    actual(f'status sau huy={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Cancelled'
    ds = _thong_bao(client, login)
    actual(f'thong bao khach={ds}')
    tb = [x for x in ds if f'#{d["oid"]}' in str(x.get('NoiDung') or '')]
    assert tb, 'phải có thông báo cho khách về đơn bị shop hủy'
    assert 'hoàn tiền' in str(tb[0].get('NoiDung') or ''), 'đơn Paid phải nhắc hoàn tiền'


def test_tc433_trang_thai_moi_abc(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending')
    r = _doi_trang_thai(client, login, d['oid'], 'abc')
    chk.status(r, False)
    chk.msg(r, 'Trạng thái đơn hàng không hợp lệ!')
    actual(f'status sau tu choi={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Pending'


def test_tc435_hai_request_doi_trang_thai_cung_luc(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending', payment='Bank')
    client2 = app_module.app.test_client()
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_doi_tren_client, client, d['oid'])
        f2 = pool.submit(_doi_tren_client, client2, d['oid'])
        rs = [f.result() for f in (f1, f2)]
    bodies = [r.get_json() or {} for r in rs]
    actual(f'hai phan hoi doi trang thai={bodies}; HTTP={[r.status_code for r in rs]}')
    thanh_cong = [b for b in bodies if b.get('status')]
    that_bai = [b for b in bodies if not b.get('status')]
    assert len(thanh_cong) == 1 and len(that_bai) == 1
    thong_bao = str(that_bai[0].get('message') or '')
    # Đọc sau khi request kia commit →BUS trả đúng thông báo "vừa được thay đổi".
    assert 'Trạng thái đơn hàng vừa được thay đổi' in thong_bao, \
        f'thông báo thực tế={thong_bao}'
    assert _trang_thai(client, login, d['oid']) == 'Paid'
