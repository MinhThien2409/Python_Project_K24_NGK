# -*- coding: utf-8 -*-
"""CN-21 — Tự hủy đơn & hạ tầng DB (DA).

Luồng tự hủy chạy bằng thread chỉ khi chạy ``python app.py`` (xem
``if __name__ == '__main__'``), nên trong test_client gọi trực tiếp BUS
``huy_don_bank_het_han`` / ``huy_don_do_khoa_seller`` để có kết quả xác định.
"""
import uuid

import pytest

import app as app_module
from back_end.BUS.DonHangBus import DonHangBus
from back_end.DAO.DonHangDao import DonHangDao
from back_end.DBconnection import DBconnection
from test_cn15_gio_hang import _conn, _lay_gia_ton, tao_sp  # noqa: F401
from test_cn17_don_hang import tao_don  # noqa: F401


def _dat_created_at_sql(oid, bieu_thuc):
    """Dời CreatedAt bằng chính NOW() của MySQL để khớp đồng hồ với job."""
    conn = _conn()
    cur = conn.cursor()
    try:
        cur.execute(f'UPDATE Orders SET CreatedAt = {bieu_thuc} WHERE OrderId=%s',
                    (oid,))
        conn.commit()
    finally:
        cur.close()
        conn.close()


def _trang_thai(oid):
    conn = _conn()
    cur = conn.cursor()
    try:
        cur.execute('SELECT Status FROM Orders WHERE OrderId=%s', (oid,))
        row = cur.fetchone()
        return str(row[0]) if row else None
    finally:
        cur.close()
        conn.close()


def _thong_bao(client, login, username='khach1'):
    login(username)
    r = client.get('/api/thong-bao/cua-toi')
    return r.get_json().get('data') or []


def _chay_job_het_han(phut=30):
    """Gọi trực tiếp BUS thay vì thread nền (không chạy dưới test_client)."""
    return DonHangBus().huy_don_bank_het_han(phut)


def _don_bank_pending(client, login, tao_don, bieu_thuc):
    d = tao_don(status='Pending', payment='Bank')
    _dat_created_at_sql(d['oid'], bieu_thuc)
    return d


def test_tc125_dung_30_phut_tu_huy(client, login, chk, actual, tao_don):
    # SQL dùng so sánh nghiêm ngặt `CreatedAt < NOW() - 30 phút` và cột DATETIME
    # chỉ giữ độ chính xác tới giây → đặt 30:01 để chắc chắn vượt biên "đúng 30:00".
    d = _don_bank_pending(client, login, tao_don,
                          'DATE_SUB(NOW(), INTERVAL 1801 SECOND)')
    ton_truoc = _lay_gia_ton(d['pid'])[0]
    actual(f'trước: status={_trang_thai(d["oid"])}; ton={ton_truoc}; BEFORE_JOB; '
           'tuổi 30:01 (biên đúng 30:00 + 1s do so sánh "<" và DATETIME giây)')
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}')
    assert d['oid'] in [int(x['order_id']) for x in ket_qua], 'đơn đúng 30 phút phải bị hủy'
    assert _trang_thai(d['oid']) == 'Cancelled'
    assert _lay_gia_ton(d['pid'])[0] == ton_truoc + 1, 'phải hoàn tồn kho'
    ds = _thong_bao(client, login)
    actual(f'thong bao (moi nhat truoc)={ds}')
    tb = [x for x in ds if f'#{d["oid"]}' in str(x.get('NoiDung') or '')]
    assert tb, 'phải có thông báo tự hủy'
    assert 'đã tự động hủy vì quá 30 phút chưa thanh toán chuyển khoản.' in \
        str(tb[0].get('NoiDung') or '')


def test_tc126_29_phut_59_giay_khong_huy(client, login, chk, actual, tao_don):
    d = _don_bank_pending(client, login, tao_don,
                          'DATE_SUB(NOW(), INTERVAL 1799 SECOND)')
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}; status đơn={_trang_thai(d["oid"])}')
    assert d['oid'] not in [int(x['order_id']) for x in ket_qua]
    assert _trang_thai(d['oid']) == 'Pending'


def test_tc127_31_phut_tu_huy(client, login, chk, actual, tao_don):
    d = _don_bank_pending(client, login, tao_don,
                          'DATE_SUB(NOW(), INTERVAL 31 MINUTE)')
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}; status={_trang_thai(d["oid"])}')
    assert d['oid'] in [int(x['order_id']) for x in ket_qua]
    assert _trang_thai(d['oid']) == 'Cancelled'


def test_tc128_120_phut_tu_huy(client, login, chk, actual, tao_don):
    d = _don_bank_pending(client, login, tao_don,
                          'DATE_SUB(NOW(), INTERVAL 120 MINUTE)')
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}; status={_trang_thai(d["oid"])}')
    assert d['oid'] in [int(x['order_id']) for x in ket_qua]
    assert _trang_thai(d['oid']) == 'Cancelled'


def test_tc129_vua_tao_khong_huy(client, login, chk, actual, tao_don):
    d = _don_bank_pending(client, login, tao_don, 'NOW()')
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}; status={_trang_thai(d["oid"])}')
    assert d['oid'] not in [int(x['order_id']) for x in ket_qua]
    assert _trang_thai(d['oid']) == 'Pending'


def test_tc130_tao_trong_tuong_lai_khong_huy(client, login, chk, actual, tao_don):
    d = _don_bank_pending(client, login, tao_don,
                          'DATE_ADD(NOW(), INTERVAL 1 MINUTE)')
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}; status={_trang_thai(d["oid"])}')
    assert d['oid'] not in [int(x['order_id']) for x in ket_qua]
    assert _trang_thai(d['oid']) == 'Pending'


def test_tc131_cod_pending_31_phut_khong_huy(client, login, chk, actual, tao_don):
    d = tao_don(status='Pending', payment='COD')
    _dat_created_at_sql(d['oid'], 'DATE_SUB(NOW(), INTERVAL 31 MINUTE)')
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}; status={_trang_thai(d["oid"])}')
    assert d['oid'] not in [int(x['order_id']) for x in ket_qua]
    assert _trang_thai(d['oid']) == 'Pending'


def test_tc132_bank_paid_31_phut_khong_huy(client, login, chk, actual, tao_don):
    d = tao_don(status='Paid', payment='Bank')
    _dat_created_at_sql(d['oid'], 'DATE_SUB(NOW(), INTERVAL 31 MINUTE)')
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}; status={_trang_thai(d["oid"])}')
    assert d['oid'] not in [int(x['order_id']) for x in ket_qua]
    assert _trang_thai(d['oid']) == 'Paid'


def test_tc133_bank_shipping_120_phut_khong_huy(client, login, chk, actual, tao_don):
    d = tao_don(status='Shipping', payment='Bank')
    _dat_created_at_sql(d['oid'], 'DATE_SUB(NOW(), INTERVAL 120 MINUTE)')
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}; status={_trang_thai(d["oid"])}')
    assert d['oid'] not in [int(x['order_id']) for x in ket_qua]
    assert _trang_thai(d['oid']) == 'Shipping'


def test_tc134_khoa_seller_huy_4_trang_thai(client, login, chk, actual, tao_don):
    cu = [
        tao_don(status='Pending', payment='COD'),
        tao_don(status='Paid', payment='Bank'),
        tao_don(status='Confirmed', payment='COD'),
        tao_don(status='Shipping', payment='COD'),
    ]
    ton_truoc = {d['oid']: _lay_gia_ton(d['pid'])[0] for d in cu}
    actual(f'trước: {[(d["oid"], _trang_thai(d["oid"]), ton_truoc[d["oid"]]) for d in cu]}')
    ket_qua = DonHangBus().huy_don_do_khoa_seller(4)
    actual(f'job khóa shop trả={ket_qua}')
    cac_oid = {int(x['order_id']) for x in ket_qua}
    assert {d['oid'] for d in cu} <= cac_oid, 'cả 4 đơn Pending/Paid/Confirmed/Shipping phải bị hủy'
    for d in cu:
        assert _trang_thai(d['oid']) == 'Cancelled'
        assert _lay_gia_ton(d['pid'])[0] == ton_truoc[d['oid']] + 1, 'phải hoàn tồn kho'
    ds = _thong_bao(client, login)  # mới nhất trước, tối đa 20 dòng
    actual(f'thong bao (moi nhat truoc)={ds}')
    for d in cu:
        # Mỗi OrderId là mới (uuid), nên tìm trong toàn bộ danh sách là an toàn.
        tb = [x for x in ds if f'#{d["oid"]}' in str(x.get('NoiDung') or '')]
        assert tb, f'phải có thông báo cho đơn #{d["oid"]}'
        assert 'đã được hủy vì gian hàng' in str(tb[0].get('NoiDung') or '')
    actual('Gọi trực tiếp BUS huy_don_do_khoa_seller(4) — cùng hàm mà UserBus gọi '
           'khi Quản lý khóa Seller; không khóa seed seller để tránh ảnh hưởng test khác.')


def test_tc135_khong_co_don_qua_han(client, login, chk, actual):
    # phut=0 → mọi CreatedAt đều >= NOW(), đảm bảo nhánh "không có đơn quá hạn".
    ket_qua = _chay_job_het_han(0)
    actual(f'job phut=0 trả={ket_qua}')
    assert ket_qua == []


def test_tc136_loi_thong_bao_van_huy_don(client, login, chk, actual, tao_don,
                                          monkeypatch):
    d = _don_bank_pending(client, login, tao_don,
                          'DATE_SUB(NOW(), INTERVAL 31 MINUTE)')

    def _loi(*args, **kwargs):
        raise RuntimeError('bang thong bao loi')

    monkeypatch.setattr(DonHangDao, 'tao_thong_bao', _loi)
    ket_qua = _chay_job_het_han()
    actual(f'job trả={ket_qua}; status={_trang_thai(d["oid"])}')
    assert d['oid'] in [int(x['order_id']) for x in ket_qua]
    assert _trang_thai(d['oid']) == 'Cancelled'


def test_tc137_thread_bat_exception_va_tiep_tuc(client, login, chk, actual,
                                                monkeypatch):
    class _DungLoop(BaseException):
        pass

    so_lan = []

    def _gia_mao():
        so_lan.append(1)
        if len(so_lan) == 1:
            raise RuntimeError('loi o vong lap dau')

    def _sleep(_giay):
        if len(so_lan) >= 2:
            raise _DungLoop()

    monkeypatch.setattr(app_module.don_hang_bus, 'huy_don_bank_het_han', _gia_mao)
    monkeypatch.setattr(app_module.time, 'sleep', _sleep)
    with pytest.raises(_DungLoop):
        app_module._vong_lap_huy_don_het_han()
    actual(f'số lần gọi job={len(so_lan)} (lần 1 ném lỗi, lần 2 vẫn chạy)')
    assert len(so_lan) == 2


def test_tc138_dau_hoi_duoc_doi_thanh_phan_tram(client, login, chk, actual):
    actual('Không có DBconnection.execute tĩnh; phép đổi "?" → "%s" nằm ở '
           'MySQLCursor._dan_hoi/execute (lớp bọc cursor mà mọi DAO dùng).')
    conn = DBconnection().get_connection()
    assert conn is not None
    cur = conn.cursor()
    try:
        sql = 'SELECT ? AS a, ? AS b'
        actual(f'sql gốc={sql}; sau đổi={cur._dan_hoi(sql)}')
        assert cur._dan_hoi(sql) == 'SELECT %s AS a, %s AS b'
        cur.execute(sql, (11, 22))
        row = cur.fetchone()
        actual(f'row={row.as_dict()}; tuple=({row[0]}, {row[1]})')
        assert row['a'] == 11 and row['b'] == 22
        assert row[0] == 11 and row[1] == 22
    finally:
        cur.close()
        conn.close()


def test_tc139_sql_sai_rollback_va_giai_phong_connection(client, login, chk,
                                                         actual):
    actual('Không có DBconnection.execute tĩnh trả lỗi; MySQLCursor.execute ném '
           'ngoại lệ, test gọi rollback()/close() rồi mở connection mới để kiểm tra '
           'không treo.')
    conn = DBconnection().get_connection()
    assert conn is not None
    cur = conn.cursor()
    loi = None
    try:
        cur.execute('SELECT FROM WHERE ???', ())
    except Exception as exc:
        loi = exc
    actual(f'loi={type(loi).__name__}: {loi}')
    assert loi is not None
    conn.rollback()
    cur.close()
    conn.close()
    conn2 = DBconnection().get_connection()
    assert conn2 is not None, 'connection cũ đã được giải phóng, phải mở được connection mới'
    cur2 = conn2.cursor()
    try:
        cur2.execute('SELECT 1 AS ok')
        assert int(cur2.fetchone()['ok']) == 1
    finally:
        cur2.close()
        conn2.close()


def test_tc140_fetchone_fetchall_lastrowid(client, login, chk, actual):
    conn = DBconnection().get_connection()
    assert conn is not None
    cur = conn.cursor()
    noi_dung = 'tc140_' + uuid.uuid4().hex[:10]
    new_id = None
    try:
        cur.execute(
            'INSERT INTO Notifications (UserId, NoiDung, OrderId, DaDoc) '
            'VALUES (%s, %s, NULL, 0)', (6, noi_dung))
        conn.commit()
        new_id = int(cur.lastrowid)
        actual(f'lastrowid={new_id}')
        assert new_id > 0
        cur.execute('SELECT ThongBaoId, UserId, NoiDung FROM Notifications '
                    'WHERE ThongBaoId=?', (new_id,))
        row = cur.fetchone()
        actual(f'fetchone as_dict={row.as_dict()}; tuple=({row[0]}, {row[1]}, {row[2]})')
        assert row['ThongBaoId'] == new_id
        assert row['NoiDung'] == noi_dung
        assert row[0] == new_id and len(row) == 3
        cur.execute('SELECT ThongBaoId FROM Notifications WHERE ThongBaoId=?',
                    (new_id,))
        rows = cur.fetchall()
        actual(f'fetchall={[tuple(r) for r in rows]}')
        assert len(rows) == 1 and int(rows[0][0]) == new_id
    finally:
        if new_id:
            cur.execute('DELETE FROM Notifications WHERE ThongBaoId=?', (new_id,))
            conn.commit()
        cur.close()
        conn.close()
