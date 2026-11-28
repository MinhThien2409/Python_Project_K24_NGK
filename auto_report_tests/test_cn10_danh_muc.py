# -*- coding: utf-8 -*-
"""CN-10 — Quản lý danh mục (EP). 8 TC chưa có kết quả trong báo cáo."""
import uuid


def _unique():
    return 'tc10_' + uuid.uuid4().hex[:10]


def _login_quan_ly(client):
    r = client.post('/api/dang-nhap',
                    json={'tendangnhap': 'quanly1', 'mat_khau': '123456'})
    assert r.get_json().get('status') is True, r.get_data(as_text=True)


def test_tc014_xem_danh_muc_khong_can_dang_nhap(client, chk, actual):
    """GET /api/categories là route public, trả danh sách danh mục seed."""
    client.post('/api/dang-xuat')
    r = client.get('/api/categories')
    chk.http(r, 200)
    chk.status(r, True)
    data = r.get_json().get('data') or []
    actual(f'so danh muc tra ve={len(data)}')
    assert len(data) > 0, 'Categories seed phai co du lieu'


def test_tc016_ten_danh_muc_rong(client, chk):
    """ten = '' → từ chối, không lưu."""
    _login_quan_ly(client)
    r = client.post('/api/categories', json={'name': '', 'phi_san': 0})
    chk.status(r, False)
    chk.msg(r, 'Tên danh mục không được để trống!')


def test_tc017_ten_danh_muc_khoang_trang(client, chk):
    """ten = '   ' → trim thành rỗng, cùng thông báo."""
    _login_quan_ly(client)
    r = client.post('/api/categories', json={'name': '   ', 'phi_san': 0})
    chk.status(r, False)
    chk.msg(r, 'Tên danh mục không được để trống!')


def test_tc018_ten_danh_muc_trung(client, chk):
    """Danh mục 'Điện thoại' đã có trong seed → báo trùng."""
    _login_quan_ly(client)
    r = client.post('/api/categories', json={'name': 'Điện thoại', 'phi_san': 10})
    chk.status(r, False)
    chk.msg(r, "Danh mục 'Điện thoại' đã tồn tại!")


def test_tc019_phi_san_am(client, chk):
    _login_quan_ly(client)
    r = client.post('/api/categories', json={'name': _unique(), 'phi_san': -1})
    chk.status(r, False)
    chk.msg(r, 'Phí sàn phải từ 0% đến 50%!')


def test_tc020_phi_san_51(client, chk):
    _login_quan_ly(client)
    r = client.post('/api/categories', json={'name': _unique(), 'phi_san': 51})
    chk.status(r, False)
    chk.msg(r, 'Phí sàn phải từ 0% đến 50%!')


def test_tc021_phi_san_khong_phai_so(client, chk):
    _login_quan_ly(client)
    r = client.post('/api/categories', json={'name': _unique(), 'phi_san': 'abc'})
    chk.status(r, False)
    chk.msg(r, 'Phí sàn không hợp lệ!')


def test_tc025_customer_khong_them_danh_muc(client, chk, actual):
    """Customer gọi POST /api/categories → 403, không tạo được danh mục."""
    r_login = client.post('/api/dang-nhap',
                          json={'tendangnhap': 'khach1', 'mat_khau': '123456'})
    chk.status(r_login, True)
    ten = _unique()
    r = client.post('/api/categories', json={'name': ten, 'phi_san': 0})
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn không có quyền thực hiện chức năng này!')
    ds = client.get('/api/categories').get_json().get('data') or []
    co_moi = any(ten in str(x) for x in ds)
    actual(f'ten moi co trong danh sach={co_moi}')
    assert not co_moi, 'Customer khong duoc tao danh mục'
