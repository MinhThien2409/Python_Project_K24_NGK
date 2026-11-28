# -*- coding: utf-8 -*-
"""Chen anh minh hoa vao file rieng Chuong 5 (v13) theo kieu 2 file mau.

File mau tham khao:
  * Kiem_thu_API_dang_nhap_v4.docx -> bang 2 cot: "Anh chup Postman" | anh.
  * [studocu.com] ... Đĩa Than.pdf  -> anh can giua, co chu thich ben duoi.

Mac dinh script KHONG ghi de file goc; no tao file ..._co_anh.docx.
Chay lai se tu dong xoa cac anh/caption do chinh script nay chen truoc do
(de test tay nhieu lan khong bi nhan anh).

Ví dụ:
  .venv\\Scripts\\python.exe auto_report_tests\\insert_ch5_images.py --list
  .venv\\Scripts\\python.exe auto_report_tests\\insert_ch5_images.py --auto --dry-run
  .venv\\Scripts\\python.exe auto_report_tests\\insert_ch5_images.py --auto --mode table --pdf
  .venv\\Scripts\\python.exe auto_report_tests\\insert_ch5_images.py ^
      --item "selenium|auto_report_tests\\selenium_shots\\anh.png|Hình 5.4.1. Giao diện giỏ hàng"
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

REPO = Path(__file__).resolve().parent.parent
DEFAULT_SRC = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_tu_dong.docx')
DEFAULT_OUT = Path(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_co_anh.docx')
DEFAULT_SELENIUM_DIR = REPO / 'auto_report_tests' / 'selenium_shots'

# Dinh danh vi tri chen bang doan van dau tien tim thay trong Chuong 5.
ANCHORS = {
    'postman': 'Kết quả newman: 8/8 request đạt',
    'selenium': 'Kết quả: 1/1 test đạt',
    'script': 'Hai lệnh executeScript',
    'env': 'Lệnh chạy Selenium IDE:',
}
CAPTION_PREFIX = {
    'postman': '5.3',
    'selenium': '5.4',
    'script': '5.4',
    'env': '5.2',
}

STYLE_IMG = 'Ch5_AnhMinhHoa'
STYLE_CAP = 'Ch5_ChuThichAnh'
IMG_MARK = 'data_ch5_img'


def normalize(value):
    return re.sub(r'\s+', ' ', value or '').strip()


def ensure_styles(doc):
    """Tao 2 style rieng de lan sau biet ma xoa anh da chen."""
    specs = {
        STYLE_IMG: (11, False),
        STYLE_CAP: (10, True),
    }
    for name, (size, italic) in specs.items():
        try:
            style = doc.styles[name]
        except KeyError:
            style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            style.base_style = doc.styles['Normal']
        style.font.size = Pt(size)
        style.font.italic = italic
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        style.paragraph_format.space_before = Pt(6)
        style.paragraph_format.space_after = Pt(6)
    return specs


def purge_previous(doc):
    """Xoa anh/caption do chinh script nay chen o lan truoc (idempotent)."""
    removed_p = removed_t = 0
    for p in list(doc.paragraphs):
        if p.style.name in (STYLE_IMG, STYLE_CAP):
            p._element.getparent().remove(p._element)
            removed_p += 1
    for tbl in list(doc.tables):
        marked = tbl._tbl.get(IMG_MARK) == '1'
        sample_like = (len(tbl.rows) == 1 and len(tbl.columns) == 2
                       and tbl.cell(0, 0).text.strip().startswith('Ảnh chụp ')
                       and tbl._tbl.findall('.//' + qn('w:drawing')))
        if marked or sample_like:
            tbl._tbl.getparent().remove(tbl._tbl)
            removed_t += 1
    return removed_p, removed_t


def find_anchor(doc, key):
    """key co the la ten goi tat (postman, selenium, ...) hoac doan van bat dau."""
    wanted = ANCHORS.get(key, key)
    if not wanted:
        raise ValueError('Anchor rong: %r' % key)
    for p in doc.paragraphs:
        if normalize(p.text).startswith(normalize(wanted)):
            return p
    raise ValueError('Khong tim thay doan neo: %r' % wanted)


def caption_runs(par, caption):
    """In dam phan 'Hình 5.4.1.', in nghieng phan mo ta."""
    m = re.match(r'^(Hình\s*[\d.]+[.)]?\s*)', caption)
    if m:
        r1 = par.add_run(m.group(1))
        r1.bold = True
        r1.italic = True
        r2 = par.add_run(caption[m.end():])
        r2.italic = True
    else:
        r = par.add_run(caption)
        r.italic = True


def insert_caption(doc, after_el, caption):
    cap = doc.add_paragraph(style=STYLE_CAP)
    caption_runs(cap, caption)
    after_el.addnext(cap._p)
    return cap._p


def insert_image_paragraph(doc, after_el, image, width_cm):
    pic = doc.add_paragraph(style=STYLE_IMG)
    pic.paragraph_format.keep_with_next = True
    pic.add_run().add_picture(str(image), width=Cm(width_cm))
    after_el.addnext(pic._p)
    return pic._p


def insert_sample_table(doc, after_el, image, width_cm, label, caption, with_caption=True):
    """Kieu Kiem_thu_API_dang_nhap_v4: nhan trai | anh phai."""
    table = doc.add_table(rows=1, cols=2)
    table.autofit = False
    if 'Table Grid' in [s.name for s in doc.styles]:
        table.style = 'Table Grid'
    table._tbl.set(IMG_MARK, '1')
    label_cell, img_cell = table.rows[0].cells
    label_cell.width = Cm(3.2)
    img_cell.width = Cm(width_cm)
    table.columns[0].width = Cm(3.2)
    table.columns[1].width = Cm(width_cm)

    lp = label_cell.paragraphs[0]
    lp.paragraph_format.space_after = Pt(0)
    lr = lp.add_run(label)
    lr.bold = True
    lr.font.size = Pt(10)

    ip = img_cell.paragraphs[0]
    ip.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ip.paragraph_format.space_after = Pt(0)
    ip.add_run().add_picture(str(image), width=Cm(width_cm))

    after_el.addnext(table._tbl)
    if with_caption:
        return insert_caption(doc, table._tbl, caption)
    return table._tbl


def build_plan(args):
    """Tra ve list (anchor_key, image_path, caption, label)."""
    plan = []
    if args.auto:
        shot_dirs = [
            ('selenium', args.selenium_dir, 'Hình 5.4.%d. Ảnh chụp Selenium IDE'),
            ('postman', args.postman_dir, 'Hình 5.3.%d. Ảnh chụp Postman'),
        ]
        for key, folder, cap_tpl in shot_dirs:
            if not folder:
                continue
            images = sorted(folder.glob('*.png')) + sorted(folder.glob('*.jpg'))
            if not images:
                continue
            for n, image in enumerate(images, 1):
                plan.append((key, image, cap_tpl % n, 'Ảnh chụp Selenium IDE'
                             if key == 'selenium' else 'Ảnh chụp Postman'))

    for raw in args.item:
        parts = raw.split('|', 2)
        if len(parts) < 2:
            raise ValueError('--item phải có dạng ANCHOR|ĐƯỜNG_DẢNH|CHÚ_THÍCH')
        key, image = parts[0].strip(), Path(parts[1].strip()).expanduser()
        caption = parts[2].strip() if len(parts) == 3 else 'Hình 5.x. Ảnh minh họa'
        plan.append((key, image, caption, 'Ảnh chụp'))
    return plan


def export_pdf(docx_path, pdf_path):
    ps1 = REPO / 'auto_report_tests' / 'export_docx_pdf.ps1'
    if not ps1.exists():
        print('KHONG export PDF: thieu %s' % ps1, file=sys.stderr)
        return False
    cmd = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ps1),
           '-Docx', str(docx_path), '-Pdf', str(pdf_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(proc.stdout.strip())
    if proc.returncode != 0:
        print(proc.stderr.strip(), file=sys.stderr)
    return proc.returncode == 0


def main():
    ap = argparse.ArgumentParser(description='Chèn ảnh minh họa vào Chương 5 riêng (v13).')
    ap.add_argument('--src', type=Path, default=DEFAULT_SRC, help='file Word nguồn')
    ap.add_argument('--out', type=Path, default=DEFAULT_OUT, help='file Word đích (không ghi đè nguồn)')
    ap.add_argument('--list', action='store_true', help='liệt kê điểm neo và ảnh có sẵn rồi thoát')
    ap.add_argument('--auto', action='store_true', help='tự lấy ảnh trong thư mục mặc định')
    ap.add_argument('--selenium-dir', type=Path, default=DEFAULT_SELENIUM_DIR)
    ap.add_argument('--postman-dir', type=Path, default=None,
                    help='thư mục ảnh chụp Postman (nếu có)')
    ap.add_argument('--item', action='append', default=[],
                    metavar='ANCHOR|ẢNH|CHÚ_THÍCH', help='chèn 1 ảnh theo ý bạn (lặp được)')
    ap.add_argument('--mode', choices=('caption', 'table'), default='caption',
                    help='caption = ảnh căn giữa + chú thích; table = kiểu file mẫu API')
    ap.add_argument('--width', type=float, default=16.5, help='chiều rộng ảnh (cm), mặc định 16.5')
    ap.add_argument('--dry-run', action='store_true', help='chỉ in kế hoạch, không ghi file')
    ap.add_argument('--pdf', action='store_true', help='xuất thêm PDF kiểm chứng')
    args = ap.parse_args()

    if args.list:
        print('=== DIEM NEO ===')
        for key, text in ANCHORS.items():
            print('  %-9s %s' % (key, text))
        print('=== ANH CO SAN ===')
        images = list(DEFAULT_SELENIUM_DIR.glob('*.png')) + list(DEFAULT_SELENIUM_DIR.glob('*.jpg'))
        for image in images:
            print('  ', image.name)
        if not images:
            print('  (khong co)')
        return

    if not args.src.exists():
        sys.exit('Không thấy file nguồn: %s' % args.src)

    plan = build_plan(args)
    if not plan:
        print('Không có ảnh để chèn. Dùng --auto hoặc --item ...')
        ap.print_help()
        return

    print('=== KE HOACH CHEN ANH ===')
    for key, image, caption, label in plan:
        exists = 'OK' if image.exists() else 'THIEU'
        print('  [%-8s] %-5s %s' % (key, exists, image.name))
        print('             %s' % caption)
    if args.dry_run:
        return

    missing = [p for _, p, _, _ in plan if not p.exists()]
    if missing:
        sys.exit('Thiếu ảnh: %s' % ', '.join(str(p) for p in missing))

    doc = Document(str(args.src))
    ensure_styles(doc)
    rp, rt = purge_previous(doc)
    print('Da xoa lan chen cu: %d doan, %d bang' % (rp, rt))

    last_el = {}
    inserted = 0
    for key, image, caption, label in plan:
        anchor = find_anchor(doc, key)
        after = last_el.get(key, anchor._p)
        if args.mode == 'table':
            after = insert_sample_table(doc, after, image, args.width, label, caption)
        else:
            after = insert_image_paragraph(doc, after, image, args.width)
            after = insert_caption(doc, after, caption)
        last_el[key] = after
        inserted += 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(args.out))

    check = Document(str(args.out))
    print('\n=== KET QUA ===')
    print('File     :', args.out)
    print('Anh chen :', inserted, '| inline_shapes:', len(check.inline_shapes))
    print('Doan     :', len(check.paragraphs), '| bang:', len(check.tables))
    for p in check.paragraphs:
        if p.style.name == STYLE_CAP:
            print('  ', p.text)

    if args.pdf:
        pdf = args.out.with_suffix('.pdf')
        if export_pdf(args.out, pdf):
            print('PDF      :', pdf)


if __name__ == '__main__':
    main()
