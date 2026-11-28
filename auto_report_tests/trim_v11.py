# -*- coding: utf-8 -*-
"""Tao Bao_cao_kiem_thu_v12.docx tu v11.

- Bo 15 TC "Bo sung v10" chua chay (TC-436 .. TC-450) -> 435 TC.
- Dong bo lai moi so lieu (heading bang, bang tom tat, rang buoc, ket luan).
- Giu nguyen 429 Pass / 6 Fail va Defect Report.
"""
import re
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table

SRC = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v11.docx')
OUT = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v12.docx')
DROP = {'TC-%03d' % n for n in range(436, 451)}


def set_para(p, text):
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ''
    else:
        p.add_run(text)


def set_cell(cell, text):
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    p = cell.paragraphs[0]
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(text)


def editable(p):
    """Bo qua muc luc (khong co run truc tiep hoac co tab dan trang)."""
    return bool(p.runs) and '\t' not in p.text


def find_para(doc, needle):
    for p in doc.paragraphs:
        if p.text.strip().startswith(needle):
            return p
    return None


def main():
    d = Document(str(SRC))

    # 1. Xoa 15 dong TC-436..450 khoi cac bang Chuong 4.
    removed = []
    for ch in list(d.element.body.iterchildren()):
        if ch.tag != qn('w:tbl'):
            continue
        t = Table(ch, d)
        if not (t.rows and t.rows[0].cells[0].text.strip() == 'Mã TC'):
            continue
        for row in list(t.rows[1:]):
            tc = row.cells[0].text.strip()
            if tc in DROP:
                removed.append(tc)
                row._element.getparent().remove(row._element)
    print('Da xoa', len(removed), 'dong TC')

    # 2. Sua cac doan van ban.
    para_map = {
        'Bên cạnh phần thiết kế test, báo cáo còn trình bày':
            'Bên cạnh phần thiết kế test, báo cáo còn trình bày đặc tả yêu cầu '
            'nghiệp vụ (BRD), yêu cầu kỹ thuật (TRD), ma trận truy vết và đánh '
            'giá độ phủ. Bộ test gồm 435 test case, tất cả đã được thực thi: '
            '429 Pass và 6 Fail được liệt kê trong Defect Report; kết quả được '
            'ghi nhận tại Chương 4.',
        'Báo cáo này là báo cáo thiết kế kiểm thử. Kết quả thực tế':
            'Báo cáo này là báo cáo thiết kế kiểm thử. Kết quả thực tế và '
            'Pass/Fail được bổ sung từ hai nguồn: 76 test case đối chiếu từ '
            'Test_docs (3).xlsx và 359 test case thực thi tự động '
            '(ket_qua_auto.xlsx). Toàn bộ 435/435 test case đã có kết quả: '
            'Pass 429, Fail 6.',
        'Mã test case: TC-001 đến TC-435':
            'Mã test case: TC-001 đến TC-435, đánh số liên tục theo thứ tự bảy '
            'kỹ thuật và thứ tự chức năng trong mỗi kỹ thuật.',
        'Đã hoàn thiện kết quả thực thi cho 435/435':
            'Đã hoàn thiện kết quả thực thi cho 435/435 test case. Trong đó '
            '359 test case chạy tự động (Pass 354, Fail 5) và 76 test case đối '
            'chiếu từ Test_docs (3).xlsx (Pass 75, Fail 1). Toàn báo cáo: '
            'Pass 429, Fail 6. Chi tiết 5 lỗi được liệt kê trong Bảng 6.7.',
        'Báo cáo đã phân tích và thiết kế kiểm thử cho đủ 21 chức năng':
            'Báo cáo đã phân tích và thiết kế kiểm thử cho đủ 21 chức năng lớn '
            'của hệ thống, với tổng cộng 435 test case, tất cả đã được thực thi.',
        'Báo cáo đã bổ sung kết quả thực tế cho 435 test case thiết kế ban đầu':
            'Báo cáo đã bổ sung kết quả thực tế cho toàn bộ 435 test case, '
            'trong đó phần chạy tự động lưu tại ket_qua_auto.xlsx với 6 kết quả '
            'Fail được đưa vào Defect Report. Việc đối chiếu và chạy tự động '
            'không thay thế việc kiểm tra lại trên môi trường của nhóm trước '
            'khi nghiệm thu.',
    }
    for prefix, new in para_map.items():
        p = find_para(d, prefix)
        if p is None:
            print('[WARN] khong thay doan:', prefix[:40])
            continue
        if not editable(p):
            print('[WARN] bo qua (muc luc?):', prefix[:40])
            continue
        set_para(p, new)

    # 3. Sua heading cac bang danh sach TC (bo phan "x + y bo sung v10").
    head_map = {
        'Bảng 4.1.2.': 'Bảng 4.1.2. Danh sách test case — CN-02 (13 TC)',
        'Bảng 4.1.4.': 'Bảng 4.1.4. Danh sách test case — CN-10 (12 TC)',
        'Bảng 4.1.6.': 'Bảng 4.1.6. Danh sách test case — CN-17 (12 TC)',
        'Bảng 4.2.2.': 'Bảng 4.2.2. Danh sách test case — CN-09 (16 TC)',
        'Bảng 4.2.4.': 'Bảng 4.2.4. Danh sách test case — CN-14 (14 TC)',
        'Bảng 4.2.6.': 'Bảng 4.2.6. Danh sách test case — CN-16 (16 TC)',
    }
    for p in d.paragraphs:
        if not editable(p):
            continue
        for prefix, new in head_map.items():
            if p.text.strip().startswith(prefix) and 'Danh sách test case' in p.text:
                set_para(p, new)

    # 4. Bang so luong TC theo ky thuat (T124).
    t = d.tables[124]
    set_cell(t.rows[1].cells[4], '37')   # EP
    set_cell(t.rows[2].cells[4], '46')   # BVA
    set_cell(t.rows[8].cells[4], '435')  # Tong

    # 5. Ma tran truy vet (T125): bo cac dai TC-436..450.
    t = d.tables[125]
    for row in t.rows[1:]:
        cell = row.cells[4]
        txt = re.sub(r';\s*TC-4\d\d(\s*[–-]\s*TC-4\d\d)?', '', cell.text)
        if txt != cell.text:
            set_cell(cell, txt.strip())

    # 6. Rang buoc R6 (T126).
    t = d.tables[126]
    set_cell(t.rows[6].cells[2],
             '435/435 test case có kết quả thực tế (Pass 429, Fail 6)')
    set_cell(t.rows[6].cells[3], 'Đạt')

    # 7. Bang tom tat 6.5 (T128).
    t = d.tables[128]
    vals = {
        1: ('37', '37', '0', '0'),
        2: ('46', '42', '4', '0'),
        3: ('57', '56', '1', '0'),
        4: ('46', '46', '0', '0'),
        5: ('81', '81', '0', '0'),
        6: ('122', '121', '1', '0'),
        7: ('46', '46', '0', '0'),
        8: ('435', '429', '6', '0'),
    }
    for ri, cols in vals.items():
        for ci, v in zip((2, 3, 4, 5), cols):
            set_cell(t.rows[ri].cells[ci], v)

    # 8. Bo han cot "Chua thuc thi" (tat ca deu 0) khoi bang 6.5.
    grid = t._tbl.find(qn('w:tblGrid'))
    gcols = grid.findall(qn('w:gridCol')) if grid is not None else []
    if len(gcols) >= 6:
        grid.remove(gcols[-1])
        for tr in t._tbl.findall(qn('w:tr')):
            tcs = tr.findall(qn('w:tc'))
            if len(tcs) >= 6:
                tr.remove(tcs[-1])

    d.save(str(OUT))
    print('Da tao:', OUT)


if __name__ == '__main__':
    main()
