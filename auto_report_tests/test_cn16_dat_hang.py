# -*- coding: utf-8 -*-
"""CN-16 — Đặt hàng (BVA)."""
from test_cn15_gio_hang import _gio, _lay_gia_ton, _them, gio_sach, tao_sp  # noqa: F401


TEN_MAC_DINH = 'A'
SDT_MAC_DINH = '0123456789'
DIA_CHI_MAC_DINH = '12 Lê Lợi, Phường 1, TP.HCM'


def _dia_chi_dai(tong):
    """Địa chỉ đúng `tong` ký tự, vẫn gồm 3 phần và tỉnh là TP.HCM."""
    duoi = ', Phường 1, TP.HCM'
    dau = '12 '
    return dau + 'A' * (tong - len(dau) - len(duoi)) + duoi


def _dat_hang(client, login, pid, qty=1, username='khach1', **over):
    login(username)
    payload = {
        'ReceiverName': TEN_MAC_DINH,
        'ReceiverPhone': SDT_MAC_DINH,
        'ShippingAddress': DIA_CHI_MAC_DINH,
        'PaymentMethod': 'COD',
        'Items': [{'ProductId': pid, 'Quantity': qty,
                   'ProductName': 'SP test', 'UnitPrice': 1, 'TotalPrice': 1}],
    }
    payload.update(over)
    return client.post('/api/don-hang/dat-hang', json=payload)


def _chi_tiet(client, login, oid):
    login('khach1')
    return client.get(f'/api/don-hang/hoa-don/{oid}')


def test_tc068_dat_hang_1_shop_tru_ton_xoa_gio(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=5)
    ton_before = _lay_gia_ton(pid)[0]
    them = _them(client, login, pid, 1)
    chk.status(them, True, 'them vao gio: ')
    r = _dat_hang(client, login, pid, 1)
    chk.status(r, True)
    body = r.get_json()
    actual(f'dat hang: {body}')
    ids = (body.get('data') or {}).get('order_ids') or []
    assert len(ids) == 1, 'phải tạo đúng 1 đơn'
    ton_after = _lay_gia_ton(pid)[0]
    _, items = _gio(client, login)
    actual(f'ton {ton_before} -> {ton_after}; gio={items}')
    assert ton_after == ton_before - 1
    assert all(int(x['ProductId']) != pid for x in items), 'món đã mua phải bị xóa khỏi giỏ'


def test_tc069_ten_nguoi_nhan_99(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 1, ReceiverName='A' * 99)
    chk.status(r, True)


def test_tc070_ten_nguoi_nhan_100(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 1, ReceiverName='A' * 100)
    chk.status(r, True)


def test_tc071_ten_nguoi_nhan_101(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 1, ReceiverName='A' * 101)
    chk.status(r, False)
    chk.msg(r, 'Tên người nhận quá dài, tối đa 100 ký tự!')


def test_tc073_sdt_9_so(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 1, ReceiverPhone='012345678')
    chk.status(r, False)
    chk.msg(r, 'Số điện thoại người nhận không hợp lệ!')


def test_tc074_sdt_11_so(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 1, ReceiverPhone='01234567890')
    chk.status(r, False)
    chk.msg(r, 'Số điện thoại người nhận không hợp lệ!')


def test_tc075_dia_chi_2_phan(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 1,
                  ShippingAddress='12 Lê Lợi, TP.HCM')
    chk.status(r, False)
    chk.msg(r, 'Địa chỉ giao hàng phải gồm số nhà, phường/xã và tỉnh/thành phố!')


def test_tc076_dia_chi_500_ky_tu(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    dia_chi = _dia_chi_dai(500)
    actual(f'do dai dia chi={len(dia_chi)}')
    assert len(dia_chi) == 500
    r = _dat_hang(client, login, pid, 1, ShippingAddress=dia_chi)
    chk.status(r, True)


def test_tc077_dia_chi_501_ky_tu(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    dia_chi = _dia_chi_dai(501)
    actual(f'do dai dia chi={len(dia_chi)}')
    assert len(dia_chi) == 501
    r = _dat_hang(client, login, pid, 1, ShippingAddress=dia_chi)
    chk.status(r, False)
    chk.msg(r, 'Địa chỉ giao hàng quá dài, tối đa 500 ký tự!')


def test_tc078_quantity_0(client, login, chk, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 0)
    chk.status(r, False)
    chk.msg(r, 'Số lượng sản phẩm không hợp lệ!')


def test_tc079_quantity_bang_ton(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 3)
    chk.status(r, True)
    ton = _lay_gia_ton(pid)[0]
    actual(f'ton sau dat hang={ton}')
    assert ton == 0


def test_tc080_quantity_ton_cong_1(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 4)
    chk.status(r, False)
    chk.msg(r, 'chỉ còn 3 sản phẩm trong kho!')
    actual(f'ton sau tu choi={_lay_gia_ton(pid)[0]}')
    assert _lay_gia_ton(pid)[0] == 3


def test_tc082_client_gui_fee_tong_tien_sai(client, login, chk, actual, tao_sp, gio_sach):
    pid = tao_sp(stock=3)
    r = _dat_hang(client, login, pid, 1,
                  ShippingFee=-1, TotalAmount=1, SubTotal=1)
    chk.status(r, True)
    oid = (r.get_json().get('data') or {}).get('order_ids', [None])[0]
    chi_tiet = _chi_tiet(client, login, oid)
    chk.status(chi_tiet, True, 'chi tiet don: ')
    don = (chi_tiet.get_json() or {}).get('data') or {}
    actual(f'ShippingFee={don.get("ShippingFee")}; TotalAmount={don.get("TotalAmount")}; SubTotal={don.get("SubTotal")}')
    assert float(don.get('ShippingFee') or 0) > 0, 'phí ship do server tính'
    assert float(don.get('TotalAmount') or 0) != 1, 'không dùng TotalAmount client gửi'
    assert float(don.get('SubTotal') or 0) == 10000.0
