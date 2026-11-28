# -*- coding: utf-8 -*-
"""CN-04 — Hồ sơ cá nhân / đổi mật khẩu (CE). 20 TC chưa có kết quả Excel."""
import uuid

from back_end.DBconnection import DBconnection

TEN_RONG = 'Tên người dùng không được để trống!'
SDT_SAI = 'Số điện thoại không hợp lệ!'
QUA_DAI = 'Thông tin quá dài, vui lòng rút gọn!'
MK_CU_RONG = 'Vui lòng nhập mật khẩu cũ!'
MK_MOI_NGAN = 'Mật khẩu mới phải có ít nhất 6 ký tự!'
MK_CU_SAI = 'Mật khẩu cũ không chính xác!'
KHAC_TAI_KHOAN = 'Không thể thao tác trên tài khoản khác!'
DU_LIEU_SAI = 'Dữ liệu gửi lên không hợp lệ!'


def _new_user(client, login):
    """Tạo user riêng cho mỗi TC để không làm đổi hồ sơ/mật khẩu user seed."""
    username = 'cn04_' + uuid.uuid4().hex[:10]
    r = client.post('/api/dang-ky', json={
        'ten_user': 'User CN04',
        'dia_chi': 'Hà Nội',
        'sdt': '0901234567',
        'tendangnhap': username,
        'mat_khau': 'abc123',
    })
    assert r.status_code == 200 and r.get_json().get('status') is True, \
        f'Không tạo được user phụ trợ: {r.get_data(as_text=True)[:300]}'
    d = login(username, 'abc123')
    assert d.get_json() and d.get_json().get('status') is True
    return username, d.get_json()['data']['ma_user']


def _profile(client, **over):
    payload = {'ten_user': 'User CN04', 'dia_chi': 'Hà Nội',
               'sdt': '0901234567', 'cmnd': '123456789012'}
    payload.update(over)
    return client.post('/api/cap-nhat-profile', json=payload)


def _doi_mk(client, uid, cu='abc123', moi='newpass1', body_uid=None):
    payload = {'ma_user': uid if body_uid is None else body_uid,
               'mat_khau_cu': cu, 'mat_khau_moi': moi}
    return client.post('/api/doi-mat-khau', json=payload)


def _db_user(uid):
    """Đọc trực tiếp các cột hồ sơ để đối chiếu dữ liệu đã lưu."""
    conn = DBconnection.get_connection()
    cur = conn.cursor()
    try:
        cur.execute('SELECT UserId, FullName, Address, Phone, NationalId '
                    'FROM Users WHERE UserId=?', (uid,))
        row = cur.fetchone()
        return tuple(row) if row else None
    finally:
        cur.close()
        conn.close()


def test_tc187_ten_user_rong(client, login, chk, actual):
    """E1: ten_user = '' → từ chối với thông báo tên rỗng."""
    _, uid = _new_user(client, login)
    r = _profile(client, ten_user='')
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, TEN_RONG)
    actual(f'uid={uid}; khong cap nhat: {r.get_json()}')


def test_tc188_ten_user_toan_khoang_trang(client, login, chk, actual):
    """E1: ten_user = ' ' → trim thành rỗng, cùng thông báo."""
    _, uid = _new_user(client, login)
    r = _profile(client, ten_user='   ')
    chk.status(r, False)
    chk.msg(r, TEN_RONG)
    actual(f'uid={uid}; {r.get_json()}')


def test_tc189_sdt_9_so(client, login, chk, actual):
    """E2: sdt 9 số → thông báo SĐT không hợp lệ."""
    _, uid = _new_user(client, login)
    r = _profile(client, sdt='090123456')
    chk.status(r, False)
    chk.msg(r, SDT_SAI)
    actual(f'uid={uid}; {r.get_json()}')


def test_tc190_sdt_co_chu(client, login, chk, actual):
    """E2: sdt = 090abc1234 → thông báo SĐT không hợp lệ."""
    _, uid = _new_user(client, login)
    r = _profile(client, sdt='090abc1234')
    chk.status(r, False)
    chk.msg(r, SDT_SAI)
    actual(f'uid={uid}; {r.get_json()}')


def test_tc191_ten_user_101_ky_tu(client, login, chk, actual):
    """E3: ten_user dài 101 ký tự → thông báo quá dài."""
    _, uid = _new_user(client, login)
    r = _profile(client, ten_user='A' * 101)
    chk.status(r, False)
    chk.msg(r, QUA_DAI)
    actual(f'uid={uid}; do dai ten=101; {r.get_json()}')


def test_tc192_dia_chi_256_ky_tu(client, login, chk, actual):
    """E3: dia_chi dài 256 ký tự → thông báo quá dài."""
    _, uid = _new_user(client, login)
    r = _profile(client, dia_chi='Đ' * 256)
    chk.status(r, False)
    chk.msg(r, QUA_DAI)
    actual(f'uid={uid}; do dai dia chi=256; {r.get_json()}')


def test_tc193_cmnd_21_ky_tu(client, login, chk, actual):
    """E3: cmnd dài 21 ký tự → thông báo quá dài."""
    _, uid = _new_user(client, login)
    r = _profile(client, cmnd='1' * 21)
    chk.status(r, False)
    chk.msg(r, QUA_DAI)
    actual(f'uid={uid}; do dai cmnd=21; {r.get_json()}')


def test_tc194_cap_nhat_hop_le_duoc_trim(client, login, chk, actual):
    """E9: lưu thành công, các giá trị được trim và đọc lại đúng."""
    _, uid = _new_user(client, login)
    r = _profile(client, ten_user='  Nguyễn Văn A  ', dia_chi=' 12 Lê Lợi ',
                 sdt='0123456789', cmnd=' 012345678901 ')
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Cập nhật thông tin thành công!')
    p = client.get('/api/phien')
    info = (p.get_json() or {}).get('data') or {}
    row = _db_user(uid)
    actual(f'phien sau cap nhat: {info}; DB row={row}')
    assert info.get('ten_user') == 'Nguyễn Văn A'
    assert info.get('dia_chi') == '12 Lê Lợi'
    assert info.get('sdt') == '0123456789'
    assert row is not None and row[3] == '0123456789'
    assert row[4] == '012345678901'


def test_tc195_sdt_de_trong_hop_le(client, login, chk, actual):
    """E9: bỏ trống SĐT → hợp lệ, lưu rỗng/NULL."""
    _, uid = _new_user(client, login)
    r = _profile(client, sdt='')
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Cập nhật thông tin thành công!')
    p = client.get('/api/phien')
    info = (p.get_json() or {}).get('data') or {}
    row = _db_user(uid)
    actual(f'sdt trong phien={info.get("sdt")!r}; DB Phone={row[3]!r}')
    assert info.get('sdt') in ('', None)
    assert row[3] in ('', None)


def test_tc196_ten_rong_che_sdt_sai(client, login, chk, actual):
    """E1 che E2: ten_user rỗng + SĐT sai → chỉ báo lỗi tên."""
    _, uid = _new_user(client, login)
    r = _profile(client, ten_user=' ', sdt='090123456')
    chk.status(r, False)
    chk.msg(r, TEN_RONG)
    actual(f'uid={uid}; khong co thong bao SDT: {r.get_json()}')
    assert SDT_SAI not in str(r.get_json())


def test_tc197_sdt_sai_che_ten_qua_dai(client, login, chk, actual):
    """E2 che E3: SĐT sai + tên 101 ký tự → chỉ báo lỗi SĐT."""
    _, uid = _new_user(client, login)
    r = _profile(client, sdt='090123456', ten_user='A' * 101)
    chk.status(r, False)
    chk.msg(r, SDT_SAI)
    actual(f'uid={uid}; khong co thong bao qua dai: {r.get_json()}')
    assert QUA_DAI not in str(r.get_json())


def test_tc198_sdt_21_so_roi_vao_e2(client, login, chk, actual):
    """E2 che E3: regex ^0\\d{9}$ được kiểm tra trước độ dài 20."""
    _, uid = _new_user(client, login)
    r = _profile(client, sdt='090123456789012345678')
    chk.status(r, False)
    chk.msg(r, SDT_SAI)
    actual(f'uid={uid}; SDT 21 so (khong hop le regex) → {r.get_json()}')
    assert QUA_DAI not in str(r.get_json())


def test_tc199_doi_mk_ma_user_nguoi_khac(client, login, chk, actual):
    """P1: ma_user = session + 1 → HTTP 403, không đổi mật khẩu."""
    _, uid = _new_user(client, login)
    r = _doi_mk(client, uid, body_uid=uid + 1)
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, KHAC_TAI_KHOAN)
    actual(f'uid={uid}; ma_user gui={uid + 1}; {r.get_json()}')


def test_tc201_mat_khau_moi_rong(client, login, chk, actual):
    """P3: mat_khau_moi = '' → E6."""
    _, uid = _new_user(client, login)
    r = _doi_mk(client, uid, moi='')
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, MK_MOI_NGAN)
    actual(f'uid={uid}; {r.get_json()}')


def test_tc202_mat_khau_moi_5_ky_tu(client, login, chk, actual):
    """P4: mat_khau_moi = 'abc12' → E6."""
    _, uid = _new_user(client, login)
    r = _doi_mk(client, uid, moi='abc12')
    chk.status(r, False)
    chk.msg(r, MK_MOI_NGAN)
    actual(f'uid={uid}; {r.get_json()}')


def test_tc205_doi_mk_hop_le_roi_dang_nhap_lai(client, login, chk, actual):
    """P7: đổi thành công; đăng nhập MK mới OK, MK cũ thất bại."""
    username, uid = _new_user(client, login)
    moi = 'new' + uuid.uuid4().hex[:8]
    r = _doi_mk(client, uid, cu='abc123', moi=moi)
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Đổi mật khẩu thành công!')
    actual(f'doi MK uid={uid}: {r.get_json()}')
    ok = login(username, moi)
    chk.status(ok, True)
    actual('dang nhap bang MK moi thanh cong')
    fail = login(username, 'abc123')
    chk.status(fail, False)
    chk.msg(fail, 'Tên đăng nhập hoặc mật khẩu không chính xác!')
    actual('dang nhap bang MK cu that bai')


def test_tc206_ma_user_khac_va_mat_khau_cu_rong(client, login, chk, actual):
    """P8: E4 che E5 → HTTP 403 dù mật khẩu cũ để trống."""
    _, uid = _new_user(client, login)
    r = _doi_mk(client, uid, cu='', moi='newpass1', body_uid=uid + 1)
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, KHAC_TAI_KHOAN)
    actual(f'uid={uid}; {r.get_json()}')


def test_tc207_mat_khau_cu_rong_va_moi_ngan(client, login, chk, actual):
    """P9: E5 che E6 → 'Vui lòng nhập mật khẩu cũ!'."""
    _, uid = _new_user(client, login)
    r = _doi_mk(client, uid, cu='', moi='abc12')
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, MK_CU_RONG)
    actual(f'uid={uid}; {r.get_json()}')


def test_tc208_mat_khau_cu_sai_va_trung_moi(client, login, chk, actual):
    """P10: E7 che E8 → 'Mật khẩu cũ không chính xác!'."""
    _, uid = _new_user(client, login)
    r = _doi_mk(client, uid, cu='sai123', moi='sai123')
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, MK_CU_SAI)
    actual(f'uid={uid}; {r.get_json()}')


def test_tc209_body_doi_mk_khong_phai_json(client, login, chk, actual):
    """[Bổ sung] body sai định dạng → HTTP 400, không 500, MK giữ nguyên."""
    username, uid = _new_user(client, login)
    r = client.post('/api/doi-mat-khau', data='khong phai json',
                    content_type='application/json')
    chk.http(r, 400)
    chk.status(r, False)
    chk.msg(r, DU_LIEU_SAI)
    actual(f'uid={uid}: {r.get_data(as_text=True)[:200]}')
    verify = login(username, 'abc123')
    chk.status(verify, True)
    actual('mat khau cu van dung')
