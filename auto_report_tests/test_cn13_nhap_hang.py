# -*- coding: utf-8 -*-
"""CN-13 — Nhập hàng (DA). 18 TC chưa có kết quả Excel."""
import uuid

GIECK_X = 300000  # giá nhập dùng trong design table A


def _unique(prefix='tc13'):
    return '%s_%s' % (prefix, uuid.uuid4().hex[:10])


def _login_seller(login):
    r = login('seller1')
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status'), \
        'Khong dang nhap duoc seller1'


def _new_product(client, so_luong=10, **over):
    """Tạo sản phẩm + nhập lần đầu qua API để có product_id thuộc shop seller1."""
    payload = {
        'name': _unique('tc13sp'),
        'quantity': so_luong,
        'price': 100000,
        'description': 'san pham test nhap hang',
        'category_id': 1,
        'gia_nhap': 10000,
    }
    payload.update(over)
    r = client.post('/api/seller/san-pham/tao-va-nhap', json=payload)
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status'), \
        'Khong tao duoc san pham: %s' % (r.get_json(silent=True),)
    return r.get_json()['data']['product_id']


def _new_product_plain(client, so_luong=0):
    """Tạo sản phẩm qua API, KHÔNG nhập lần đầu — dùng cho B1/B2 (tồn ban đầu = 0)."""
    r = client.post('/api/seller/san-pham', json={
        'name': _unique('tc13plain'), 'description': 'san pham test nhap hang',
        'price': 100000, 'quantity': so_luong, 'category_id': 1})
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status'), \
        'Khong tao duoc san pham: %s' % (r.get_json(silent=True),)
    return r.get_json()['product_id']


def _stock(client, product_id):
    r = client.get('/api/products/%s' % product_id)
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status')
    return r.get_json()['data']['quantity'] or 0


def _nhap(client, product_id, so_luong, gia_nhap=GIECK_X, **over):
    payload = {'so_luong': so_luong, 'gia_nhap': gia_nhap,
               'ghi_chu': 'TC nhap hang'}
    payload.update(over)
    return client.post('/api/seller/san-pham/%s/nhap-hang' % product_id,
                       json=payload)


def _history(client):
    r = client.get('/api/seller/lich-su-nhap-hang')
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status')
    return r.get_json()['data'] or []


def _rows_for(history, product_id):
    return [h for h in history if h.get('product_id') == product_id]


def _rows_for_receipt(client, product_id, receipt_id):
    """Chỉ lấy dòng log thuộc phiếu nhập vừa tạo (history ORDER BY DESC)."""
    return [h for h in _rows_for(_history(client), product_id)
            if h.get('receipt_id') == receipt_id]


def _other_store_product(client):
    own = {p['id'] for p in client.get('/api/seller/san-pham').get_json()['data']}
    for p in client.get('/api/products').get_json()['data']:
        if p['id'] not in own:
            return p
    raise AssertionError('Khong tim thay san pham cua shop khac')


def test_tc085_a2_nhap_1(client, login, chk, actual):
    """A2: x=1 -> status=True, tồn +1, 1 bản ghi lịch sử."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = _nhap(client, pid, 1)
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Đã nhập thêm 1 sản phẩm!')
    after = _stock(client, pid)
    receipt_id = ((r.get_json(silent=True) or {}).get('data') or {}).get('receipt_id')
    added = _rows_for_receipt(client, pid, receipt_id)
    h_after = _rows_for(_history(client), pid)
    actual('ton %d -> %d; lich su %d -> %d dong; data=%s'
           % (before, after, h_before, len(h_after), r.get_json().get('data')))
    actual('dong log cua phieu %s: %s' % (receipt_id, added))
    assert after == before + 1
    assert len(h_after) == h_before + 1
    assert len(added) == 1


def test_tc086_a3_nhap_20_thanh_tien_6m(client, login, chk, actual):
    """A3: x=20, y=300000 -> thành tiền 6.000.000, tồn +20, 1 log."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = _nhap(client, pid, 20, 300000)
    chk.http(r, 200)
    chk.status(r, True)
    data = r.get_json(silent=True).get('data') or {}
    actual('data=%s' % data)
    added = _rows_for_receipt(client, pid, data.get('receipt_id'))
    rows = _rows_for(_history(client), pid)
    actual('cac dong lich su cua phieu: %s' % added)
    assert _stock(client, pid) == before + 20
    assert len(rows) == h_before + 1
    assert len(added) == 1
    assert float(added[0]['total_cost']) == 6000000.0


def test_tc087_a4_so_luong_am(client, login, chk, actual):
    """A4: x=-5 -> từ chối, tồn không đổi."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = _nhap(client, pid, -5)
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Số lượng nhập phải lớn hơn 0!')
    actual('ton truoc/sau: %d/%d; log: %d/%d'
           % (before, _stock(client, pid), h_before,
              len(_rows_for(_history(client), pid))))
    assert _stock(client, pid) == before
    assert len(_rows_for(_history(client), pid)) == h_before


def test_tc088_a5_1_5_don_le_bi_cat_thanh_1(client, login, chk, actual):
    """Hành vi hiện tại: int(1.5)=1, chấp nhận, tồn +1 (khác đặc tả số nguyên)."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    r = _nhap(client, pid, 1.5)
    chk.http(r, 200)
    chk.status(r, True)
    after = _stock(client, pid)
    actual('so_luong gui=1.5 -> status=True; ton %d -> %d; message=%s'
           % (before, after, r.get_json().get('message')))
    actual('PHÁT HIỆN: mã nguồn SanPhamBus.nhap_hang dùng int(so_luong_nhap) '
           'nên 1.5 bị cắt thành 1; TRD kỳ vọng từ chối — cần nhóm quyết định')
    assert after == before + 1, 'int(1.5)=1 theo hành vi hiện tại'


def test_tc089_a6_1_5_phieu_nhieu_dong_bi_tu_choi(client, login, chk, actual):
    """A6: phiếu nhiều dòng có 1.5 -> status=False, cả phiếu không nhập."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = client.post('/api/seller/nhap-hang', json={'items': [
        {'product_id': pid, 'quantity': 1.5, 'unit_cost': 300000}]})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Số lượng nhập phải là số nguyên lớn hơn 0!')
    actual('ton truoc/sau: %d/%d; log: %d/%d'
           % (before, _stock(client, pid), h_before,
              len(_rows_for(_history(client), pid))))
    assert _stock(client, pid) == before
    assert len(_rows_for(_history(client), pid)) == h_before


def test_tc090_a7_gia_nhap_bang_0(client, login, chk, actual):
    """A7: y=0 được chấp nhận, thành tiền 0."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = _nhap(client, pid, 20, 0)
    chk.http(r, 200)
    chk.status(r, True)
    data = (r.get_json(silent=True) or {}).get('data') or {}
    added = _rows_for_receipt(client, pid, data.get('receipt_id'))
    actual('ton %d -> %d; dong log cua phieu: %s' % (before, _stock(client, pid), added))
    assert _stock(client, pid) == before + 20
    assert len(added) == 1
    assert float(added[0]['total_cost']) == 0.0


def test_tc091_a8_gia_nhap_am_nho(client, login, chk, actual):
    """A8: y=-0.01 -> 'Giá nhập không được âm!', tồn không đổi."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = _nhap(client, pid, 20, -0.01)
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá nhập không được âm!')
    actual('ton truoc/sau: %d/%d; log %d/%d'
           % (before, _stock(client, pid), h_before,
              len(_rows_for(_history(client), pid))))
    assert _stock(client, pid) == before
    assert len(_rows_for(_history(client), pid)) == h_before


def test_tc092_a9_gia_nhap_am_lon(client, login, chk, actual):
    """A9: y=-1000 -> cùng thông báo, dữ liệu không đổi."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = _nhap(client, pid, 20, -1000)
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá nhập không được âm!')
    actual('ton truoc/sau: %d/%d; log %d/%d'
           % (before, _stock(client, pid), h_before,
              len(_rows_for(_history(client), pid))))
    assert _stock(client, pid) == before
    assert len(_rows_for(_history(client), pid)) == h_before


def test_tc093_a10_gia_nhap_nan(client, login, chk, actual):
    """A10: y='nan' -> status=False; API không 500 (DAO roll back)."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = _nhap(client, pid, 20, 'nan')
    chk.http(r, 200)
    chk.status(r, False)
    msg = str((r.get_json(silent=True) or {}).get('message') or '')
    actual('message thuc te=%r (ky vong báo cáo: "Giá nhập không hợp lệ!")' % msg)
    actual('ton truoc/sau: %d/%d; log %d/%d'
           % (before, _stock(client, pid), h_before,
              len(_rows_for(_history(client), pid))))
    assert _stock(client, pid) == before
    assert len(_rows_for(_history(client), pid)) == h_before
    assert msg, 'Phai co thong bao loi'


def test_tc094_a11_gia_nhap_de_trong(client, login, chk, actual):
    """A11: y rỗng -> chấp nhận; tồn +20; unit_cost lưu 0 (quy tắc hiện tại)."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = _nhap(client, pid, 20, '')
    chk.http(r, 200)
    chk.status(r, True)
    data = (r.get_json(silent=True) or {}).get('data') or {}
    added = _rows_for_receipt(client, pid, data.get('receipt_id'))
    actual('ton %d -> %d; dong log cua phieu: %s' % (before, _stock(client, pid), added))
    assert _stock(client, pid) == before + 20
    assert len(added) == 1
    assert float(added[0]['unit_cost']) == 0.0


def test_tc095_b1_ton_thap_nhap_max(client, login, chk, actual):
    """B1: x=2147483647 (int.max) -> status=True, tồn = 2147483647."""
    _login_seller(login)
    pid = _new_product_plain(client, so_luong=0)
    before = _stock(client, pid)
    actual('ton ban dau=%s' % before)
    r = _nhap(client, pid, 2147483647, 1)
    chk.http(r, 200)
    chk.status(r, True)
    actual('data=%s; ton hien tai=%s' % (r.get_json().get('data'), _stock(client, pid)))
    assert _stock(client, pid) == 2147483647


def test_tc096_b2_vuot_int_max(client, login, chk, actual):
    """B2: x=2147483648 -> từ chối có kiểm soát (không 500), tồn không đổi."""
    _login_seller(login)
    pid = _new_product_plain(client, so_luong=0)
    before = _stock(client, pid)
    r = _nhap(client, pid, 2147483648, 1)
    chk.http(r, 200)
    msg = str((r.get_json(silent=True) or {}).get('message') or '')
    actual('status=%s; message=%r; ton %d -> %d'
           % ((r.get_json(silent=True) or {}).get('status'), msg,
              before, _stock(client, pid)))
    assert (r.get_json(silent=True) or {}).get('status') is False
    assert r.status_code < 500
    assert _stock(client, pid) == before


def test_tc097_b3_ton_cao_cong_647(client, login, chk, actual):
    """B3: tồn 2147483000 + 647 = 2147483647 (đúng biên) -> status=True."""
    _login_seller(login)
    pid = _new_product(client, so_luong=2147483000)
    actual('ton ban dau=%s' % _stock(client, pid))
    r = _nhap(client, pid, 647, 1)
    chk.http(r, 200)
    chk.status(r, True)
    actual('data=%s; ton sau=%s' % (r.get_json().get('data'), _stock(client, pid)))
    assert _stock(client, pid) == 2147483647


def test_tc098_b4_ton_cao_cong_648(client, login, chk, actual):
    """B4: 2147483000 + 648 vượt int -> từ chối có kiểm soát, tồn không đổi."""
    _login_seller(login)
    pid = _new_product(client, so_luong=2147483000)
    before = _stock(client, pid)
    actual('ton ban dau=%s' % before)
    r = _nhap(client, pid, 648, 1)
    chk.http(r, 200)
    msg = str((r.get_json(silent=True) or {}).get('message') or '')
    actual('status=%s; message=%r; ton %d -> %d'
           % ((r.get_json(silent=True) or {}).get('status'), msg,
              before, _stock(client, pid)))
    assert (r.get_json(silent=True) or {}).get('status') is False
    assert r.status_code < 500
    assert _stock(client, pid) == before


def test_tc099_san_pham_shop_khac(client, login, chk, actual):
    """EP: nhập SP shop khác -> status=False, tồn không đổi."""
    _login_seller(login)
    other = _other_store_product(client)
    before = other['quantity']
    actual('san pham shop khac: id=%s, ten=%s, ton=%s' %
           (other['id'], other['name'], before))
    r = _nhap(client, other['id'], 5)
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Không có quyền thao tác trên sản phẩm này!')
    after = _product_stock(client, other['id'])
    actual('ton sau=%s' % after)
    assert after == before


def _product_stock(client, product_id):
    r = client.get('/api/products/%s' % product_id)
    return (r.get_json(silent=True) or {}).get('data', {}).get('quantity', 0)


def test_tc101_phieu_nhap_rong(client, login, chk, actual):
    """EP: items=[] -> 'Phiếu nhập phải có ít nhất một sản phẩm!'."""
    _login_seller(login)
    r = client.post('/api/seller/nhap-hang', json={'items': []})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Phiếu nhập phải có ít nhất một sản phẩm!')


def test_tc102_gop_dong_cung_product_id(client, login, chk, actual):
    """DT: 2 dòng 10@30k + 5@33k -> gộp 15, đơn giá bình quân 31.000."""
    _login_seller(login)
    pid = _new_product(client, so_luong=10)
    before = _stock(client, pid)
    h_before = len(_rows_for(_history(client), pid))
    r = client.post('/api/seller/nhap-hang', json={'items': [
        {'product_id': pid, 'quantity': 10, 'unit_cost': 30000},
        {'product_id': pid, 'quantity': 5, 'unit_cost': 33000}]})
    chk.http(r, 200)
    chk.status(r, True)
    data = r.get_json(silent=True).get('data') or {}
    actual('data=%s' % data)
    items = data.get('items') or []
    assert len(items) == 1, 'Phai gop thanh 1 dong'
    assert items[0]['product_id'] == pid
    assert items[0]['quantity'] == 15
    added = _rows_for_receipt(client, pid, data.get('receipt_id'))
    actual('dong lich su cua phieu: %s' % added)
    assert len(added) == 1
    assert float(added[0]['unit_cost']) == 31000.0
    assert _stock(client, pid) == before + 15


def test_tc104_tao_moi_nhap_khong_chon_danh_muc(client, login, chk, actual):
    """EP: tao-va-nhap không gửi category_id -> CategoryId mặc định = 1."""
    _login_seller(login)
    name = _unique('tc104')
    r = client.post('/api/seller/san-pham/tao-va-nhap', json={
        'name': name, 'quantity': 7, 'price': 100000,
        'description': 'khong chon danh muc'})
    chk.http(r, 200)
    chk.status(r, True)
    data = r.get_json(silent=True).get('data') or {}
    actual('data=%s; message=%s' % (data, r.get_json().get('message')))
    pid = data['product_id']
    d = client.get('/api/products/%s' % pid)
    chk.status(d, True)
    p = d.get_json()['data']
    actual('category_id=%s; quantity=%s' % (p['category_id'], p['quantity']))
    assert p['category_id'] == 1
    assert p['quantity'] == 7
