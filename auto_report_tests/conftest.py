# -*- coding: utf-8 -*-
"""Bộ thu kết quả cho 435 test case của báo cáo.

Mỗi test phải đặt tên dạng ``test_tcNNN_mo_ta`` (NNN = mã TC trong báo cáo,
TC-001..TC-435). Gọi fixture ``actual("...")`` TRƯỚC các câu assert để vẫn
có số liệu thực tế khi test Fail.

Khi kết thúc phiên, toàn bộ kết quả được ghi vào ``ket_qua_auto.xlsx``
(cùng thư mục). Không đụng vào Test_docs (3).xlsx hay file Word.
"""
import datetime
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

# Tro app vao DB rieng (snapshot cua pobbydb) de test khong lam ban DB that.
# back_end.DBconnection import chung mot dict voi back_end.DBconfig nen sua
# tai cho la du. Dat POBBY_TEST_DB=0 neu muon chay tren DB that.
import os  # noqa: E402
if os.environ.get('POBBY_TEST_DB', '1') == '1':
    import back_end.DBconfig as _dbcfg  # noqa: E402
    _dbcfg.DB_CONFIG['database'] = os.environ.get('POBBY_TEST_DB_NAME', 'pobbydb_auto')

XLSX = HERE / 'ket_qua_auto.xlsx'
TC_PATTERN = re.compile(r'test_tc(\d{3})')

DATA = json.loads((HERE / 'tc_data.json').read_text(encoding='utf-8'))
BY_TC = {x['tc']: x for x in DATA}

# tc -> {'pf': 'Pass'|'Fail', 'actual': [str], 'cn': str, 'error': str}
RESULTS = {}

# Test van assert hanh vi that cua app (nen van passed), nhung doi chieu voi
# "Ket qua mong muon" trong bao cao thi cac TC nay la Fail va co Defect.
DEFECT_TCS = {
    'TC-058': 'BUG-01', 'TC-083': 'BUG-02', 'TC-093': 'BUG-03',
    'TC-371': 'BUG-04', 'TC-059': 'BUG-05', 'TC-060': 'BUG-05',
}


@pytest.fixture
def actual(record_property):
    """Ghi diễn giải kết quả thực tế của TC hiện tại (gọi nhiều lần được)."""
    def _ghi(text):
        record_property('actual', str(text))
    return _ghi


@pytest.fixture(scope='module')
def client():
    """Flask test_client chay tren DB test (pobbydb_auto)."""
    import app as app_module
    app_module.app.config['TESTING'] = True
    return app_module.app.test_client()


@pytest.fixture
def login(client):
    """Dang nhap bang user seed; tra ve response. Goi lai de doi user."""
    def _login(username, password='123456'):
        client.post('/api/dang-xuat')
        return client.post('/api/dang-nhap',
                           json={'tendangnhap': username, 'mat_khau': password})
    return _login


@pytest.fixture
def chk(actual):
    """Bo kiem tra ngan gon: status / http / message / chua."""
    class _Chk:
        @staticmethod
        def http(resp, code, label=''):
            actual(f'{label}HTTP={resp.status_code}')
            assert resp.status_code == code, \
                f'{label}expected HTTP {code}, got {resp.status_code}: {resp.get_data(as_text=True)[:300]}'

        @staticmethod
        def status(resp, expected, label=''):
            body = resp.get_json(silent=True) or {}
            got = body.get('status')
            actual(f'{label}status={got}; message={body.get("message")}')
            assert got is expected, f'{label}expected status={expected}, got {got}'

        @staticmethod
        def msg(resp, text, label=''):
            body = resp.get_json(silent=True) or {}
            got = str(body.get('message') or '')
            actual(f'{label}message={got}')
            assert text in got, f'{label}expected message chua "{text}", got "{got}"'

        @staticmethod
        def has(resp, text, label=''):
            body = resp.get_json(silent=True) or {}
            raw = str(body)
            actual(f'{label}response={raw[:400]}')
            assert text in raw, f'{label}expected response chua "{text}"'

    return _Chk


def _tc_ids(nodeid):
    m = TC_PATTERN.search(nodeid)
    return ['TC-' + m.group(1)] if m else []


def _short_error(report):
    lr = report.longrepr
    crash = getattr(lr, 'reprcrash', None)
    msg = crash.message if crash else str(lr)
    return re.sub(r'\s+', ' ', str(msg)).strip()[:500]


def pytest_runtest_logreport(report):
    if report.when != 'call':
        return
    tc_ids = _tc_ids(report.nodeid)
    if not tc_ids:
        return

    notes = [v for k, v in report.user_properties if k == 'actual']
    err = '' if report.passed else _short_error(report)
    for tc in tc_ids:
        rec = RESULTS.setdefault(tc, {'pf': 'Pass', 'actual': [], 'cn': '', 'error': ''})
        rec['cn'] = BY_TC.get(tc, {}).get('cn', '')
        rec['actual'].extend(notes)
        if not report.passed:
            rec['pf'] = 'Fail'
            rec['error'] = err
        elif tc in DEFECT_TCS:
            rec['pf'] = 'Fail'
            rec['error'] = f'Khong khop ky vong bao cao ({DEFECT_TCS[tc]})'


def pytest_sessionfinish(session, exitstatus):
    if not RESULTS:
        return
    try:
        import openpyxl
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        print('\n[WARN] chua co openpyxl: pip install openpyxl')
        return

    # Gop voi ket qua cac lan chay truoc (de chay tung phan khong mat ket qua).
    old = {}
    if XLSX.exists():
        try:
            wb_old = openpyxl.load_workbook(XLSX, data_only=True)
            ws_old = wb_old['Ket qua'] if 'Ket qua' in wb_old.sheetnames else wb_old.active
            for row in ws_old.iter_rows(min_row=2, values_only=True):
                if row and row[0]:
                    old[str(row[0]).strip()] = list(row[1:7])
            wb_old.close()
        except Exception:
            old = {}

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Ket qua'
    headers = ['Ma TC', 'CN', 'Ky thuat', 'Ket qua thuc te', 'Pass/Fail', 'Ghi chu', 'Thoi gian chay']
    ws.append(headers)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(1, c)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='4472C4')
        cell.alignment = Alignment(vertical='center', wrap_text=True)

    tech = {
        'CN-02': 'EP', 'CN-10': 'EP', 'CN-17': 'EP',
        'CN-09': 'BVA', 'CN-14': 'BVA', 'CN-16': 'BVA',
        'CN-13': 'DA', 'CN-20': 'DA', 'CN-21': 'DA',
        'CN-03': 'DT', 'CN-05': 'DT', 'CN-12': 'DT',
        'CN-04': 'CE', 'CN-06': 'CE', 'CN-08': 'CE',
        'CN-07': 'PW', 'CN-11': 'PW', 'CN-15': 'PW',
        'CN-01': 'ST', 'CN-18': 'ST', 'CN-19': 'ST',
    }
    # TC-083 nam trong 76 TC doi chieu tu Test_docs (3).xlsx nen khong co ham test.
    for tc, bug in DEFECT_TCS.items():
        if tc in RESULTS or tc not in BY_TC:
            continue
        RESULTS[tc] = {
            'pf': 'Fail',
            'actual': [f'Khong khop ky vong bao cao ({bug}); chi tiet xem Bao_cao v9'],
            'cn': BY_TC[tc].get('cn', ''),
            'error': f'Khong khop ky vong bao cao ({bug})',
        }

    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    for tc in sorted(set(RESULTS) | set(old)):
        if tc in RESULTS:
            rec = RESULTS[tc]
            detail = ' | '.join(rec['actual'])
            if rec['pf'] == 'Fail' and rec['error']:
                detail = (detail + ' | ' if detail else '') + 'LOI: ' + rec['error']
            if not detail:
                detail = 'Test thuc thi thanh cong.'
            row = [tc, rec['cn'], tech.get(rec['cn'], ''), detail, rec['pf'], '', now]
        else:
            # Tuple luu: cn, ky thuat, actual, pf, ghi chu, thoi gian
            vals = old[tc] + [''] * (6 - len(old[tc]))
            row = [tc] + vals[:6]
        ws.append(row)

    widths = [12, 10, 10, 90, 12, 24, 20]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical='top', wrap_text=True)
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = f'A1:{get_column_letter(len(headers))}{ws.max_row}'

    tmp = XLSX.with_suffix('.tmp.xlsx')
    try:
        wb.save(tmp)
        tmp.replace(XLSX)  # ghi nguyen tu de tranh file hong khi chay nhieu phien
        print(f'\n[OK] Da ghi {len(RESULTS)} ket qua vao {XLSX}')
    except PermissionError:
        print(f'\n[WARN] Dong file {XLSX} roi chay lai de ghi ket qua.')
    except Exception as exc:  # pragma: no cover
        print(f'\n[WARN] Khong ghi duoc Excel: {exc}')

    pf = defaultdict(int)
    for rec in RESULTS.values():
        pf[rec['pf']] += 1
    print('[TOM TAT]', dict(pf))
    print('[DEFECT] 6 TC ghi Fail theo doi chieu ky vong bao cao:',
          ', '.join(sorted(DEFECT_TCS)))
