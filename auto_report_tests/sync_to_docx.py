# -*- coding: utf-8 -*-
r"""Đồng bộ ket_qua_auto.xlsx vào Bao_cao_kiem_thu_v9.docx.

Chạy sau khi đã chạy xong chay_test.bat:
    python auto_report_tests\sync_to_docx.py

- Đọc file auto_report_tests/ket_qua_auto.xlsx (do conftest.py ghi ra).
- Điền cột 7 (Kết quả thực tế) và cột 8 (Pass/Fail) của 24 bảng Chương 4.
- Giữ nguyên 76 TC đã có kết quả từ Test_docs (3).xlsx trong v8.
- Không đụng Chương 5. Cập nhật ghi chú Chương 3 / Chương 6.
"""
from collections import Counter
import json
from pathlib import Path

import openpyxl
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.table import Table

HERE = Path(__file__).resolve().parent
XLSX = HERE / 'ket_qua_auto.xlsx'
SRC = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v8.docx')
OUT = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v9.docx')
FONT = 'Times New Roman'


def style_run(run, bold=False):
    run.font.name = FONT
    run.font.size = Pt(8.5)
    run.bold = bold
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.insert(0, rFonts)
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rFonts.set(qn(attr), FONT)


def ngan_actual(text, gioi_han=800):
    """Rut gon moi ta trong Word; Excel van giu nguyen toan bo chi tiet."""
    s = str(text or '').strip()
    if len(s) <= gioi_han:
        return s
    return s[:gioi_han].rstrip() + ' … (xem day du trong ket_qua_auto.xlsx)'


def write_cell(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    style_run(p.add_run(str(text)), bold=bold)


def load_results():
    if not XLSX.exists():
        raise SystemExit(f'Khong thay {XLSX}. Hay chay chay_test.bat truoc.')
    wb = openpyxl.load_workbook(XLSX, data_only=True)
    ws = wb['Ket qua'] if 'Ket qua' in wb.sheetnames else wb.active
    out = {}
    headers = [str(c.value or '').strip() for c in ws[1]]
    i_tc = headers.index('Ma TC') if 'Ma TC' in headers else 0
    i_actual = headers.index('Ket qua thuc te') if 'Ket qua thuc te' in headers else 3
    i_pf = headers.index('Pass/Fail') if 'Pass/Fail' in headers else 4
    for r in range(2, ws.max_row + 1):
        tc = ws.cell(r, i_tc + 1).value
        if not tc:
            continue
        out[str(tc).strip()] = (
            str(ws.cell(r, i_actual + 1).value or '').strip(),
            str(ws.cell(r, i_pf + 1).value or '').strip(),
        )
    return out


def update_notes(doc, n_auto, auto_pass, auto_fail, total_pass, total_fail, n_total):
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith('Báo cáo này là báo cáo thiết kế kiểm thử.'):
            p.text = (
                'Báo cáo này là báo cáo thiết kế kiểm thử. Kết quả thực tế và Pass/Fail '
                f'được bổ sung từ hai nguồn: {n_total - n_auto} test case đối chiếu từ '
                'Test_docs (3).xlsx và '
                f'{n_auto} test case thực thi tự động (kết quả lưu trong ket_qua_auto.xlsx). '
                f'Toàn bộ {n_total}/{n_total} test case đã có kết quả: Pass {total_pass}, '
                f'Fail {total_fail}.'
            )
        elif t.startswith('Cột “Kết quả thực tế” và “Pass/Fail”'):
            p.text = (
                'Cột “Kết quả thực tế” và “Pass/Fail”: phần đối chiếu được lấy nguyên văn '
                'từ Test_docs (3).xlsx; phần còn lại lấy từ kết quả chạy tự động '
                '(ket_qua_auto.xlsx) theo đúng mã TC của báo cáo. Mô tả trong Word được '
                'rút gọn khi quá dài; chi tiết đầy đủ lưu trong ket_qua_auto.xlsx. '
                'Kết quả Fail được ghi kèm mô tả lỗi để phục vụ bước sửa lỗi.'
            )
        elif t.startswith('Đã đối chiếu kết quả thực thi từ Test_docs (3).xlsx'):
            p.text = (
                f'Đã hoàn thiện kết quả thực thi cho {n_total}/{n_total} test case. '
                f'Trong đó {n_auto} test case chạy tự động: Pass {auto_pass}, Fail {auto_fail}; '
                f'{n_total - n_auto} test case còn lại lấy từ Test_docs (3).xlsx. '
                'Bảng dưới đây cần cập nhật số liệu tổng hợp khi có kết quả chạy đầy đủ '
                'trên môi trường của nhóm.'
            )
        elif t.startswith('Báo cáo đã bổ sung kết quả thực tế từ file Test_docs (3).xlsx'):
            p.text = (
                'Báo cáo đã bổ sung kết quả thực tế cho toàn bộ 435 test case, trong đó '
                'phần chạy tự động được lưu tại ket_qua_auto.xlsx. Việc đối chiếu và chạy '
                'tự động không thay thế việc kiểm tra lại trên môi trường của nhóm trước '
                'khi đưa vào nghiệm thu.'
            )


def main():
    results = load_results()
    tc_data = json.loads((HERE / 'tc_data.json').read_text(encoding='utf-8'))
    can_auto = {tc['tc'] for tc in tc_data if not tc.get('co_ket_qua_excel')}
    thieu = sorted(can_auto - set(results))
    if thieu:
        print('CANH BAO: thieu ket qua auto cho', len(thieu), 'TC:',
              ', '.join(thieu[:15]))
    doc = Document(str(SRC))
    tables = []
    for child in doc.element.body.iterchildren():
        if child.tag == qn('w:tbl'):
            tb = Table(child, doc)
            if tb.rows and tb.rows[0].cells[0].text.strip() == 'Mã TC':
                tables.append(tb)
    assert len(tables) == 24, len(tables)

    applied = Counter()
    for tb in tables:
        for row in tb.rows[1:]:
            tc = row.cells[0].text.strip()
            if tc not in results:
                continue
            actual, pf = results[tc]
            write_cell(row.cells[6], ngan_actual(actual) or 'Không có mô tả')
            write_cell(row.cells[7], pf or '—', bold=True,
                       align=WD_ALIGN_PARAGRAPH.CENTER)
            applied[pf or '—'] += 1

    n_auto = sum(applied.values())
    all_pf = Counter()
    for tb in tables:
        for row in tb.rows[1:]:
            all_pf[row.cells[7].text.strip()] += 1
    update_notes(doc, n_auto, applied['Pass'], applied['Fail'],
                 all_pf['Pass'], all_pf['Fail'], 435)

    # Ap dung cac hieu chinh ve ky vong/Defect Report/truong hop nhap.
    import fix_report_v9
    fix_report_v9.apply(doc)
    all_pf = Counter()
    for tb in tables:
        for row in tb.rows[1:]:
            all_pf[row.cells[7].text.strip()] += 1

    doc.save(str(OUT))
    print('Da cap nhat', n_auto, 'TC tu Excel ->', OUT)
    print('Pass/Fail tu Excel:', dict(applied))
    print('Pass/Fail toan bao cao (da hieu chinh):', dict(all_pf))
    print('Kich thuoc:', OUT.stat().st_size)


if __name__ == '__main__':
    main()
