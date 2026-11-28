# -*- coding: utf-8 -*-
"""Tim chuoi trong toan bo XML cua docx va trong Excel."""
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from openpyxl import load_workbook

DOC = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v9.docx')
XLS = Path(r'auto_report_tests\ket_qua_auto.xlsx')
NEED = ['Pa****ss', 'Trang 1 / 1', 'Trang 1/1', '1 / 1', 'Sửa so với bản trước',
        'Bản trước', 'KỲ VỌNG BÁO CÁO', 'Kỳ vọng gốc', 'Chưa thực thi']

with ZipFile(DOC) as z:
    for name in z.namelist():
        if not name.endswith('.xml'):
            continue
        txt = z.read(name).decode('utf-8', errors='ignore')
        for k in NEED:
            if k in txt:
                idx = txt.find(k)
                print(f'XML {name} [{k}]: ...{txt[max(0,idx-160):idx+len(k)+160]}...')

print('\n=== EXCEL ===')
ws = load_workbook(XLS, read_only=True)['Ket qua']
for row in ws.iter_rows(values_only=True):
    for v in row:
        s = str(v or '')
        for k in NEED:
            if k in s:
                print(f'[{k}] {row[0]}: {s[:300]}')

print('\n=== FULL DRAFT PARAGRAPHS ===')
doc = Document(str(DOC))
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if ('Sửa so với bản trước' in t or 'Bản trước' in t or 'Pa****ss' in t
            or 'Trang 1 / 1' in t):
        print(f'\nP{i:04d}: {t}')
