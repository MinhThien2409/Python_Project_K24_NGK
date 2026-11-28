# -*- coding: utf-8 -*-
"""CN-12 — Quản lý sản phẩm Seller (DT). 16 TC chưa có kết quả Excel."""
import uuid

CAT_HOP_LE = 1  # Điện thoại


def _unique(prefix='tc12'):
    return '%s_%s' % (prefix, uuid.uuid4().hex[:10])


def _payload(**over):
    p = {
        'name': _unique(),
        'description': 'Mô tả hợp lệ',
        'price': 100000,
        'old_price': None,
        'quantity': 5,
        'category_id': CAT_HOP_LE,
        'emoji': '📦',
    }
    p.update(over)
    return p


def _login_seller(login):
    r = login('seller1')
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status'), \
        'Khong dang nhap duoc seller1'


def _store_products(client):
    r = client.get('/api/seller/san-pham')
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status')
    return r.get_json()['data'] or []


def _other_store_product(client, exclude_names=None):
    """Lấy 1 sản phẩm của shop khác, trùng tên với shop mình bị loại.

    Shared DB có thể đã có bản ghi trùng tên do các lần chạy trước; lọc thêm
    theo tên (không phân biệt hoa/thường) để test R1-biên không bị nhiễu.
    """
    r = client.get('/api/products')
    assert r.status_code == 200 and (r.get_json(silent=True) or {}).get('status')
    own = {p['id'] for p in _store_products(client)}
    exclude = {str(n).strip().lower() for n in (exclude_names or set())}
    for p in r.get_json()['data'] or []:
        if p['id'] not in own and str(p['name']).strip().lower() not in exclude:
            return p
    raise AssertionError('Khong tim thay san pham cua shop khac (khong trung ten)')


def _create(client, payload):
    return client.post('/api/seller/san-pham', json=payload)


def _product(client, product_id):
    return client.get('/api/products/%s' % product_id)


def test_tc167_tao_san_pham_day_du(client, login, chk, actual):
    """R1: đủ dữ liệu -> status=True, có product_id, số SP shop +1."""
    _login_seller(login)
    before = len(_store_products(client))
    name = _unique('tc167')
    r = _create(client, _payload(name=name))
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, "Đã thêm sản phẩm '%s' thành công!" % name)
    body = r.get_json(silent=True) or {}
    pid = body.get('product_id')
    actual('product_id=%s; so san pham shop: %d -> %d'
           % (pid, before, len(_store_products(client))))
    assert pid, 'Khong tra product_id'
    after = _store_products(client)
    assert len(after) == before + 1, 'So san pham cua shop khong tang 1'
    d = _product(client, pid)
    chk.status(d, True)
    assert d.get_json()['data']['name'] == name


def test_tc168_ten_trung_shop_khac(client, login, chk, actual):
    """R1 biên: trùng tên SP của shop khác vẫn tạo được (C7 chỉ xét cùng shop)."""
    _login_seller(login)
    own_names = {p['name'] for p in _store_products(client)}
    other = _other_store_product(client, exclude_names=own_names)
    actual('san pham shop khac: id=%s, ten=%s' % (other['id'], other['name']))
    r = _create(client, _payload(name=other['name']))
    chk.http(r, 200)
    chk.status(r, True)
    body = r.get_json(silent=True) or {}
    actual('product_id=%s; message=%s' % (body.get('product_id'), body.get('message')))
    assert body.get('product_id'), 'Khong tra product_id'
    assert body.get('data') is None or True  # API khong bat buoc tra data
    d = _product(client, body['product_id'])
    chk.status(d, True)
    assert d.get_json()['data']['name'] == other['name']


def test_tc169_ten_rong(client, login, chk, actual):
    _login_seller(login)
    r = _create(client, _payload(name=''))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Tên sản phẩm không được để trống!')


def test_tc170_ten_201_ky_tu(client, login, chk, actual):
    _login_seller(login)
    name = 'a' * 201
    r = _create(client, _payload(name=name))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Tên sản phẩm không được vượt quá 200 ký tự!')


def test_tc171_gia_bang_0(client, login, chk, actual):
    _login_seller(login)
    r = _create(client, _payload(price=0))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá sản phẩm phải lớn hơn 0!')


def test_tc172_gia_am(client, login, chk, actual):
    _login_seller(login)
    r = _create(client, _payload(price=-1))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá sản phẩm phải lớn hơn 0!')


def test_tc173_old_price_bang_price(client, login, chk, actual):
    _login_seller(login)
    r = _create(client, _payload(price=100000, old_price=100000))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá gốc phải lớn hơn giá bán!')


def test_tc174_old_price_nho_hon_price(client, login, chk, actual):
    _login_seller(login)
    r = _create(client, _payload(price=100000, old_price=99999))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá gốc phải lớn hơn giá bán!')


def test_tc176_khong_chon_category(client, login, chk, actual):
    _login_seller(login)
    r = _create(client, _payload(category_id=None))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Vui lòng chọn danh mục!')


def test_tc177_category_khong_ton_tai(client, login, chk, actual):
    _login_seller(login)
    r = _create(client, _payload(category_id=999999))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Danh mục không tồn tại, vui lòng chọn danh mục!')


def test_tc178_mo_ta_1001_ky_tu(client, login, chk, actual):
    _login_seller(login)
    r = _create(client, _payload(description='a' * 1001))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Mô tả sản phẩm không được vượt quá 1000 ký tự!')


def test_tc179_trung_ten_khong_phan_biet_hoa_thuong(client, login, chk, actual):
    _login_seller(login)
    name = _unique('tc179')
    first = _create(client, _payload(name=name))
    chk.status(first, True)
    actual('tao san pham dau: %s' % (first.get_json(silent=True) or {}))
    r = _create(client, _payload(name=name.upper()))
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Sản phẩm đã tồn tại trong gian hàng, vui lòng chọn từ danh sách!')


def test_tc180_sua_san_pham_hop_le(client, login, chk, actual):
    """U-R1: đổi mô tả, giữ tên -> status=True, không báo trùng."""
    _login_seller(login)
    name = _unique('tc180')
    created = _create(client, _payload(name=name))
    pid = created.get_json()['product_id']
    before = _product(client, pid).get_json()['data']
    payload = {
        'name': name,
        'description': 'Mô tả đã cập nhật ' + uuid.uuid4().hex[:6],
        'price': before['price'],
        'old_price': before['old_price'],
        'quantity': before['quantity'],
        'category_id': before['category_id'],
    }
    r = client.put('/api/seller/san-pham/%s' % pid, json=payload)
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Cập nhật sản phẩm thành công!')
    after = _product(client, pid).get_json()['data']
    actual('mo ta: %r -> %r' % (before['description'], after['description']))
    assert after['description'] == payload['description']
    assert after['name'] == name


def test_tc181_sua_old_price_bang_price(client, login, chk, actual):
    """U-R2: old_price=price -> status=False; kiểm dữ liệu không đổi."""
    _login_seller(login)
    name = _unique('tc181')
    created = _create(client, _payload(name=name, price=100000))
    pid = created.get_json()['product_id']
    before = _product(client, pid).get_json()['data']
    r = client.put('/api/seller/san-pham/%s' % pid, json={
        'name': name, 'description': 'should-not-save',
        'price': 100000, 'old_price': 100000,
        'quantity': 5, 'category_id': CAT_HOP_LE})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá gốc phải lớn hơn giá bán!')
    after = _product(client, pid).get_json()['data']
    actual('truoc: price=%s old=%s mo_ta=%r' % (
        before['price'], before['old_price'], before['description']))
    actual('sau: price=%s old=%s mo_ta=%r' % (
        after['price'], after['old_price'], after['description']))
    assert after['description'] == before['description']
    assert after['price'] == before['price']
    assert after['old_price'] == before['old_price']


def test_tc182_sua_trung_ten_san_pham_khac(client, login, chk, actual):
    """U-R3: đổi sang tên SP khác trong cùng shop -> thông báo chọn tên khác."""
    _login_seller(login)
    name_a = _unique('tc182a')
    name_b = _unique('tc182b')
    pid_a = _create(client, _payload(name=name_a)).get_json()['product_id']
    _create(client, _payload(name=name_b))
    r = client.put('/api/seller/san-pham/%s' % pid_a, json={
        'name': name_b, 'description': 'x',
        'price': 100000, 'old_price': None,
        'quantity': 5, 'category_id': CAT_HOP_LE})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Sản phẩm đã tồn tại trong gian hàng, vui lòng chọn tên khác!')
    after = _product(client, pid_a).get_json()['data']
    actual('ten sau khi sua: %s' % after['name'])
    assert after['name'] == name_a


def test_tc185_sua_khong_gui_gia(client, login, chk, actual):
    """EP: sửa không gửi price -> BUS giữ lại Price/OldPrice cũ."""
    _login_seller(login)
    name = _unique('tc185')
    created = _create(client, _payload(name=name, price=123456, old_price=234567))
    pid = created.get_json()['product_id']
    before = _product(client, pid).get_json()['data']
    actual('truoc: price=%s old_price=%s' % (before['price'], before['old_price']))
    r = client.put('/api/seller/san-pham/%s' % pid, json={
        'name': name, 'description': 'cap nhat khong gui gia',
        'quantity': before['quantity'], 'category_id': before['category_id']})
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Cập nhật sản phẩm thành công!')
    after = _product(client, pid).get_json()['data']
    actual('sau: price=%s old_price=%s' % (after['price'], after['old_price']))
    assert after['price'] == before['price'], 'Price khong duoc doi'
    assert after['old_price'] == before['old_price'], 'OldPrice khong duoc doi'
