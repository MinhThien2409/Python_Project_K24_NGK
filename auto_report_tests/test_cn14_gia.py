# -*- coding: utf-8 -*-
"""CN-14 — Đổi giá bán (BVA). 14 TC chưa có kết quả Excel.

Dùng sản phẩm tạo riêng (id > 49) cho mỗi test để không làm nhiễu dữ liệu
seed dùng chung với CN-11. Mọi kỳ vọng của báo cáo được đối chiếu qua
PUT /api/seller/san-pham/<id>/gia và GET /api/products/<id>.
"""
import uuid

CAT_HOP_LE = 1


def _unique(prefix='tc14'):
    return '%s_%s' % (prefix, uuid.uuid4().hex[:10])


def _login_seller(login):
    r = login('seller1')
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status'), \
        'Khong dang nhap duoc seller1'


def _new_product(client, price=100000, old_price=None):
    name = _unique('tc14sp')
    r = client.post('/api/seller/san-pham', json={
        'name': name, 'description': 'san pham test doi gia',
        'price': price, 'old_price': old_price,
        'quantity': 10, 'category_id': CAT_HOP_LE})
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status'), \
        'Khong tao duoc san pham: %s' % (r.get_json(silent=True),)
    return r.get_json()['product_id']


def _detail(client, pid):
    r = client.get('/api/products/%s' % pid)
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status')
    return r.get_json()['data']


def _doi_gia(client, pid, payload):
    return client.put('/api/seller/san-pham/%s/gia' % pid, json=payload)


def test_tc054_legacy_gia_moi_1(client, login, chk, actual):
    """Legacy: gia_moi=1 -> status=True, 'Đã cập nhật giá bán!', Price=1."""
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {'gia_moi': 1})
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Đã cập nhật giá bán!')
    p = _detail(client, pid)
    actual('data=%s; price sau=%s; old_price sau=%s'
           % (r.get_json().get('data'), p['price'], p['old_price']))
    assert p['price'] == 1.0


def test_tc055_legacy_gia_moi_0(client, login, chk, actual):
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {'gia_moi': 0})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá bán phải lớn hơn 0!')
    actual('price sau=%s' % _detail(client, pid)['price'])


def test_tc056_legacy_gia_moi_am(client, login, chk, actual):
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {'gia_moi': -1})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá bán phải lớn hơn 0!')


def test_tc057_legacy_gia_moi_sai_kieu(client, login, chk, actual):
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {'gia_moi': 'abc'})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá bán phải lớn hơn 0!')


def test_tc058_giam_gia_km_0(client, login, chk, actual):
    """km=0: báo cáo kỳ vọng Price=0; API từ chối vì giá bán phải > 0."""
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {
        'giam_gia': True, 'gia_goc': 100000, 'gia_khuyen_mai': 0})
    chk.http(r, 200)
    body = r.get_json(silent=True) or {}
    p = _detail(client, pid)
    actual('status=%s; message=%r; data=%s; price=%s; old_price=%s'
           % (body.get('status'), body.get('message'), body.get('data'),
              p['price'], p['old_price']))
    actual('KỲ VỌNG BÁO CÁO: status=True; Price=0; OldPrice=100000; '
           'discount=100%% — HIỆN TẠI backend cap_nhat_gia() từ chối price<=0')
    assert body.get('status') is False, 'Hanh vi hien tai: tu choi Price=0'
    assert body.get('message'), 'Phai co thong bao loi'
    assert p['price'] == 100000.0, 'Gia khong duoc thay doi'


def test_tc059_giam_gia_km_1(client, login, chk, actual):
    """km=1/goc=100000: discount làm tròn 2 chữ số -> 100.0 (báo cáo ~99,999%)."""
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {
        'giam_gia': True, 'gia_goc': 100000, 'gia_khuyen_mai': 1})
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Đã cập nhật giá bán!')
    data = (r.get_json(silent=True) or {}).get('data') or {}
    p = _detail(client, pid)
    actual('data=%s; price=%s; old_price=%s' % (data, p['price'], p['old_price']))
    actual('KỲ VỌNG BÁO CÁO: discount ≈ 99,999%%; API lam tron 2 chu so -> %s%%'
           % data.get('discount_percent'))
    assert data['price'] == 1.0
    assert data['old_price'] == 100000.0
    assert data['discount_percent'] == 100.0


def test_tc060_giam_gia_km_99999(client, login, chk, actual):
    """km=99999/goc=100000: discount làm tròn -> 0.0 (báo cáo ~0,001%)."""
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {
        'giam_gia': True, 'gia_goc': 100000, 'gia_khuyen_mai': 99999})
    chk.http(r, 200)
    chk.status(r, True)
    data = (r.get_json(silent=True) or {}).get('data') or {}
    p = _detail(client, pid)
    actual('data=%s; price=%s; old_price=%s' % (data, p['price'], p['old_price']))
    actual('KỲ VỌNG BÁO CÁO: discount ≈ 0,001%%; API lam tron 2 chu so -> %s%%'
           % data.get('discount_percent'))
    assert data['price'] == 99999.0
    assert data['old_price'] == 100000.0
    assert data['discount_percent'] == 0.0


def test_tc061_giam_gia_km_bang_goc(client, login, chk, actual):
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {
        'giam_gia': True, 'gia_goc': 100000, 'gia_khuyen_mai': 100000})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá khuyến mãi phải nhỏ hơn giá gốc!')
    actual('price khong doi: %s' % _detail(client, pid)['price'])


def test_tc062_giam_gia_km_lon_hon_goc(client, login, chk, actual):
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {
        'giam_gia': True, 'gia_goc': 100000, 'gia_khuyen_mai': 100001})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá khuyến mãi phải nhỏ hơn giá gốc!')


def test_tc063_giam_gia_km_am(client, login, chk, actual):
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {'giam_gia': True, 'gia_khuyen_mai': -1})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá khuyến mãi không được âm!')


def test_tc064_gia_goc_bang_0(client, login, chk, actual):
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {'giam_gia': True, 'gia_goc': 0,
                              'gia_khuyen_mai': 1})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá gốc phải lớn hơn 0!')


def test_tc065_gia_goc_sai_kieu(client, login, chk, actual):
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {'giam_gia': True, 'gia_goc': 'abc',
                              'gia_khuyen_mai': 1})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá gốc không hợp lệ!')


def test_tc066_khong_giam_gia_gia_goc_50000(client, login, chk, actual):
    """giam_gia=false; gia_goc=50000 -> Price=50000, OldPrice=NULL."""
    _login_seller(login)
    pid = _new_product(client)
    r = _doi_gia(client, pid, {'giam_gia': False, 'gia_goc': 50000})
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Đã cập nhật giá bán!')
    data = (r.get_json(silent=True) or {}).get('data') or {}
    p = _detail(client, pid)
    actual('data=%s; price=%s; old_price=%r' % (data, p['price'], p['old_price']))
    assert data['price'] == 50000.0
    assert data['old_price'] is None
    assert p['price'] == 50000.0
    assert p['old_price'] is None, 'OldPrice phai la NULL'


def test_tc067_doi_gia_san_pham_shop_khac(client, login, chk, actual):
    """EP: đổi giá SP shop khác -> status=False, không đổi giá."""
    _login_seller(login)
    own = {p['id'] for p in client.get('/api/seller/san-pham').get_json()['data']}
    other = None
    for p in client.get('/api/products').get_json()['data']:
        if p['id'] not in own:
            other = p
            break
    assert other is not None, 'Khong tim thay san pham cua shop khac'
    actual('san pham shop khac: id=%s, ten=%s, price=%s'
           % (other['id'], other['name'], other['price']))
    r = _doi_gia(client, other['id'], {'gia_moi': 12345})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Không có quyền thao tác trên sản phẩm này!')
    after = _detail(client, other['id'])
    actual('price sau=%s' % after['price'])
    assert after['price'] == float(other['price'])
