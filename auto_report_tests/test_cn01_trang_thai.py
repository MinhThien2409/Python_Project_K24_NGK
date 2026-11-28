# -*- coding: utf-8 -*-
"""CN-01 — Luồng trạng thái ứng dụng / menu theo vai trò (ST). 10 TC."""
import uuid
from pathlib import Path

import app as app_module

ROOT = Path(__file__).resolve().parent.parent
BANNED = 'Tài khoản của bạn đã bị khóa!'


def _fresh_client():
    return app_module.app.test_client()


def _register(client, prefix='cn01_'):
    username = prefix + uuid.uuid4().hex[:10]
    r = client.post('/api/dang-ky', json={
        'ten_user': 'User CN01',
        'dia_chi': 'Hà Nội',
        'sdt': '0901234567',
        'tendangnhap': username,
        'mat_khau': 'abc123',
    })
    assert r.status_code == 200 and r.get_json().get('status') is True, \
        f'Không tạo được user phụ trợ: {r.get_data(as_text=True)[:300]}'
    return username


def _create_temp_seller():
    """Tạo Seller mới hoàn toàn qua API (đăng ký → profile → gửi đơn → duyệt)."""
    seller = _fresh_client()
    username = _register(seller, 'cn01sel_')
    seller.post('/api/dang-nhap', json={'tendangnhap': username, 'mat_khau': 'abc123'})
    uid = seller.get('/api/phien').get_json()['data']['ma_user']
    seller.post('/api/cap-nhat-profile', json={
        'ten_user': 'Seller CN01', 'dia_chi': 'Hà Nội',
        'sdt': '0901234567', 'cmnd': '123456789012',
    })
    shop = 'CN01Shop_' + uuid.uuid4().hex[:8]
    req = seller.post('/api/dang-ky-gian-hang', json={
        'StoreName': shop, 'Phone': '0901234567', 'Category': 'Điện tử',
        'Description': 'Shop phu trợ CN01', 'Address': 'Hà Nội',
    })
    assert req.get_json().get('status') is True, f'Không gửi được đơn: {req.get_json()}'
    manager = _fresh_client()
    manager.post('/api/dang-nhap', json={'tendangnhap': 'quanly1', 'mat_khau': '123456'})
    requests_ = manager.get('/api/seller-requests').get_json().get('data') or []
    found = [x for x in requests_ if x.get('shop_name') == shop]
    assert found, f'Không tìm thấy đơn {shop} trong /api/seller-requests'
    approve = manager.post(f"/api/duyet-seller/{found[-1]['request_id']}")
    assert approve.get_json().get('status') is True, f'Không duyệt được đơn: {approve.get_json()}'
    return seller, uid


def test_tc390_trang_chu_get_tra_html(client, chk, actual):
    """S0→S1: GET / khi server chạy → HTTP 200, HTML hiển thị."""
    r = client.get('/')
    chk.http(r, 200)
    html = r.get_data(as_text=True)
    actual(f'do dai HTML={len(html)}; tieu de={html[html.find("<title>"):html.find("</title>") + 8][:160]}')
    assert '<html' in html.lower() and '<body' in html.lower()
    actual('khong the doc console trinh duyet qua API; can kiem tra them tren UI')


def test_tc392_customer_dang_nhap_roi_tai_lai_trang(client, login, chk, actual):
    """S1→S2: Customer đăng nhập, reload → vẫn giữ phiên Customer."""
    d = login('khach1', '123456')
    chk.status(d, True)
    p1 = client.get('/api/phien')
    chk.status(p1, True)
    role1 = (p1.get_json() or {}).get('data', {}).get('ten_vai_tro')
    home = client.get('/')
    chk.http(home, 200)
    p2 = client.get('/api/phien')
    chk.status(p2, True)
    role2 = (p2.get_json() or {}).get('data', {}).get('ten_vai_tro')
    actual(f'role truoc reload={role1}; sau reload={role2}; GET / HTTP={home.status_code}')
    assert role1 == role2 == 'Customer'
    actual('menu khach hang + gio + lich su don chi thay tren UI; API xac nhan van giu phien')


def test_tc393_seller_dang_nhap_khong_co_quyen_quan_tri(client, login, chk, actual):
    """S1→S3: Seller → đúng quyền Seller, không có quyền quản trị."""
    d = login('seller1', '123456')
    chk.status(d, True)
    p = client.get('/api/phien')
    chk.status(p, True)
    role = (p.get_json() or {}).get('data', {}).get('ten_vai_tro')
    products = client.get('/api/seller/san-pham')
    admin_area = client.get('/api/quan-ly')
    category_write = client.post('/api/categories',
                                 json={'name': 'cn01_seller_' + uuid.uuid4().hex[:6]})
    actual(f'role={role}; seller san-pham HTTP={products.status_code}; '
           f'quan-ly HTTP={admin_area.status_code}; categories POST HTTP={category_write.status_code}')
    assert role == 'Seller'
    chk.http(products, 200)
    chk.http(admin_area, 403)
    chk.http(category_write, 403)
    actual('5 tab Seller va viec an menu quan tri can kiem tra them tren UI')


def test_tc394_quan_ly_dang_nhap_thay_users_va_duyet(client, login, chk, actual):
    """S1→S4: Quản lý thấy users/duyệt seller/danh mục, không thấy tài khoản QL."""
    d = login('quanly1', '123456')
    chk.status(d, True)
    p = client.get('/api/phien')
    role = (p.get_json() or {}).get('data', {}).get('ten_vai_tro')
    users = client.get('/api/users')
    requests_ = client.get('/api/seller-requests')
    categories = client.get('/api/categories')
    quanly = client.get('/api/quan-ly')
    actual(f'role={role}; users={users.status_code}; seller-requests={requests_.status_code}; '
           f'categories={categories.status_code}; /api/quan-ly={quanly.status_code}')
    assert role == 'Quản lý'
    chk.http(users, 200)
    chk.http(requests_, 200)
    chk.http(categories, 200)
    chk.http(quanly, 403)
    actual('menu Quan ly (users, duyet seller, danh muc) can doi chieu them tren UI')


def test_tc395_admin_dang_nhap_thay_quan_ly_va_users(client, login, chk, actual):
    """S1→S5: Admin thấy quản lý tài khoản QL + users, không thấy duyệt seller/danh mục."""
    d = login('admin', '123456')
    chk.status(d, True)
    p = client.get('/api/phien')
    role = (p.get_json() or {}).get('data', {}).get('ten_vai_tro')
    quanly = client.get('/api/quan-ly')
    users = client.get('/api/users')
    requests_ = client.get('/api/seller-requests')
    categories_write = client.post('/api/categories',
                                   json={'name': 'cn01_admin_' + uuid.uuid4().hex[:6]})
    duyet = client.post('/api/duyet-seller/1')
    actual(f'role={role}; /api/quan-ly={quanly.status_code}; users={users.status_code}; '
           f'seller-requests={requests_.status_code}; POST categories={categories_write.status_code}; '
           f'POST duyet-seller={duyet.status_code}')
    assert role == 'Admin'
    chk.http(quanly, 200)
    chk.http(users, 200)
    chk.http(requests_, 403)
    chk.http(categories_write, 403)
    chk.http(duyet, 403)
    actual('danh sach menu Admin can doi chieu them tren UI')


def test_tc396_customer_dang_xuat_ve_khach(client, login, chk, actual):
    """S2→S1: Customer đăng xuất → API bảo vệ trả 403, trang chủ vẫn 200."""
    d = login('khach1', '123456')
    chk.status(d, True)
    out = client.post('/api/dang-xuat')
    chk.status(out, True)
    p = client.get('/api/phien')
    chk.status(p, False)
    protected = client.get('/api/gio-hang/6')
    home = client.get('/')
    chk.http(protected, 403)
    chk.http(home, 200)
    actual(f'phien sau dang xuat={p.get_json()}; gio-hang HTTP={protected.status_code}; '
           'menu ve khach can kiem tra them tren UI')


def test_tc397_seller_bi_khoa_khi_dang_mo_trang(client, login, chk, actual):
    """S3→S1: Seller bị khóa lúc đang có phiên → API trả 403 + thông báo khóa."""
    seller, uid = _create_temp_seller()
    pre = seller.get('/api/phien')
    pre_role = (pre.get_json() or {}).get('data', {}).get('ten_vai_tro')
    actual(f'Seller uid={uid}; role truoc khoa={pre_role}; phien={pre.get_json()}')
    assert pre_role == 'Seller'
    admin = _fresh_client()
    admin.post('/api/dang-nhap', json={'tendangnhap': 'admin', 'mat_khau': '123456'})
    ban = admin.put(f'/api/users/{uid}/status', json={'status': 'banned'})
    actual(f'Admin khoa Seller: HTTP={ban.status_code} {ban.get_json()}')
    assert ban.get_json().get('status') is True
    try:
        r = seller.get('/api/thong-bao/cua-toi')
        chk.http(r, 403)
        chk.status(r, False)
        chk.msg(r, BANNED)
        actual('cookie Seller cu bi tu choi; giao dien tu dang xuat can kiem tra them tren UI')
    finally:
        admin.put(f'/api/users/{uid}/status', json={'status': 'active'})


def test_tc398_admin_tai_lai_trang_van_dung_mau_admin(client, login, chk, actual):
    """S5: Admin reload → /api/phien vẫn trả đúng Admin."""
    d = login('admin', '123456')
    chk.status(d, True)
    home = client.get('/')
    chk.http(home, 200)
    p = client.get('/api/phien')
    chk.http(p, 200)
    chk.status(p, True)
    info = (p.get_json() or {}).get('data') or {}
    actual(f'sau reload: role={info.get("ten_vai_tro")}; ma_user={info.get("ma_user")}; '
           'khong nhap nhay menu can kiem tra them tren UI')
    assert info.get('ten_vai_tro') == 'Admin' and info.get('ma_user') == 1


def test_tc399_endpoint_da_god_tra_404(client, chk, actual):
    """Các endpoint đã gỡ → 404 và không còn được gọi trong mã nguồn JS."""
    removed = ['/api/don-hang/tat-ca', '/api/roles', '/api/cap-quyen-ngoai-le']
    for path in removed:
        for method in ('get', 'post'):
            r = getattr(client, method)(path)
            chk.http(r, 404, f'{method.upper()} {path}: ')
            actual(f'{method.upper()} {path}: HTTP={r.status_code}')
    files = list((ROOT / 'static').rglob('*.js')) + list((ROOT / 'templates').rglob('*.html'))
    actual(f'quet {len(files)} file JS/HTML tim tham chieu endpoint da go')
    found = []
    for f in files:
        try:
            text = f.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue
        for path in removed:
            if path in text:
                found.append((str(f.relative_to(ROOT)), path))
    actual(f'ex JS con goi endpoint da go: {found}')
    assert not found


def test_tc400_phien_loi_mang_van_tai_trang_khach(client, chk, actual):
    """Lỗi mạng /api/phien → mô phỏng bằng trạng thái chưa đăng nhập."""
    client.post('/api/dang-xuat')
    p = client.get('/api/phien')
    chk.http(p, 200)
    chk.status(p, False)
    chk.msg(p, 'Bạn chưa đăng nhập!')
    home = client.get('/')
    chk.http(home, 200)
    actual(f'/api/phien={p.get_json()}; GET / HTTP={home.status_code}; '
           'khong mo phong duoc that bai mang bang Flask test_client — '
           'can kiem tra them tren UI/offline')
    assert '<html' in home.get_data(as_text=True).lower()
