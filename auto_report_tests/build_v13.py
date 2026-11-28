# -*- coding: utf-8 -*-
"""Dung Bao_cao_kiem_thu_v13.docx tu v12.

- Chen Chuong 5: Kiem thu tu dong (Selenium IDE + Postman), ket qua chay that.
- Chuyen bang danh sach TC chi tiet cua CN-10 (12 TC) va CN-15 (40 TC) tu Chuong 4
  sang muc 5.5; Chuong 4 giu bang phan tich ky thuat + chi dan.
- Doi so chuong: 5 -> 6, 6 -> 7, 7 -> 8 (ke ca muc con, bang, tham chieu).
- Khong doi 435 TC / 429 Pass / 6 Fail / Defect Report.
"""
import copy
import re
import shutil

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v12.docx'
DST = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13.docx'

CENTER = WD_ALIGN_PARAGRAPH.CENTER
JUSTIFY = WD_ALIGN_PARAGRAPH.JUSTIFY
LEFT = WD_ALIGN_PARAGRAPH.LEFT

shutil.copyfile(SRC, DST)
doc = Document(DST)


# ----------------------------------------------------------------- helpers
def set_par_text(p, text):
    """Thay toan bo text, giu dinh dang cua run dau tien."""
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r.text = ''


def replace_all(old, new):
    """Thay chuoi trong moi paragraph (bo qua TOC)."""
    changed = 0
    for p in doc.paragraphs:
        if p.style.name.startswith('toc'):
            continue
        if old in p.text:
            set_par_text(p, p.text.replace(old, new))
            changed += 1
    return changed


def add_par(text, style='Normal', align=None, bold=False, italic=False,
            size=None, color=None, indent_cm=None, space_before=None,
            space_after=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    if bold:
        r.bold = True
    if italic:
        r.italic = True
    if size:
        r.font.size = Pt(size)
    if color:
        r.font.color.rgb = RGBColor(*color)
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    if indent_cm is not None:
        pf.first_line_indent = Cm(indent_cm)
    if space_before is not None:
        pf.space_before = Pt(space_before)
    if space_after is not None:
        pf.space_after = Pt(space_after)
    return p


def body(text):
    return add_par(text, 'Normal', align=JUSTIFY, indent_cm=1.0)


def bullet(text):
    return add_par(text, 'List Bullet', align=JUSTIFY)


def caption(text):
    return add_par(text, 'Normal', align=CENTER, italic=True, size=11,
                   color=(0x44, 0x44, 0x44), space_before=4, space_after=8)


def _cell_text(cell, text, bold=False, size=9, align=LEFT, fill=None):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(str(text))
    r.bold = bold
    r.font.size = Pt(size)
    r.font.name = 'Times New Roman'
    if fill:
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:color'), 'auto')
        shd.set(qn('w:fill'), fill)
        tcPr.append(shd)


def add_table(headers, rows, widths_cm):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    t._tbl.tblPr.append(layout)

    for i, h in enumerate(headers):
        _cell_text(t.rows[0].cells[i], h, bold=True, size=10, align=CENTER, fill='D9E2F3')
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            _cell_text(t.rows[ri].cells[ci], val, size=9, align=LEFT)
    for i, w in enumerate(widths_cm):
        t.columns[i].width = Cm(w)
        for cell in t.columns[i].cells:
            cell.width = Cm(w)
    return t


# ----------------------------------------------------------------- 1. Doi so chuong
for p in doc.paragraphs:
    if p.style.name == 'Heading 2':
        m = re.match(r'^([5-7])\.', p.text.strip())
        if m:
            set_par_text(p, p.text.replace(m.group(1) + '.', str(int(m.group(1)) + 1) + '.', 1))

replace_all('Bảng 6.', 'Bảng 7.')
replace_all('mục 7.', 'mục 8.')
replace_all('mục 6.', 'mục 7.')
replace_all('mục 5.', 'mục 6.')
replace_all('mục 6.2–5.5', 'mục 6.2–6.5')
replace_all('Chương 7', 'Chương 8')
replace_all('Chương 6', 'Chương 7')
replace_all('Chương 5', 'Chương 6')

heading_titles = {
    'CHƯƠNG 5: KIỂM THỬ HỘP TRẮNG': 'CHƯƠNG 6: KIỂM THỬ HỘP TRẮNG',
    'CHƯƠNG 6: TỔNG HỢP VÀ TRUY VẾT': 'CHƯƠNG 7: TỔNG HỢP VÀ TRUY VẾT',
    'CHƯƠNG 7: KẾT LUẬN': 'CHƯƠNG 8: KẾT LUẬN',
}
for p in doc.paragraphs:
    t = p.text.strip()
    if t in heading_titles:
        set_par_text(p, heading_titles[t])

# Muc 1.6: chen gach dau dong cho Chuong 5 moi
anchor_bullet = None
for p in doc.paragraphs:
    if p.text.strip().startswith('Chương 6 trình bày kiểm thử hộp trắng'):
        anchor_bullet = p
        break
if anchor_bullet is not None:
    new_bullet = bullet(
        'Chương 5 trình bày kiểm thử tự động với Selenium IDE và Postman cho hai chức năng '
        'đại diện (CN-10, CN-15), gồm kịch bản, kết quả chạy thật và chi tiết test case của '
        'các chức năng được tự động hóa.'
    )
    anchor_bullet._p.addprevious(new_bullet._p)

# ----------------------------------------------------------------- 2. Tim moc chen
chapter5_heading = None
for p in doc.paragraphs:
    if p.text.strip() == 'CHƯƠNG 6: KIỂM THỬ HỘP TRẮNG':
        chapter5_heading = p
        break
assert chapter5_heading is not None, 'Khong tim thay heading Chuong 6 (hop trang)'
anchor = chapter5_heading._p

# Chup sectPr landscape cua Chuong 4 (nam ngay truoc heading) de mo lai section o cuoi Chuong 5
_sect_src = None
_prev_el = anchor.getprevious()
if _prev_el is not None and _prev_el.tag.endswith('}p'):
    _pPr_prev = _prev_el.find(qn('w:pPr'))
    if _pPr_prev is not None:
        _sect_src = _pPr_prev.find(qn('w:sectPr'))
assert _sect_src is not None, 'Khong tim thay sectPr landscape truoc Chuong 6'


def insert_before_anchor(element):
    anchor.addprevious(element)


# ----------------------------------------------------------------- 3. Chuyen bang TC
def take_caption_and_table(prefix):
    cap = None
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            cap = p
            break
    assert cap is not None, 'Khong tim thay caption: ' + prefix
    tbl_el = cap._p.getnext()
    assert tbl_el is not None and tbl_el.tag.endswith('}tbl'), 'Sau caption khong phai bang'
    return cap, tbl_el


cap_cn10, tbl_cn10 = take_caption_and_table('Bảng 4.1.4. Danh sách test case — CN-10')
cap_cn15, tbl_cn15 = take_caption_and_table('Bảng 4.6.16. Danh sách test case — CN-15')

# Thay caption da chuyen bang doan chi dan
pointer10 = body(
    'Danh sách 12 test case của CN-10 được trình bày đầy đủ tại Bảng 5.5.1 (mục 5.5), '
    'kèm kết quả thực tế và Pass/Fail.'
)
cap_cn10._p.addprevious(pointer10._p)
pointer15 = body(
    'Danh sách 40 test case của CN-15 được trình bày đầy đủ tại Bảng 5.5.2 (mục 5.5), '
    'kèm kết quả thực tế và Pass/Fail.'
)
cap_cn15._p.addprevious(pointer15._p)

for el in (cap_cn10._p, tbl_cn10, cap_cn15._p, tbl_cn15):
    el.getparent().remove(el)

# Doi so cac bang con lai trong muc 4.1
replace_all('Bảng 4.1.5.', 'Bảng 4.1.4.')
replace_all('Bảng 4.1.6.', 'Bảng 4.1.5.')

# Them cau giai thich o dau Chuong 4
for p in doc.paragraphs:
    if p.text.strip().startswith('Chương này trình bày thiết kế test cho 21 chức năng'):
        set_par_text(
            p,
            p.text.rstrip() + ' Với hai chức năng được tự động hóa (CN-10, CN-15), danh sách '
            'test case chi tiết được trình bày tại Chương 5 để tránh trùng lặp.'
        )
        break

# ----------------------------------------------------------------- 4. Noi dung Chuong 5
h1 = add_par('CHƯƠNG 5: KIỂM THỬ TỰ ĐỘNG VỚI SELENIUM IDE VÀ POSTMAN', 'Heading 1')
insert_before_anchor(h1._p)

intro = add_par(
    'Chương này trình bày phần kiểm thử tự động bổ sung cho hai chức năng đại diện: CN-10 '
    '(Danh mục sản phẩm) được kiểm thử API bằng Postman với đủ bốn phương thức GET – POST – '
    'PUT – DELETE, và CN-15 (Giỏ hàng) được kiểm thử giao diện bằng Selenium IDE. Các kịch bản '
    'tái sử dụng quy tắc nghiệp vụ và test case đã thiết kế ở Chương 4; kết quả nêu dưới đây là '
    'kết quả chạy thật trên môi trường local, không phải kịch bản minh họa.',
    'Normal', align=JUSTIFY, indent_cm=1.0)
insert_before_anchor(intro._p)

# 5.1
p = add_par('5.1. Mục tiêu và phạm vi tự động hóa', 'Heading 2'); insert_before_anchor(p._p)
p = body(
    'Mục tiêu của phần tự động hóa là chứng minh các test case hộp đen có thể chuyển thành kịch '
    'bản chạy lại được, giảm công chạy hồi quy cho các luồng ổn định và kiểm tra tính nhất quán '
    'giữa tầng API với giao diện. Phạm vi được giữ ở mức tối giản có chủ đích: mỗi công cụ phụ '
    'trách một chức năng lớn, đủ để bao phủ bốn phương thức HTTP và một luồng giao diện end-to-end.'
); insert_before_anchor(p._p)
p = body(
    'Nguyên tắc thực hiện: không sinh thêm test case ngoài 435 test case của báo cáo và không '
    'thay đổi kết quả 429 Pass / 6 Fail. Kịch bản tự động kiểm tra các điều kiện then chốt của '
    'nhóm test case tương ứng; các biến thể dữ liệu còn lại vẫn nằm trong bộ hộp đen ở Chương 4. '
    'Bảng 5.6.1 ghi rõ mức bao phủ của từng kịch bản.'
); insert_before_anchor(p._p)

p = caption('Bảng 5.1.1. Phạm vi tự động hóa'); insert_before_anchor(p._p)
t = add_table(
    ['Chức năng', 'Công cụ', 'Loại kiểm thử', 'Test case hộp đen', 'Kịch bản tự động'],
    [
        ['CN-10 — Danh mục sản phẩm', 'Postman + newman', 'API: GET, POST, PUT, DELETE',
         'TC-014 – TC-025 (12 TC)', '8 request, 23 assertion'],
        ['CN-15 — Giỏ hàng', 'Selenium IDE + selenium-side-runner', 'Giao diện end-to-end',
         'TC-350 – TC-389 (40 TC)', '1 test, 20 lệnh, 4 điểm kiểm tra'],
    ],
    [4.2, 4.6, 4.6, 5.0, 6.0])
insert_before_anchor(t._tbl)

# 5.2
p = add_par('5.2. Môi trường và cách chạy', 'Heading 2'); insert_before_anchor(p._p)
p = body(
    'Toàn bộ kịch bản chạy trên ứng dụng Flask tại http://localhost:5000 với cơ sở dữ liệu MySQL '
    'pobbydb đã nạp dữ liệu seed. Postman được chạy bằng newman ở chế độ dòng lệnh để kết quả lặp '
    'lại được; Selenium IDE được chạy bằng selenium-side-runner trên Chrome. Bảng 5.2.1 tóm tắt '
    'môi trường.'
); insert_before_anchor(p._p)

p = caption('Bảng 5.2.1. Môi trường chạy tự động hóa'); insert_before_anchor(p._p)
t = add_table(
    ['Thành phần', 'Phiên bản / cấu hình', 'Vai trò'],
    [
        ['Ứng dụng', 'Flask, http://localhost:5000', 'Đối tượng kiểm thử'],
        ['Cơ sở dữ liệu', 'MySQL 8, database pobbydb, dữ liệu seed', 'Lưu trạng thái nghiệp vụ'],
        ['Trình duyệt', 'Google Chrome 158.0.8127.36', 'Chạy Selenium IDE'],
        ['Node.js', 'v24.22.0', 'Chạy newman và selenium-side-runner'],
        ['Postman CLI', 'newman 6.2.3', 'Thực thi collection API'],
        ['Selenium IDE', 'selenium-side-runner 4.0.13', 'Thực thi file .side'],
        ['Tài khoản thử', 'quanly1 (API), khach1 (UI), mật khẩu 123456', 'Phiên đăng nhập'],
    ],
    [4.5, 11.5, 9.0])
insert_before_anchor(t._tbl)

p = body('Lệnh chạy Postman:'); insert_before_anchor(p._p)
p = add_par(
    'npx newman run postman/collections/Pobby_V13_CN10.postman_collection.json '
    '-e postman/environments/Pobby_V13.postman_environment.json',
    'Normal', align=LEFT, size=10)
p.runs[0].font.name = 'Consolas'
insert_before_anchor(p._p)
p = body('Lệnh chạy Selenium IDE:'); insert_before_anchor(p._p)
p = add_par(
    'npx selenium-side-runner -c "browserName=chrome" tests/selenium/pobby_cn15_gio_hang.side',
    'Normal', align=LEFT, size=10)
p.runs[0].font.name = 'Consolas'
insert_before_anchor(p._p)

# 5.3
p = add_par('5.3. Postman — kiểm thử API CRUD cho CN-10', 'Heading 2'); insert_before_anchor(p._p)
p = add_par('5.3.1. Thiết kế bộ request', 'Heading 3'); insert_before_anchor(p._p)
p = body(
    'Bộ request được xây dựng quanh vòng đời một danh mục: đọc danh sách, tạo mới, đọc lại để lấy '
    'khóa, cập nhật, đọc xác nhận và xóa. Tên danh mục được sinh duy nhất theo thời điểm chạy nên '
    'bộ test có thể chạy lặp lại mà không để lại dữ liệu rác. Collection dùng biến category_id do '
    'request đọc lại trích xuất từ phản hồi, không dùng id cứng.'
); insert_before_anchor(p._p)

p = caption('Bảng 5.3.1. Các request trong collection CN-10'); insert_before_anchor(p._p)
t = add_table(
    ['STT', 'Phương thức', 'Endpoint', 'Dữ liệu gửi', 'Kỳ vọng chính', 'Assertion'],
    [
        ['1', 'POST', '/api/dang-nhap', 'quanly1 / 123456', 'status=true, vai trò Quản lý', '3'],
        ['2', 'GET', '/api/categories', '—', 'HTTP 200, data là mảng khác rỗng', '3'],
        ['3', 'POST', '/api/categories', 'name sinh duy nhất, phi_san=5', 'Tạo danh mục thành công', '3'],
        ['4', 'GET', '/api/categories', '—', 'Tìm thấy danh mục vừa tạo, phi_san=5', '3'],
        ['5', 'PUT', '/api/categories/{id}', 'name mới, phi_san=7', 'Cập nhật thành công', '3'],
        ['6', 'GET', '/api/categories', '—', 'Tên mới xuất hiện, phi_san=7', '3'],
        ['7', 'DELETE', '/api/categories/{id}', '—', 'Xóa danh mục thành công', '3'],
        ['8', 'GET', '/api/categories', '—', 'Danh mục không còn trong danh sách', '2'],
    ],
    [1.3, 2.4, 4.6, 6.2, 8.0, 2.6])
insert_before_anchor(t._tbl)

p = add_par('5.3.2. Kỹ thuật kiểm thử và điểm kiểm tra', 'Heading 3'); insert_before_anchor(p._p)
p = body(
    'Bộ request kiểm tra luồng hợp lệ của vòng đời danh mục và tính đúng của dữ liệu sau mỗi thao '
    'tác ghi. Các assertion kiểm tra đồng thời mã HTTP, cờ status và nội dung nghiệp vụ (tên, phí '
    'sàn) thay vì chỉ kiểm tra mã 200. Bước xóa ở cuối bảo đảm dữ liệu thử không tồn tại sau khi '
    'chạy. Các lớp không hợp lệ của tên và phi_san đã được thiết kế và kiểm thử ở mục 4.1; có thể '
    'bổ sung assertion âm vào collection ở giai đoạn sau.'
); insert_before_anchor(p._p)

p = add_par('5.3.3. Kết quả chạy thật', 'Heading 3'); insert_before_anchor(p._p)
p = caption('Bảng 5.3.2. Kết quả chạy collection CN-10'); insert_before_anchor(p._p)
t = add_table(
    ['STT', 'Request', 'HTTP', 'Thời gian (ms)', 'Assertion', 'Kết quả'],
    [
        ['1', '00 - Đăng nhập Quản lý', '200', '92', '3', 'Đạt'],
        ['2', '01 - GET danh sách danh mục', '200', '42', '3', 'Đạt'],
        ['3', '02 - POST tạo danh mục', '200', '111', '3', 'Đạt'],
        ['4', '03 - GET tìm id danh mục vừa tạo', '200', '52', '3', 'Đạt'],
        ['5', '04 - PUT cập nhật danh mục', '200', '127', '3', 'Đạt'],
        ['6', '05 - GET xác nhận đã cập nhật', '200', '54', '3', 'Đạt'],
        ['7', '06 - DELETE danh mục', '200', '101', '3', 'Đạt'],
        ['8', '07 - GET xác nhận đã xóa', '200', '52', '2', 'Đạt'],
        ['', 'Tổng', '8 × 200', '631', '23', '23/23 đạt'],
    ],
    [1.3, 9.0, 2.2, 3.4, 2.6, 3.6])
insert_before_anchor(t._tbl)

p = body(
    'Kết quả newman: 8/8 request đạt, 23/23 assertion đạt, 0 lỗi; tổng thời gian chạy 1.246 ms, '
    'thời gian phản hồi trung bình 78 ms (nhỏ nhất 42 ms, lớn nhất 127 ms). Request xóa ở bước 7 '
    'đã đưa cơ sở dữ liệu về trạng thái ban đầu.'
); insert_before_anchor(p._p)

# 5.4
p = add_par('5.4. Selenium IDE — kiểm thử luồng giỏ hàng cho CN-15', 'Heading 2'); insert_before_anchor(p._p)
p = add_par('5.4.1. Kịch bản kiểm thử', 'Heading 3'); insert_before_anchor(p._p)
p = body(
    'Kịch bản mô phỏng một khách hàng đăng nhập, thêm sản phẩm đầu tiên vào giỏ và mở giỏ hàng. '
    'Điểm kiểm tra không dùng số tuyệt đối của badge (vì giỏ có thể đã có sản phẩm từ dữ liệu '
    'seed) mà so sánh trước – sau, nhờ vậy kịch bản chạy lặp lại được.'
); insert_before_anchor(p._p)

p = caption('Bảng 5.4.1. Các bước chính của kịch bản Selenium IDE'); insert_before_anchor(p._p)
t = add_table(
    ['Bước', 'Lệnh Selenium IDE', 'Target', 'Giá trị', 'Kỳ vọng'],
    [
        ['1', 'open', '/', '—', 'Mở trang chủ'],
        ['2', 'click', 'id=hdrAuthBtn', '—', 'Mở modal đăng nhập'],
        ['3', 'waitForElementVisible', 'css=#authModal.show', '10 s', 'Modal hiển thị'],
        ['4', 'type', 'id=loginUsername, id=loginPass', 'khach1, 123456', 'Điền đúng tài khoản'],
        ['5', 'click', 'css=#formLogin button[type=submit]', '—', 'Đăng nhập thành công'],
        ['6', 'storeText', 'id=cartBadge', 'truoc', 'Ghi badge trước khi thêm'],
        ['7', 'executeScript', 'document.querySelector(".add-cart-btn").click()', '—',
         'Thêm sản phẩm đầu tiên'],
        ['8', 'storeText', 'id=cartBadge', 'sau', 'Ghi badge sau khi thêm'],
        ['9', 'assert', 'delta = sau − truoc', '1', 'Badge tăng đúng 1'],
        ['10', 'executeScript', 'openCart()', '—', 'Mở giỏ hàng'],
        ['11', 'waitForElementVisible', 'css=#cartOverlay.show', '5 s', 'Giỏ hàng hiển thị'],
        ['12', 'assertElementPresent', 'css=#cartItemsList', '—', 'Có danh sách món trong giỏ'],
    ],
    [1.4, 5.4, 8.2, 3.8, 6.0])
insert_before_anchor(t._tbl)

p = body(
    'Hai lệnh executeScript được dùng để bấm nút thêm vào giỏ và mở giỏ hàng, vì lưới sản phẩm '
    'được render lại sau khi phiên đăng nhập hoàn tất; cách này tránh lỗi phần tử bị thay thế '
    '(stale element) khi chạy headless. Các bước còn lại dùng lệnh chuẩn của Selenium IDE.'
); insert_before_anchor(p._p)

p = add_par('5.4.2. Kết quả chạy thật', 'Heading 3'); insert_before_anchor(p._p)
p = caption('Bảng 5.4.2. Kết quả chạy kịch bản Selenium IDE'); insert_before_anchor(p._p)
t = add_table(
    ['Hạng mục', 'Giá trị'],
    [
        ['Số test', '1'],
        ['Số lệnh', '20'],
        ['Điểm kiểm tra', '4 (2 assert, 1 wait overlay, 1 assert element)'],
        ['Kết quả', 'Pass'],
        ['Thời gian', '6.962 ms'],
        ['Trình duyệt', 'Chrome 158.0.8127.36 (headless)'],
    ],
    [8.0, 16.5])
insert_before_anchor(t._tbl)

p = body(
    'Kết quả: 1/1 test đạt. Badge giỏ hàng tăng đúng 1 đơn vị sau khi thêm, lớp show xuất hiện '
    'trên #cartOverlay và danh sách món trong giỏ được render. Kịch bản không kiểm tra các nhánh '
    'lỗi của giỏ hàng (số lượng vượt tồn kho, sản phẩm ngừng bán), vì các nhánh này đã có test '
    'case riêng ở Chương 4.'
); insert_before_anchor(p._p)

p = add_par('5.4.3. Nhận xét', 'Heading 3'); insert_before_anchor(p._p)
p = body(
    'Selenium IDE phù hợp với luồng giao diện ngắn, ổn định và cần minh họa trực quan; nhược điểm '
    'là phụ thuộc thời gian chờ và dễ lệch khi cấu trúc DOM thay đổi. Với các luồng dài hơn như '
    'checkout nhiều shop hoặc hủy đơn, nên dùng Playwright/pytest đã có sẵn trong dự án thay vì mở '
    'rộng file .side.'
); insert_before_anchor(p._p)

# 5.5
p = add_par('5.5. Chi tiết test case hộp đen của các chức năng được tự động hóa', 'Heading 2')
insert_before_anchor(p._p)
p = body(
    'Để tránh lặp lại cùng một bảng ở hai nơi, chi tiết 12 test case của CN-10 và 40 test case '
    'của CN-15 được chuyển từ Chương 4 về mục này. Chương 4 giữ bảng phân tích kỹ thuật và chỉ '
    'dẫn tới bảng tương ứng; mã test case, kết quả thực tế và Pass/Fail không thay đổi, nên tổng '
    '435 test case và kết quả 429 Pass / 6 Fail vẫn giữ nguyên.'
); insert_before_anchor(p._p)

set_par_text(cap_cn10, 'Bảng 5.5.1. Danh sách test case — CN-10 (12 TC)')
insert_before_anchor(cap_cn10._p)
insert_before_anchor(tbl_cn10)
set_par_text(cap_cn15, 'Bảng 5.5.2. Danh sách test case — CN-15 (40 TC: 30 từ pairwise, 10 bổ sung)')
insert_before_anchor(cap_cn15._p)
insert_before_anchor(tbl_cn15)

# 5.6
p = add_par('5.6. Đối chiếu tự động hóa với kết quả hộp đen', 'Heading 2'); insert_before_anchor(p._p)
p = caption('Bảng 5.6.1. Đối chiếu kết quả tự động hóa và hộp đen'); insert_before_anchor(p._p)
t = add_table(
    ['Chức năng', 'Kỹ thuật hộp đen', 'Số TC', 'Pass/Fail hộp đen', 'Kịch bản tự động', 'Kết quả tự động'],
    [
        ['CN-10', 'EP', '12', '12 / 0', 'Postman, 8 request', '23/23 assertion đạt'],
        ['CN-15', 'PW', '40', '39 / 1', 'Selenium IDE, 1 test', '4/4 điểm kiểm tra đạt'],
        ['Tổng', '—', '52', '51 / 1', '2 bộ', 'Đạt'],
    ],
    [3.2, 3.0, 2.0, 3.6, 7.5, 6.2])
insert_before_anchor(t._tbl)

p = body(
    'Kịch bản Selenium ở mục 5.4 kiểm tra luồng thêm sản phẩm vào giỏ nên không bao phủ TC-371 '
    '(cập nhật số lượng cho món không có trong giỏ). Vì vậy TC-371 vẫn giữ kết quả Fail và BUG-04 '
    'vẫn nằm trong Defect Report; phần tự động hóa không che lỗi và không làm thay đổi số liệu '
    '429 Pass / 6 Fail của báo cáo.'
); insert_before_anchor(p._p)

# 5.7
p = add_par('5.7. Hạn chế của phần tự động hóa', 'Heading 2'); insert_before_anchor(p._p)
for text in [
    'Mới bao phủ 2/21 chức năng; các luồng dài như checkout nhiều shop, hủy đơn và phân quyền '
    'chưa được tự động hóa.',
    'Collection Postman hiện kiểm tra luồng hợp lệ; chưa có assertion cho dữ liệu sai (tên rỗng, '
    'tên trùng, phi_san ngoài [0,50]).',
    'Selenium IDE phụ thuộc cấu trúc DOM và thời gian chờ, không phù hợp để mở rộng cho toàn bộ '
    'bộ test.',
    'Kết quả chạy trên môi trường local với dữ liệu seed, chưa chạy trong CI và chưa có báo cáo '
    'JUnit/HTML tự động.',
    'Hướng mở rộng: đưa newman và Playwright vào CI, bổ sung assertion âm cho API và tách dữ '
    'liệu test khỏi dữ liệu seed.',
]:
    bp = bullet(text)
    insert_before_anchor(bp._p)

# ----------------------------------------------------------------- 5. Ket thuc Chuong 5 bang section break landscape
end_sect = add_par('', 'Normal')
insert_before_anchor(end_sect._p)
pPr = end_sect._p.get_or_add_pPr()
pPr.append(copy.deepcopy(_sect_src))

doc.save(DST)
print('SAVED', DST)
print('paragraphs', len(doc.paragraphs), 'tables', len(doc.tables))
