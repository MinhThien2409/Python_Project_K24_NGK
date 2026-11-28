# -*- coding: utf-8 -*-
"""Tach rieng Chuong 5 cua v13 thanh mot file độc lập.

Giữ nguyên nội dung 5.1 - 5.7, bảng biểu và định dạng; bỏ phần còn lại của báo cáo.
"""
import copy
import shutil

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13.docx'
DST = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13_Chuong5_tu_dong.docx'

shutil.copyfile(SRC, DST)
doc = Document(DST)
body = doc.element.body
children = list(body.iterchildren())

start_el = None
end_el = None
for ch in children:
    if not ch.tag.endswith('}p'):
        continue
    texts = ''.join(t.text or '' for t in ch.iter(qn('w:t')))
    if start_el is None and texts.strip() == 'CHƯƠNG 5: KIỂM THỬ TỰ ĐỘNG VỚI SELENIUM IDE VÀ POSTMAN':
        start_el = ch
    elif start_el is not None and texts.strip() == 'CHƯƠNG 6: KIỂM THỬ HỘP TRẮNG':
        end_el = ch
        break

assert start_el is not None and end_el is not None, 'Khong tim thay moc Chuong 5 / Chuong 6'

i_start = children.index(start_el)
i_end = children.index(end_el)
keep = children[i_start:i_end]

# Tach sectPr cua section Chuong 5 (doan cuoi Chuong 5) de lam sectPr body
sect_from_par = None
last = keep[-1]
if last.tag.endswith('}p'):
    pPr = last.find(qn('w:pPr'))
    if pPr is not None:
        s = pPr.find(qn('w:sectPr'))
        if s is not None:
            sect_from_par = copy.deepcopy(s)
            keep = keep[:-1]

assert sect_from_par is not None, 'Khong tim thay sectPr cuoi Chuong 5'

body_sect = body.find(qn('w:sectPr'))
assert body_sect is not None

for ch in children:
    if ch is body_sect:
        continue
    if any(ch is k for k in keep):
        continue
    body.remove(ch)

# Thay sectPr body bang ban landscape cua Chuong 5
body.remove(body_sect)
body.append(copy.deepcopy(sect_from_par))

# Lap lai dong tieu de khi bang bi ngat trang
for tbl in doc.tables:
    tr = tbl.rows[0]._tr
    trPr = tr.get_or_add_trPr()
    if trPr.find(qn('w:tblHeader')) is None:
        flag = trPr.makeelement(qn('w:tblHeader'), {})
        trPr.append(flag)

# Thong tin tai lieu
cp = doc.core_properties
cp.title = 'Báo cáo kiểm thử phần mềm — Chương 5: Kiểm thử tự động với Selenium IDE và Postman'
cp.subject = 'Tài liệu tách riêng từ Báo cáo kiểm thử phần mềm v13 — Hệ thống thương mại điện tử Pobby'
cp.keywords = 'kiểm thử tự động, Postman, Selenium IDE, CN-10, CN-15'

# Dong ghi chu o dau file
note = doc.add_paragraph()
r = note.add_run('Tài liệu tách riêng — trích Chương 5 của Báo cáo kiểm thử phần mềm v13 '
                 '(Hệ thống thương mại điện tử Pobby)')
r.italic = True
r.font.size = Pt(10)
r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
note.alignment = WD_ALIGN_PARAGRAPH.CENTER
note.paragraph_format.space_after = Pt(14)
start_el.addprevious(note._p)

doc.save(DST)
print('SAVED', DST)
print('paragraphs', len(doc.paragraphs), 'tables', len(doc.tables))
print('sections', len(doc.sections), 'orientation', doc.sections[0].orientation)
