# -*- coding: utf-8 -*-
"""CN-18 — Hủy đơn & thông báo (ST)."""
from concurrent.futures import ThreadPoolExecutor

import pytest

import app as app_module
from back_end.DAO.DonHangDao import DonHangDao
from test_cn15_gio_hang import _lay_gia_ton, tao_sp  # noqa: F401
from test_cn17_don_hang import tao_don  # noqa: F401


def _huy(client, login, oid, username='khach1', **extra):
    login(username)
    body = dict(extra) if extra else {}
    return client.put(f'/api/don-hang/{oid}/huy', json=body)


def _thong_bao(client, login, username='khach1'):
    login(username)
    r = client.get('/api/thong-bao/cua-toi')
    return r, (r.get_json().get('data') or [])


def _danh_dau(client, login, tb_id, username='khach1'):
    login(username)
    return client.post('/api/thong-bao/danh-dau-da-doc',
                       json={'thong_bao_id': tb_id})


def _trang_thai(client, login, oid, username='khach1'):
    login(username)
    r = client.get(f'/api/don-hang/hoa-don/{oid}')
    return (r.get_json().get('data') or {}).get('Status')


def test_tc401_pending_cod_huy_hoan_ton(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending', payment='COD')
    ton_truoc = _lay_gia_ton(d['pid'])[0]
    r = _huy(client, login, d['oid'])
    chk.status(r, True)
    chk.msg(r, f'Đã hủy đơn hàng #{d["oid"]} thành công!')
    ton_sau = _lay_gia_ton(d['pid'])[0]
    actual(f'ton {ton_truoc} -> {ton_sau}; status={_trang_thai(client, login, d["oid"])}')
    assert ton_sau == ton_truoc + 1
    assert _trang_thai(client, login, d['oid']) == 'Cancelled'


def test_tc402_paid_bank_huy_hoan_tien(client, login, chk, actual, tao_don):
    d = tao_don(status='Paid', payment='Bank')
    ton_truoc = _lay_gia_ton(d['pid'])[0]
    r = _huy(client, login, d['oid'])
    chk.status(r, True)
    chk.msg(r, 'Đã huỷ thành công đơn hàng và hoàn tiền vào tài khoản')
    ton_sau = _lay_gia_ton(d['pid'])[0]
    actual(f'ton {ton_truoc} -> {ton_sau}; status={_trang_thai(client, login, d["oid"])}')
    assert ton_sau == ton_truoc + 1
    assert _trang_thai(client, login, d['oid']) == 'Cancelled'


def test_tc403_confirmed_khong_the_huy(client, login, chk, actual, tao_don):
    d = tao_don(status='Confirmed')
    r = _huy(client, login, d['oid'])
    chk.status(r, False)
    chk.msg(r, 'Đơn hàng đã được xác nhận, không thể hủy!')
    actual(f'status sau huy={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Confirmed'


def test_tc404_shipping_khong_the_huy(client, login, chk, actual, tao_don):
    d = tao_don(status='Shipping')
    r = _huy(client, login, d['oid'])
    chk.status(r, False)
    chk.msg(r, 'Đơn hàng đang được giao, không thể hủy!')
    actual(f'status sau huy={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Shipping'


def test_tc405_completed_khong_the_huy(client, login, chk, actual, tao_don):
    d = tao_don(status='Completed')
    r = _huy(client, login, d['oid'])
    chk.status(r, False)
    chk.msg(r, 'Đơn hàng đã hoàn thành, không thể hủy!')
    actual(f'status sau huy={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Completed'


def test_tc406_cancelled_huy_lai(client, login, chk, tao_don):
    d = tao_don(status='Cancelled')
    r = _huy(client, login, d['oid'])
    chk.status(r, False)
    chk.msg(r, 'Đơn hàng đã được hủy trước đó!')


def test_tc407_khach_khac_huy_don(client, login, chk, tao_don):
    d = tao_don(status='Pending')
    r = _huy(client, login, d['oid'], username='khach2')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn không có quyền hủy đơn hàng này!')


def test_tc408_order_id_khong_hop_le(client, login, chk, actual):
    login('khach1')
    r = client.put('/api/don-hang/999999/huy', json={})
    chk.status(r, False)
    chk.msg(r, 'Không tìm thấy đơn hàng!')
    actual(f'HTTP={r.status_code}')
    assert r.status_code != 500
    r2 = client.put('/api/don-hang/abc/huy', json={})
    actual(f'order_id="abc": HTTP={r2.status_code}; body={r2.get_data(as_text=True)[:150]}')
    assert r2.status_code != 500


def test_tc409_client_gui_status_khac_bi_bo_qua(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending')
    r = _huy(client, login, d['oid'], status='Completed')
    chk.status(r, True)
    chk.msg(r, f'Đã hủy đơn hàng #{d["oid"]} thành công!')
    actual(f'status sau huy={_trang_thai(client, login, d["oid"])}')
    assert _trang_thai(client, login, d['oid']) == 'Cancelled'


def _huy_bang_client(cl, oid):
    cl.post('/api/dang-xuat')
    cl.post('/api/dang-nhap',
            json={'tendangnhap': 'khach1', 'mat_khau': '123456'})
    return cl.put(f'/api/don-hang/{oid}/huy', json={})


def test_tc410_hai_request_huy_cung_luc(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending')
    client2 = app_module.app.test_client()
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_huy_bang_client, client, d['oid'])
        f2 = pool.submit(_huy_bang_client, client2, d['oid'])
        rs = [f.result() for f in (f1, f2)]
    bodies = [r.get_json() or {} for r in rs]
    actual(f'hai phan hoi huy dong thoi={bodies}; HTTP={[r.status_code for r in rs]}')
    thanh_cong = [b for b in bodies if b.get('status')]
    that_bai = [b for b in bodies if not b.get('status')]
    assert len(thanh_cong) == 1 and len(that_bai) == 1
    thong_bao = str(that_bai[0].get('message') or '')
    # Thông báo cuộc đua chỉ xuất hiện khi request thứ hai còn đọc thấy Pending
    # trước khi request đầu tiên commit; nếu đọc sau commit thì app trả "đã hủy trước đó".
    assert ('Trạng thái đơn hàng vừa được thay đổi' in thong_bao
            or 'Đơn hàng đã được hủy trước đó!' in thong_bao)


def test_tc411_co_thong_bao_sau_huy(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending')
    chk.status(_huy(client, login, d['oid']), True, 'huy: ')
    r, ds = _thong_bao(client, login)
    chk.status(r, True)
    actual(f'thong bao={ds}')
    assert any(f'#{d["oid"]}' in str(x.get('NoiDung') or '') for x in ds), \
        'phải có thông báo liên quan đến đơn vừa hủy'


def test_tc412_chi_1_thong_bao_doi_trang_thai(client, login, chk, actual, tao_don):
    d1 = tao_don(status='Pending')
    d2 = tao_don(status='Pending')
    chk.status(_huy(client, login, d1['oid']), True, 'huy 1: ')
    chk.status(_huy(client, login, d2['oid']), True, 'huy 2: ')
    _, ds = _thong_bao(client, login)
    actual(f'thong bao truoc={ds}')
    assert len(ds) >= 2
    muc = ds[0]
    r = _danh_dau(client, login, muc['ThongBaoId'])
    chk.status(r, True)
    chk.msg(r, 'Đã đánh dấu thông báo là đã đọc!')
    _, sau = _thong_bao(client, login)
    actual(f'thong bao sau={sau}')
    cu = {int(x['ThongBaoId']): int(x.get('DaDoc') or 0) for x in ds}
    moi = {int(x['ThongBaoId']): int(x.get('DaDoc') or 0) for x in sau}
    assert moi[int(muc['ThongBaoId'])] == 1
    for tid, doc in cu.items():
        if tid != int(muc['ThongBaoId']):
            assert moi[tid] == doc, 'các thông báo khác phải giữ nguyên'


def test_tc414_thong_bao_id_sai(client, login, chk):
    r = _danh_dau(client, login, 'abc')
    chk.status(r, False)
    chk.msg(r, 'Thông báo không hợp lệ!')


def test_tc415_khong_lo_thong_bao_cua_user_khac(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending', username='khach2')
    chk.status(_huy(client, login, d['oid'], username='khach2'), True, 'huy cua khach2: ')
    _, cua_khach2 = _thong_bao(client, login, username='khach2')
    actual(f'thong bao khach2={cua_khach2}')
    assert cua_khach2, 'khach2 phải có thông báo'
    tb_id = cua_khach2[0]['ThongBaoId']
    _, cua_khach1 = _thong_bao(client, login, username='khach1')
    actual(f'thong bao khach1={cua_khach1}')
    assert all(int(x['ThongBaoId']) != int(tb_id) for x in cua_khach1)
    r = _danh_dau(client, login, tb_id, username='khach1')
    actual(f'danh dau thông bao cua nguoi khac: {r.status_code} {r.get_json()}')
    chk.status(r, False)


def test_tc416_loi_thong_bao_khong_hong_huy_don(client, login, chk, actual, tao_don,
                                                 monkeypatch):
    d = tao_don(status='Pending')

    def _loi(*args, **kwargs):
        raise RuntimeError('bang thong bao loi')

    monkeypatch.setattr(DonHangDao, 'tao_thong_bao', _loi)
    r = _huy(client, login, d['oid'])
    chk.status(r, True)
    chk.msg(r, f'Đã hủy đơn hàng #{d["oid"]} thành công!')
    trang_thai = _trang_thai(client, login, d['oid'])
    actual(f'status sau huy (co loi thong bao)={trang_thai}')
    assert trang_thai == 'Cancelled'
