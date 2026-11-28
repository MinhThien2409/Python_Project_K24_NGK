from docx import Document
from docx.oxml.ns import qn

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v12.docx'
d = Document(SRC)
body = d.element.body

print('Total body children:', len(list(body.iterchildren())))
for i, p in enumerate(d.paragraphs):
    pPr = p._p.pPr
    has_sect = pPr is not None and pPr.find(qn('w:sectPr')) is not None
    pbb = p.paragraph_format.page_break_before
    if has_sect:
        sect = pPr.find(qn('w:sectPr'))
        typ = sect.find(qn('w:type'))
        print('SECTPR in paragraph', i, '| text=', repr(p.text[:50]), '| type=', typ.get(qn('w:val')) if typ is not None else 'default')
    if pbb:
        print('PAGEBREAKBEFORE paragraph', i, '|', repr(p.text[:60]), '| style=', p.style.name)
