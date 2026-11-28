# -*- coding: utf-8 -*-
"""Kiểm tra độ phủ: 435 TC báo cáo vs test đã viết vs kết quả Excel."""
import json
import re
from collections import Counter
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / 'tc_data.json').read_text(encoding='utf-8'))
missing = {x['tc'] for x in data if not x['co_ket_qua_excel']}

found = {}
for f in sorted(HERE.glob('test_cn*.py')):
    txt = f.read_text(encoding='utf-8')
    ids = set(re.findall(r'def\s+test_tc(\d{3})', txt))
    for n in ids:
        found.setdefault('TC-' + n, []).append(f.name)

print('TC can viet test:', len(missing))
print('TC co test       :', len(missing & set(found)))
print('TC THIEU test    :', len(missing - set(found)))
for tc in sorted(missing - set(found)):
    print('  THIEU', tc)
dup = {tc: v for tc, v in found.items() if len(v) > 1}
if dup:
    print('TC trung ten test:', len(dup))
    for tc, files in sorted(dup.items()):
        print(' ', tc, files)

xlsx = HERE / 'ket_qua_auto.xlsx'
if xlsx.exists():
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    ws = wb['Ket qua']
    pf = Counter()
    rows = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r or not r[0]:
            continue
        rows[str(r[0]).strip()] = r[4]
        pf[str(r[4] or '').strip()] += 1
    print('\nExcel ket qua:', dict(pf), '| tong', len(rows))
    print('TC chua co ket qua:', len(missing - set(rows)))
else:
    print('\nChua co ket_qua_auto.xlsx')
