# -*- coding: utf-8 -*-
"""CN-09 — Trang shop của Seller (BVA). 11 TC chưa có kết quả trong báo cáo."""
import uuid


def _ten(length=None):
    """Tên shop duy nhất; có thể ép đúng độ dài để test biên."""
    suffix = uuid.uuid4().hex[:8]
    if length is None:
        return 'tc09_' + suffix
    if length <= len(suffix):
        return suffix[:length]
    return ('tc09_' + suffix).ljust(length, 'A')[:length]


def _login_seller(client):
    r = client.post('/api/dang-nhap',
                    json={'tendangnhap': 'seller1', 'mat_khau': '123456'})
    assert r.get_json().get('status') is True, r.get_data(as_text=True)


def _cap_nhat(client, ten_shop, gioi_thieu='', tham_nien=''):
    return client.put('/api/seller/trang-shop', json={
        'ten_shop': ten_shop,
        'gioi_thieu': gioi_thieu,
        'tham_nien': tham_nien,
    })


def test_tc038_ten_shop_1_ky_tu(client, chk, actual):
    """BVA: ten_shop 1 ký tự, giới thiệu rỗng, thâm niên rỗng → vẫn lưu."""
    _login_seller(client)
    r = _cap_nhat(client, 'S', '', '')
    chk.status(r, True)
    chk.msg(r, 'Đã cập nhật trang shop thành công!')
    data = (r.get_json().get('data') or {})
    actual(f'data={data}')
    assert data.get('ten_shop') == 'S'


def test_tc039_ten_shop_2_ky_tu(client, chk, actual):
    """BVA: tên shop dài 2 ký tự → hợp lệ."""
    _login_seller(client)
    ten = _ten(2)
    r = _cap_nhat(client, ten)
    chk.status(r, True)
    actual(f'ten={ten}; data={r.get_json().get("data")}')
    assert (r.get_json().get('data') or {}).get('ten_shop') == ten


def test_tc040_ten_shop_149_ky_tu(client, chk, actual):
    """BVA: tên shop dài 149 ký tự (giới hạn 150) → hợp lệ."""
    _login_seller(client)
    ten = _ten(149)
    r = _cap_nhat(client, ten)
    chk.status(r, True)
    actual(f'do dai ten={len(ten)}; data={r.get_json().get("data")}')
    assert (r.get_json().get('data') or {}).get('ten_shop') == ten


def test_tc043_ten_shop_rong(client, chk):
    """ten_shop = '' → từ chối."""
    _login_seller(client)
    r = _cap_nhat(client, '')
    chk.status(r, False)
    chk.msg(r, 'Tên shop không được để trống!')


def test_tc045_gioi_thieu_499_ky_tu(client, chk, actual):
    """BVA: giới thiệu dài 499 ký tự (giới hạn 500) → hợp lệ."""
    _login_seller(client)
    gt = 'G' * 499
    r = _cap_nhat(client, _ten(), gt)
    chk.status(r, True)
    actual(f'do dai gioi thieu={len(gt)}')
    assert (r.get_json().get('data') or {}).get('gioi_thieu') == gt


def test_tc048_tham_nien_am_1(client, chk):
    """tham_nien = -1 → từ chối."""
    _login_seller(client)
    r = _cap_nhat(client, _ten(), '', -1)
    chk.status(r, False)
    chk.msg(r, 'Thâm niên phải từ 0 đến 100 năm!')


def test_tc049_tham_nien_0(client, chk, actual):
    """BVA: thâm niên 0 → lưu 0."""
    _login_seller(client)
    r = _cap_nhat(client, _ten(), '', 0)
    chk.status(r, True)
    actual(f'data={r.get_json().get("data")}')
    assert (r.get_json().get('data') or {}).get('tham_nien') == 0


def test_tc050_tham_nien_100(client, chk, actual):
    """BVA: thâm niên 100 → lưu 100."""
    _login_seller(client)
    r = _cap_nhat(client, _ten(), '', 100)
    chk.status(r, True)
    actual(f'data={r.get_json().get("data")}')
    assert (r.get_json().get('data') or {}).get('tham_nien') == 100


def test_tc051_tham_nien_101(client, chk):
    """BVA: thâm niên 101 → từ chối."""
    _login_seller(client)
    r = _cap_nhat(client, _ten(), '', 101)
    chk.status(r, False)
    chk.msg(r, 'Thâm niên phải từ 0 đến 100 năm!')


def test_tc052_tham_nien_de_trong(client, chk, actual):
    """Thâm niên để trống → lưu NULL; đọc lại qua GET /api/seller/trang-shop."""
    _login_seller(client)
    r = _cap_nhat(client, _ten(), '', '')
    chk.status(r, True)
    actual(f'data cap nhat={r.get_json().get("data")}')
    xem = client.get('/api/seller/trang-shop')
    chk.status(xem, True)
    gia_tri = (xem.get_json().get('data') or {}).get('tham_nien')
    actual(f'tham_nien doc lai={gia_tri}')
    assert gia_tri is None


def test_tc053_tham_nien_chu(client, chk):
    """tham_nien = 'abc' → không ép kiểu được, báo lỗi."""
    _login_seller(client)
    r = _cap_nhat(client, _ten(), '', 'abc')
    chk.status(r, False)
    chk.msg(r, 'Thâm niên phải từ 0 đến 100 năm!')
