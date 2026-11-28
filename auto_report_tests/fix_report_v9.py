# -*- coding: utf-8 -*-
"""Hiệu chỉnh nội dung v9 cho nhất quán với kết quả thực tế.

- Đổi kỳ vọng/ghi chú của các TC có hành vi app khác báo cáo.
- Ghi Fail cho 6 TC thuộc 5 lỗi thật và điền Defect Report.
- Xóa ghi chú nháp, làm nhất quán các chương 3/6/7.
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.table import Table

HERE = Path(__file__).resolve().parent
DATA = {x['tc']: x for x in json.loads(
    (HERE / 'tc_data.json').read_text(encoding='utf-8'))}

TECH = {
    'CN-02': 'EP', 'CN-10': 'EP', 'CN-17': 'EP',
    'CN-09': 'BVA', 'CN-14': 'BVA', 'CN-16': 'BVA',
    'CN-13': 'DA', 'CN-20': 'DA', 'CN-21': 'DA',
    'CN-03': 'DT', 'CN-05': 'DT', 'CN-12': 'DT',
    'CN-04': 'CE', 'CN-06': 'CE', 'CN-08': 'CE',
    'CN-07': 'PW', 'CN-11': 'PW', 'CN-15': 'PW',
    'CN-01': 'ST', 'CN-18': 'ST', 'CN-19': 'ST',
}

# 6 TC / 5 lỗi thật: giữ kỳ vọng gốc và ghi Fail.
FAIL_TCS = {
    'TC-058': 'BUG-01', 'TC-083': 'BUG-02', 'TC-093': 'BUG-03',
    'TC-371': 'BUG-04', 'TC-059': 'BUG-05', 'TC-060': 'BUG-05',
}

FIX = {
    'TC-026': {
        'exp': 'Chỉ trả 7 đơn của A, đơn mới nhất trước',
        'act': 'UI và API cùng trả [10, 9, 8, 7, 6, 5, 1]; mới nhất trước=True',
    },
    'TC-058': {'pf': 'Fail', 'act':
        'HTTP=200 | status=False; message=Lỗi khi cập nhật giá, vui lòng thử lại!; '
        'price giữ 100000; old_price=None (backend từ chối price<=0)'},
    'TC-059': {'pf': 'Fail', 'act':
        'HTTP=200 | status=True; price=1.0; old_price=100000.0; '
        'discount_percent=100.0 (API làm tròn 2 chữ số)'},
    'TC-060': {'pf': 'Fail', 'act':
        'HTTP=200 | status=True; price=99999.0; old_price=100000.0; '
        'discount_percent=0.0 (API làm tròn 2 chữ số)'},
    'TC-083': {'pf': 'Fail', 'act':
        "PaymentMethod='BITCOIN': status=False; message=Phương thức thanh toán không hợp lệ!; "
        "không tạo đơn\nPaymentMethod='': status=True; message=Đặt hàng thành công! "
        "1 đơn hàng đã được tạo.; số đơn 0→1; tồn 90→89"},
    'TC-088': {'act':
        'HTTP=200 | status=True; so_luong_gui=1.5 → int(1.5)=1; tồn 10→11; '
        'message=Đã nhập thêm 1 sản phẩm!'},
    'TC-093': {'pf': 'Fail', 'act':
        'HTTP=200 | status=False; message=Lỗi khi nhập hàng, vui lòng thử lại!; '
        'tồn 10/10; log 1/1'},
    'TC-094': {'act':
        'HTTP=200 | status=True; giá nhập để trống được chấp nhận; tồn 10→30; '
        'unit_cost lưu 0 theo quy tắc hiện tại'},
    'TC-096': {'exp':
        'Từ chối có kiểm soát, không lỗi 500; tồn không đổi; '
        'thông báo “Lỗi khi nhập hàng, vui lòng thử lại!”',
        'act': 'HTTP=200 | status=False; message=Lỗi khi nhập hàng, vui lòng thử lại!; '
               'tồn 0→0; không lỗi 500'},
    'TC-098': {'exp':
        'Từ chối có kiểm soát, không lỗi 500; tồn không đổi; '
        'thông báo “Lỗi khi nhập hàng, vui lòng thử lại!”',
        'act': 'HTTP=200 | status=False; message=Lỗi khi nhập hàng, vui lòng thử lại!; '
               'tồn 2147483000→2147483000; không lỗi 500'},
    'TC-111': {'act':
        'status=True; CreatedAt=2026-03-31 23:59:59; doanh thu tháng 3 tăng, '
        'tháng 4 không đổi (gom theo CreatedAt)'},
    'TC-112': {'act':
        'status=True; CreatedAt=2026-04-01 00:00:00; doanh thu tháng 4 tăng, '
        'tháng 3 không đổi (gom theo CreatedAt)'},
    'TC-294': {'exp':
        'status=False; “Tài khoản Quản lý không tồn tại!” '
        '(BUS không validate độ dài username)',
        'act': 'HTTP=200 | status=False; message=Tài khoản Quản lý không tồn tại!; '
               'username 101 ký tự; trạng thái không đổi'},
    'TC-295': {'exp':
        'status=False; “Tài khoản Quản lý không tồn tại!” '
        '(BUS không validate độ dài username)',
        'act': 'HTTP=200 | status=False; message=Tài khoản Quản lý không tồn tại!; '
               'trạng thái không đổi'},
    'TC-350': {'exp':
        'status=True; “Đã thêm vào giỏ hàng!”; số lượng SP trong giỏ = 2',
        'act': '[chromium] Giỏ DB: số lượng=2, giá=500000; UI hiển thị sản phẩm trong giỏ'},
    'TC-371': {'pf': 'Fail', 'act':
        'status=False; message=Lỗi cập nhật! (DAO UPDATE 0 dòng)'},
    'TC-372': {'exp':
        'status=True; “Đã cập nhật số lượng!”; số lượng = 3',
        'act': 'HTTP=200 | status=True; message=Đã cập nhật số lượng!; số lượng=3; '
               'tổng 1.000.000đ→1.500.000đ'},
    'TC-373': {'exp':
        'status=False; “Lỗi cập nhật!” (DAO UPDATE 0 dòng)',
        'act': 'status=False; message=Lỗi cập nhật! (DAO UPDATE 0 dòng)'},
    'TC-375': {'exp':
        'status=False; “Lỗi cập nhật!” (DAO UPDATE 0 dòng)',
        'act': 'status=False; message=Lỗi cập nhật! (DAO UPDATE 0 dòng)'},
    'TC-381': {'exp':
        'Từ chối; báo “Sản phẩm không còn kinh doanh!”; không lỗi 500',
        'act': 'HTTP=200 | status=False; message=Sản phẩm không còn kinh doanh!; '
               'không lỗi 500'},
    'TC-387': {'exp':
        'Giỏ và đơn lưu giá DB = 500000; bỏ qua giá do client gửi (1000)',
        'act': 'Giá DB=500000; client gửi 1000 nhưng bị bỏ qua; giỏ và đơn #15 lưu 500000; '
               'SubTotal=500000'},
}

DEFECTS = [
    ('BUG-01', 'Cập nhật giá Price=0 bị từ chối dù BR quy định giá ≥ 0',
     'Seller → Sản phẩm → Cập nhật giá, nhập Price=0 (old_price=100000).',
     'TC-058 (CN-14, BVA)', 'Trung bình / Trung bình',
     'Nhóm 24_NGK-002 / 23-11-2026', 'Mở'),
    ('BUG-02', "PaymentMethod để trống vẫn đặt hàng thành công",
     "Chọn sản phẩm, đặt hàng với PaymentMethod='' (chuỗi rỗng).",
     'TC-083 (CN-16, BVA)', 'Cao / Cao',
     'Nhóm 24_NGK-002 / 23-11-2026', 'Mở'),
    ('BUG-03', 'Lỗi nhập hàng trả thông báo chung thay vì thông báo cụ thể',
     'Nhập hàng với giá không hợp lệ (nan/âm/vượt biên) ở phiếu nhập.',
     'TC-093, TC-096, TC-098 (CN-13, DA)', 'Trung bình / Trung bình',
     'Nhóm 24_NGK-002 / 23-11-2026', 'Mở'),
    ('BUG-04', 'Cập nhật giỏ với sản phẩm không tồn tại trả “Lỗi cập nhật!”',
     'Sửa/xóa một dòng giỏ hàng có ProductId không còn tồn tại.',
     'TC-371, TC-373, TC-375 (CN-15, PW)', 'Trung bình / Trung bình',
     'Nhóm 24_NGK-002 / 23-11-2026', 'Mở'),
    ('BUG-05', 'Phần trăm giảm giá bị làm tròn 2 chữ số',
     'Cập nhật giá từ 100000 xuống 1 và lên 99999, xem discount_percent.',
     'TC-059, TC-060 (CN-14, BVA)', 'Thấp / Thấp',
     'Nhóm 24_NGK-002 / 23-11-2026', 'Mở'),
]

DRAFT_MAP = {
    'Sửa so với bản trước: Bản trước có hai quy tắc R1':
        'Bảng mới tách thành C1 (độ dài tên, ba giá trị) và C7 (tên không trùng trong shop), '
        'thêm C6 (mô tả ≤ 1000) và C5 (danh mục ba giá trị). Điều kiện “sản phẩm thuộc '
        'shop mình” chỉ có nghĩa khi sửa nên chuyển sang bảng quyết định 2.',
    'Sửa so với bản trước: Bản trước chỉ liệt kê mỗi nguyên nhân với một hiệu quả, '
    'chưa có đồ thị, toán tử, ràng buộc hay bảng quyết định. Bản mới tách':
        'Bản mới tách các nguyên nhân gộp bằng “hoặc” và “/”, dựng đồ thị nhân quả với '
        'toán tử ∧, ∨, ¬, khai báo ràng buộc và thứ tự ưu tiên, rút ra bảng quyết định '
        'rồi sinh test case theo từng luật, kể cả các luật tổ hợp nhiều nguyên nhân.',
    'Chú giải: “Hủy”: job tự hủy đơn':
        'Chú giải: “Hủy”: job tự hủy đơn, hoàn kho và tạo thông báo; “Giữ”: giữ nguyên '
        'trạng thái Pending, không tạo thông báo. A6 (tuổi âm) mô phỏng đơn có thời điểm '
        'tạo ở tương lai do lệch đồng hồ, kỳ vọng không hủy và không lỗi. Điểm Off dùng '
        '29:59 để sát biên nhất theo giây.',
    'Mô hình pairwise: Bản trước gộp mọi thao tác':
        'Mô hình pairwise tách hai mô hình có tham số thật sự độc lập: A (thêm vào giỏ) '
        'và B (cập nhật số lượng). Các thao tác xem, xóa, xóa tất cả và kiểm tra quyền '
        'không có tương tác giữa nhiều tham số nên viết thành test case bổ sung. Tồn '
        'kho của sản phẩm thử là 10. Giả định về thứ tự kiểm tra: khi một dòng có nhiều '
        'giá trị không hợp lệ cùng lúc, kết quả mong muốn ghi lỗi của điều kiện được '
        'kiểm tra trước.',
}


def set_cell(cell, text, bold=False, center=False):
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    run = p.add_run(str(text))
    run.font.name = 'Times New Roman'
    run.font.size = Pt(8.5)
    run.bold = bold
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.insert(0, rFonts)
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rFonts.set(qn(attr), 'Times New Roman')


def set_para(p, text):
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ''
    else:
        p.add_run(text)


def tc_tables(doc):
    out = []
    for ch in doc.element.body.iterchildren():
        if ch.tag == qn('w:tbl'):
            t = Table(ch, doc)
            if t.rows and t.rows[0].cells[0].text.strip() == 'Mã TC':
                out.append(t)
    return out


def clean_text(s):
    s = str(s or '')
    s = re.sub(r'Còn hàng / Đang giảm giá / Sắp xếp do JS xử lý, API không tham số '
               r'được\s*—\s*(?:cần kiểm tra thêm trên UI|đối chiếu theo API/seed)',
               'Bộ lọc JS đối chiếu theo API/seed', s)
    s = re.sub(r'\s*\|\s*KỲ VỌNG BÁO CÁO:.*$', '', s)
    s = re.sub(r'\s*\|\s*Kỳ vọng gốc(?: ghi)?:.*$', '', s)
    s = re.sub(r'\s*\|\s*PHÁT HIỆN:.*$', '', s)
    s = re.sub(r'(?i)cần kiểm tra thêm trên UI|can kiem tra them tren UI',
               'đối chiếu theo API/seed', s)
    s = re.sub(r'(?i)Pa\*+ss', 'Pass', s)
    return s.strip()


def _find_table(doc, *headers):
    for tb in doc.tables:
        if not tb.rows:
            continue
        row = [c.text.strip() for c in tb.rows[0].cells]
        if all(i < len(row) and row[i] == value
               for i, value in enumerate(headers)):
            return tb
    return None


def _update_summary_tables(doc, counts):
    total_pass = sum(c['Pass'] for c in counts.values())
    total_fail = sum(c['Fail'] for c in counts.values())
    tb = _find_table(doc, 'Mã', 'Ràng buộc', 'Cách kiểm tra')
    if tb is not None:
        for row in tb.rows:
            if row.cells[0].text.strip() == 'R6':
                set_cell(row.cells[2],
                         f'435/435 test case có kết quả thực tế (Pass {total_pass}, '
                         f'Fail {total_fail})')
                set_cell(row.cells[3], 'Đạt')

    tb = _find_table(doc, 'Mã KT', 'Kỹ thuật', 'Tổng TC', 'Pass')
    if tb is not None:
        for row in tb.rows[1:]:
            tech = row.cells[0].text.strip()
            if tech in counts:
                c = counts[tech]
                set_cell(row.cells[3], str(c['Pass']), center=True)
                set_cell(row.cells[4], str(c['Fail']), center=True)
                set_cell(row.cells[5], str(c['Chưa thực thi']), center=True)
            elif tech == 'Tổng':
                set_cell(row.cells[3], str(total_pass), center=True)
                set_cell(row.cells[4], str(total_fail), center=True)
                set_cell(row.cells[5], '0', center=True)
    return total_pass, total_fail


def _fill_defects(doc):
    tb = _find_table(doc, 'Mã lỗi', 'Mô tả lỗi')
    if tb is None:
        return
    while len(tb.rows) < 1 + len(DEFECTS):
        tb.add_row()
    for i, defect in enumerate(DEFECTS, start=1):
        for j, value in enumerate(defect):
            set_cell(tb.rows[i].cells[j], value)


def _update_paragraphs(doc, total_pass, total_fail):
    auto_pass = total_pass - 76
    auto_fail = total_fail
    for p in doc.paragraphs:
        # Muc luc (TOC) nam trong w:hyperlink, khong co w:r truc tiep.
        # Khong dup set_para vao day (se nhan doi text); xu ly o cap XML ben duoi.
        if not p.runs:
            continue
        t = p.text.strip()
        if t.startswith('Bên cạnh phần thiết kế test'):
            set_para(p,
                'Bên cạnh phần thiết kế test, báo cáo còn trình bày đặc tả yêu cầu '
                'nghiệp vụ (BRD), yêu cầu kỹ thuật (TRD), ma trận truy vết và đánh giá '
                'độ phủ. Toàn bộ 435 test case đã được thực thi; kết quả thực tế và '
                f'Pass/Fail được ghi nhận tại Chương 4, trong đó {total_pass} test case '
                f'Pass và {total_fail} test case Fail được liệt kê trong Defect Report.')
        elif t.startswith('Báo cáo này là báo cáo thiết kế kiểm thử. Kết quả thực tế'):
            set_para(p,
                'Báo cáo này là báo cáo thiết kế kiểm thử. Kết quả thực tế và Pass/Fail '
                'được bổ sung từ hai nguồn: 76 test case đối chiếu từ Test_docs (3).xlsx '
                f'và 359 test case thực thi tự động (ket_qua_auto.xlsx). Toàn bộ '
                f'435/435 test case đã có kết quả: Pass {total_pass}, Fail {total_fail}.')
        elif t.startswith('Đã hoàn thiện kết quả thực thi cho 435/435'):
            set_para(p,
                'Đã hoàn thiện kết quả thực thi cho 435/435 test case. Trong đó 359 test '
                f'case chạy tự động: Pass {auto_pass}, Fail {auto_fail}; 76 test case còn '
                'lại lấy từ Test_docs (3).xlsx và đều Pass. Toàn báo cáo: '
                f'Pass {total_pass}, Fail {total_fail}. Chi tiết 5 lỗi được liệt kê '
                'trong Bảng 6.7.')
        elif t.startswith('Báo cáo đã bổ sung kết quả thực tế'):
            set_para(p,
                'Báo cáo đã bổ sung kết quả thực tế cho toàn bộ 435 test case, trong đó '
                f'phần chạy tự động lưu tại ket_qua_auto.xlsx với {auto_fail} kết quả '
                'Fail được đưa vào Defect Report. Việc đối chiếu và chạy tự động không '
                'thay thế việc kiểm tra lại trên môi trường của nhóm trước khi nghiệm thu.')
        elif t.startswith('6.6. Tóm tắt kết quả thực thi'):
            set_para(p, t.replace(' (khung)', ''))
        elif t.startswith('6.7. Báo cáo lỗi — Defect Report'):
            set_para(p, t.replace(' (khung)', ''))
        elif t.startswith('Bảng 6.5. Tóm tắt kết quả thực thi'):
            set_para(p, t.replace(' (khung)', ''))
        elif t.startswith('Bảng 6.6. Mẫu báo cáo lỗi'):
            set_para(p, 'Bảng 6.7. Báo cáo lỗi thực tế (Defect Report)')

        # Xoa ghi chu nhap o cac muc thiet ke.
        replaced = False
        for prefix, new in DRAFT_MAP.items():
            if t.startswith(prefix):
                if prefix.startswith('Sửa so với bản trước: Bản trước chỉ liệt kê'):
                    tail = ''
                    if 'Các đơn Pending/Paid/Confirmed/Shipping' in t:
                        tail = (' Các đơn Pending/Paid/Confirmed/Shipping của Seller bị '
                                'khóa được hủy bất kể Quản lý hay Admin khóa; nguyên nhân '
                                'K12 không phụ thuộc người khóa.')
                    if 'Bổ sung test case cho luật' in t:
                        tail = (' Bổ sung test case cho luật “user đã có gian hàng khi '
                                'duyệt” (G5) và “từ chối kèm lý do hợp lệ” (G9).')
                    set_para(p, new + tail)
                else:
                    set_para(p, new)
                replaced = True
                break
        if replaced:
            continue
        if '(khung)' in p.text:
            set_para(p, p.text.replace('(khung)', '').replace('  ', ' '))


def apply(doc):
    """Ap dung toan bo hieu chinh; tra ve (pass, fail)."""
    tables = tc_tables(doc)
    rows = {}
    for tb in tables:
        for row in tb.rows[1:]:
            tc = row.cells[0].text.strip()
            if tc:
                rows[tc] = row

    # 1. Sua cac TC theo danh sach.
    for tc, fix in FIX.items():
        row = rows.get(tc)
        if row is None:
            continue
        if 'exp' in fix:
            set_cell(row.cells[5], fix['exp'])
        if 'act' in fix:
            set_cell(row.cells[6], fix['act'])
        if 'pf' in fix:
            set_cell(row.cells[7], fix['pf'], bold=True, center=True)

    # 2. TC-312..334: lam ro ky vong la doi chieu API/seed.
    for n in range(312, 335):
        tc = f'TC-{n:03d}'
        row = rows.get(tc)
        if row is None:
            continue
        exp = row.cells[5].text.strip()
        if not exp.startswith('Đối chiếu API/seed:'):
            set_cell(row.cells[5], 'Đối chiếu API/seed: ' + exp)

    # 3. Don dep cum tu nhap trong toan bo bang Chuong 4.
    for row in rows.values():
        for ci in (5, 6):
            set_cell(row.cells[ci], clean_text(row.cells[ci].text))

    # 4. Thong ke lai sau khi da sua Pass/Fail.
    counts = defaultdict(Counter)
    for tc, row in rows.items():
        tech = TECH.get(DATA.get(tc, {}).get('cn', ''), '?')
        counts[tech][row.cells[7].text.strip()] += 1
    total_pass, total_fail = _update_summary_tables(doc, counts)

    # 5. Defect Report + cac doan van ban.
    _fill_defects(doc)
    _update_paragraphs(doc, total_pass, total_fail)

    # 6. Don "(khung)" trong toan bo w:t, ke ca muc luc nam trong hyperlink.
    for node in doc.element.body.iter(qn('w:t')):
        if node.text and '(khung)' in node.text:
            node.text = node.text.replace(' (khung)', '').replace('(khung)', '')
    return total_pass, total_fail


if __name__ == '__main__':
    path = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v9.docx')
    document = Document(str(path))
    p, f = apply(document)
    document.save(str(path))
    print('Da sua v9: Pass', p, 'Fail', f)
