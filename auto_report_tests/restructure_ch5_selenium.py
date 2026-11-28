# -*- coding: utf-8 -*-
"""Dung lai muc 5.3/5.4 cua file Chương 5 rieng theo 2 file mau.

- 5.3 (Postman): them 8 bang case 2 cot kieu Kiem_thu_API_dang_nhap_v4,
  dong cuoi "Ảnh chụp Postman" de trong.
- 5.4 (Selenium): danh sach tinh huong + bang tong hop 7 cot kieu
  «Bán đĩa than»; phan anh chung cua Selenium cung dung kieu do
  (tieu de tinh huong -> gach dau dong -> o anh), KHONG dung bang 2 cot.
- Giu nguyen 5.1, 5.2, 5.5, 5.6, 5.7 va cac bang cu 5.4.1/5.4.2.
- Khong ghi de file nguon; xuat ra ..._cau_truc_mau.docx.
"""
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SRC = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_tu_dong.docx')
OUT = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_cau_truc_mau.docx')


def ptext(el):
    return ''.join(t.text or '' for t in el.iter(qn('w:t'))).strip()


def find_par(doc, prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise ValueError('Khong tim thay doan: %s' % prefix)


def set_text(par, text):
    """Thay text ma van giu style cua doan."""
    for r in list(par.runs):
        r._element.getparent().remove(r._element)
    par.add_run(text)


def move_before(anchor_el, elements):
    """Dua cac element vua tao tu cuoi body len truoc anchor, dung thu tu."""
    for el in elements:
        anchor_el.addprevious(el)


def add_par(doc, text, style=None, italic=False, size=10.5, color=None,
            bold=False, space_after=6, keep_next=False):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    r = p.add_run(text)
    if not (style and style.startswith('Heading')):
        r.italic = italic
        r.bold = bold
        r.font.size = Pt(size)
        if color:
            r.font.color.rgb = RGBColor(*color)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.keep_with_next = keep_next
    return p._p


def set_cell(cell, text, bold=False, size=9, italic=False, color=None, center=False):
    cell.text = ''
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = RGBColor(*color)


def make_table(doc, header, rows, widths, size=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Table Grid'
    t.autofit = False
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)
        set_cell(t.rows[0].cells[i], header[i], bold=True, size=size)
        t.rows[0].cells[i].width = Cm(widths[i])
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            set_cell(cells[i], str(val), size=size)
            cells[i].width = Cm(widths[i])
    return t


def add_api_case_table(doc, caption, case_name, rows, img_label):
    """Bang 2 cot kieu Kiem_thu_API_dang_nhap_v4, dong anh de trong."""
    els = [add_par(doc, caption, italic=True, size=10.5)]
    t = doc.add_table(rows=0, cols=2)
    t.style = 'Table Grid'
    t.autofit = False
    t.columns[0].width = Cm(4.2)
    t.columns[1].width = Cm(21.5)
    for label, value in rows:
        cells = t.add_row().cells
        set_cell(cells[0], label, bold=True, size=9)
        set_cell(cells[1], value, size=9)
        cells[0].width = Cm(4.2)
        cells[1].width = Cm(21.5)
    img_cells = t.add_row().cells
    set_cell(img_cells[0], img_label, bold=True, size=9)
    set_cell(img_cells[1], '[ Dán ảnh tại đây ]', italic=True, size=10,
             color=(0x80, 0x80, 0x80), center=True)
    img_cells[0].width = Cm(4.2)
    img_cells[1].width = Cm(21.5)
    row = t.rows[-1]
    row.height = Cm(8)
    row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
    els.append(t._tbl)
    return els


def add_selenium_shot(doc, figure_no, title, bullets):
    """Kieu «Bán đĩa than': tieu de + gach dau dong + o anh + chu thich."""
    els = [add_par(doc, title, style='Heading 4', space_after=2, keep_next=True)]
    for i, line in enumerate(bullets):
        els.append(add_par(doc, line, style='List Bullet', size=10.5,
                           space_after=2, keep_next=(i < len(bullets) - 1)))
    t = doc.add_table(rows=1, cols=1)
    t.style = 'Table Grid'
    t.autofit = False
    t.columns[0].width = Cm(25.7)
    cell = t.cell(0, 0)
    set_cell(cell, '[ Dán ảnh chụp tại đây ]', italic=True, size=10,
             color=(0x80, 0x80, 0x80), center=True)
    cell.width = Cm(25.7)
    t.rows[0].height = Cm(8)
    t.rows[0].height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
    els.append(t._tbl)
    els.append(add_par(doc, 'Hình 5.4.%d. %s' % (figure_no, title),
                       italic=True, size=10.5, space_after=10))
    return els


SCENARIOS = [
    {
        'id': 'S1',
        'tc': 'TC-350 (một phần)',
        'name': 'Đăng nhập Customer và kiểm phiên',
        'data': 'tendangnhap = khach1; mat_khau = 123456',
        'expect': 'Đăng nhập thành công, phiên được khôi phục, lưới sản phẩm render đầy đủ.',
        'actual': 'waitForElementVisible #hdrAuthBtn → click #authModal.show → type + submit; modal đóng, .add-cart-btn hiển thị.',
        'result': 'Pass',
        'bullets': [
            'Kiểm tra điền đúng tài khoản khach1 / 123456 và bấm Đăng nhập.',
            'Kiểm tra phiên được khôi phục và lưới sản phẩm hiển thị.',
        ],
    },
    {
        'id': 'S2',
        'tc': 'TC-350 (một phần)',
        'name': 'Thêm sản phẩm đầu tiên vào giỏ',
        'data': 'Nút .add-cart-btn đầu tiên trên lưới sản phẩm; số lượng mặc định = 1',
        'expect': 'Yêu cầu thêm vào giỏ được gửi và có thông báo "Đã thêm vào giỏ hàng!".',
        'actual': 'executeScript bấm .add-cart-btn; assert clickResult = "ok" (điểm kiểm tra 1/4).',
        'result': 'Pass',
        'bullets': [
            'Kiểm tra bấm nút thêm vào giỏ của sản phẩm đầu tiên.',
            'Kiểm tra thông báo "Đã thêm vào giỏ hàng!" xuất hiện.',
        ],
    },
    {
        'id': 'S3',
        'tc': 'TC-350 (một phần)',
        'name': 'Badge giỏ hàng tăng đúng 1 đơn vị',
        'data': 'storeText #cartBadge trước và sau khi thêm; delta = sau − trước',
        'expect': 'delta = 1 (không dùng số tuyệt đối của badge).',
        'actual': 'executeScript trích số liệu và assert delta = 1 (điểm kiểm tra 2/4).',
        'result': 'Pass',
        'bullets': [
            'Kiểm tra số badge trước và sau khi thêm sản phẩm.',
            'Kiểm tra hiệu số delta = 1.',
        ],
    },
    {
        'id': 'S4',
        'tc': 'TC-350 (một phần)',
        'name': 'Mở giỏ hàng và kiểm danh sách món',
        'data': 'executeScript openCart(); #cartOverlay; #cartItemsList',
        'expect': 'Lớp show xuất hiện trên #cartOverlay và danh sách món được render.',
        'actual': 'waitForElementVisible #cartOverlay.show + assertElementPresent #cartItemsList (điểm kiểm tra 3/4, 4/4).',
        'result': 'Pass',
        'bullets': [
            'Kiểm tra mở giỏ hàng bằng lệnh openCart().',
            'Kiểm tra overlay hiển thị và danh sách món trong giỏ có nội dung.',
        ],
    },
    {
        'id': 'S5',
        'tc': 'TC-371',
        'name': 'Cập nhật số lượng món không có trong giỏ',
        'data': 'Sản phẩm không tồn tại trong giỏ; số lượng mới bất kỳ',
        'expect': 'status = false; "Không tìm thấy sản phẩm trong giỏ!".',
        'actual': 'status = false; message = "Lỗi cập nhật!" (DAO UPDATE 0 dòng) — BUG-04. Tình huống này nằm ngoài kịch bản Selenium IDE, giữ nguyên kết quả Fail của hộp đen.',
        'result': 'Fail — BUG-04 (ngoài automation)',
        'bullets': [
            'Đối chiếu cập nhật số lượng cho món không có trong giỏ.',
            'Kiểm tra thông báo lỗi thực tế là "Lỗi cập nhật!" (BUG-04) — Fail.',
        ],
    },
]

POSTMAN_CASES = [
    ('00 - Đăng nhập Quản lý', 'POST {{baseUrl}}/api/dang-nhap',
     'raw JSON: {"tendangnhap": "quanly1", "mat_khau": "123456"}',
     'HTTP 200; status = true; ten_vai_tro = "Quản lý".', '3/3 assertion đạt'),
    ('01 - GET danh sách danh mục', 'GET {{baseUrl}}/api/categories',
     'Không có body.',
     'HTTP 200; status = true; data là mảng và có danh mục seed.', '3/3 assertion đạt'),
    ('02 - POST tạo danh mục', 'POST {{baseUrl}}/api/categories',
     'raw JSON: {"name": "{{ten_danh_muc}}", "phi_san": 5}',
     'HTTP 200; status = true; tên danh mục được tạo theo timestamp.', '3/3 assertion đạt'),
    ('03 - GET tìm id danh mục vừa tạo', 'GET {{baseUrl}}/api/categories',
     'Không có body; lọc theo {{ten_danh_muc}}.',
     'HTTP 200; tìm thấy danh mục và lưu {{category_id}}.', '3/3 assertion đạt'),
    ('04 - PUT cập nhật danh mục', 'PUT {{baseUrl}}/api/categories/{{category_id}}',
     'raw JSON: {"name": "{{ten_danh_muc_moi}}", "phi_san": 7}',
     'HTTP 200; status = true; message chứa "cập nhật".', '3/3 assertion đạt'),
    ('05 - GET xác nhận đã cập nhật', 'GET {{baseUrl}}/api/categories',
     'Không có body; lọc theo {{ten_danh_muc_moi}}.',
     'HTTP 200; danh mục mới với phi_san = 7 tồn tại.', '3/3 assertion đạt'),
    ('06 - DELETE danh mục', 'DELETE {{baseUrl}}/api/categories/{{category_id}}',
     'Không có body.',
     'HTTP 200; status = true; message chứa "xóa danh mục".', '3/3 assertion đạt'),
    ('07 - GET xác nhận đã xóa', 'GET {{baseUrl}}/api/categories',
     'Không có body; lọc theo {{ten_danh_muc_moi}}.',
     'HTTP 200; không còn danh mục vừa xóa (trạng thái seed được khôi phục).', '2/2 assertion đạt'),
]


def main():
    if not SRC.exists():
        sys.exit('Khong thay file nguon: %s' % SRC)

    doc = Document(str(SRC))
    for p in doc.paragraphs:
        if p.text.strip().startswith('5.3.4. Chi tiết request'):
            sys.exit('File nguon da duoc cau truc hoa. Hay chay lai tu file Ch5 goc.')

    caption_steps = find_par(doc, 'Bảng 5.4.1.')
    head_selenium = find_par(doc, '5.4. Selenium IDE')
    note_review = find_par(doc, '5.4.3. Nhận xét')
    set_text(note_review, '5.4.5. Nhận xét')

    # ---------- 5.4.1: danh sach tinh huong kieu Bán đĩa than ----------
    intro = add_par(doc,
        'Các tình huống dưới đây được trình bày theo mẫu báo cáo: nêu ngắn tình huống, '
        'kèm ảnh chụp tương ứng. Kịch bản Selenium IDE bao phủ S1–S4; S5 là tình huống '
        'lỗi đối chiếu, giữ nguyên Fail/BUG-04.',
        size=10.5, keep_next=True)
    sel_bullets = [intro]
    # TC-371/S5 khong duoc Selenium IDE bao phu: khong dua vao danh sach bullet.
    bullet_scenarios = [s for s in SCENARIOS if s['result'] == 'Pass']
    for i, s in enumerate(bullet_scenarios):
        name = s['name'][0].lower() + s['name'][1:]
        sel_bullets.append(add_par(doc,
            'Kiểm tra %s — %s.' % (name, s['tc']),
            style='List Bullet', size=10.5, space_after=2,
            keep_next=(i < len(bullet_scenarios) - 1)))
    move_before(caption_steps._p, sel_bullets)

    # ---------- 5.3.4: khung anh Postman kieu Kiem_thu_API_dang_nhap_v4 ----------
    post_els = [
        add_par(doc, '5.3.4. Chi tiết request và vị trí dán ảnh',
                style='Heading 3', space_after=4),
        add_par(doc,
                'Mỗi request trong collection được trình bày theo mẫu kiểm thử API: '
                'thông tin request, kết quả mong muốn/thực tế và dòng cuối để dán '
                'ảnh chụp Postman. Cả 8 request đều đạt, 23/23 assertion đạt.',
                size=10.5, keep_next=True),
    ]
    for n, (name, request, body, expect, actual) in enumerate(POSTMAN_CASES, 1):
        post_els += add_api_case_table(
            doc,
            'Bảng 5.3.4.%d. Case %d — %s' % (n, n, name),
            name,
            [
                ('Case', 'Case %d: %s' % (n, name)),
                ('Request', request),
                ('Body / Tham số', body),
                ('Mong đợi', expect),
                ('Kết quả thực tế', '☑ Pass — HTTP 200; %s' % actual),
            ],
            'Ảnh chụp Postman')
    move_before(head_selenium._p, post_els)

    # ---------- 5.4.3 bang tong hop + 5.4.4 o anh kieu Bán đĩa than ----------
    sel_els = [
        add_par(doc, '5.4.3. Bảng tổng hợp theo tình huống',
                style='Heading 3', space_after=4),
        add_par(doc, 'Bảng 5.4.3. Tổng hợp tình huống kiểm thử Selenium IDE — CN-15',
                italic=True, size=10.5),
    ]
    rows = [[s['id'], s['tc'], s['name'], s['data'], s['expect'], s['actual'], s['result']]
            for s in SCENARIOS]
    summary = make_table(doc,
        ['Test scenario #', 'Test case', 'Mô tả', 'Dữ liệu test',
         'Kết quả mong muốn', 'Kết quả xảy ra', 'Pass/Fail'],
        rows,
        [1.9, 2.7, 3.8, 4.1, 4.6, 5.2, 3.4], size=8.5)
    sel_els.append(summary._tbl)

    sel_els.append(add_par(doc, '5.4.4. Ảnh chụp màn hình',
                           style='Heading 3', space_after=4))
    sel_els.append(add_par(doc,
        'Ảnh được đặt ngay sau các bước kiểm tra của từng tình huống, theo mẫu '
        'chương Selenium IDE của báo cáo «Website bán đĩa than».',
        size=10.5))
    for n, s in enumerate(SCENARIOS, 1):
        sel_els += add_selenium_shot(
            doc, n, '%s — %s (%s)' % (s['id'], s['name'], s['tc']), s['bullets'])
    move_before(note_review._p, sel_els)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))

    check = Document(str(OUT))
    print('SAVED:', OUT)
    print('paragraphs:', len(check.paragraphs), 'tables:', len(check.tables))
    for prefix in ('5.3.', '5.4.'):
        for p in check.paragraphs:
            if p.text.strip().startswith(prefix) and p.style.name.startswith('Heading'):
                print('  ', p.text)
    print('Bang 5.3.4.x:', sum(1 for p in check.paragraphs
                               if p.text.strip().startswith('Bảng 5.3.4.')))
    print('Hinh 5.4.x  :', sum(1 for p in check.paragraphs
                               if p.text.strip().startswith('Hình 5.4.')))
    print('O anh Postman:', sum(1 for t in check.tables
                                if any('Ảnh chụp Postman' in c.text
                                       for r in t.rows for c in r.cells)))
    print('O anh Selenium:', sum(1 for t in check.tables
                                 if len(t.columns) == 1
                                 and any('Dán ảnh chụp' in c.text
                                         for r in t.rows for c in r.cells)))


if __name__ == '__main__':
    main()
