import re
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v12.docx'
d = Document(SRC)

def all_paragraphs(doc):
    for child in doc.element.body.iterchildren():
        if child.tag.endswith('}p'):
            yield Paragraph(child, doc)
        elif child.tag.endswith('}tbl'):
            t = Table(child, doc)
            for row in t.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        yield p

pats = [
    r'Chương\s*[5-7]', r'chương\s*[5-7]',
    r'mục\s*[5-7]\.', r'Mục\s*[5-7]\.',
    r'Bảng\s*4\.1\.[456]', r'Bảng\s*4\.6\.16', r'Bảng\s*5\.', r'Bảng\s*6\.', r'Bảng\s*7\.',
    r'Hình\s*[5-7]\.',
]
seen = 0
for i, p in enumerate(all_paragraphs(d)):
    t = p.text.strip()
    if not t:
        continue
    for pat in pats:
        if re.search(pat, t):
            print(i, '|', p.style.name, '|', t[:220])
            seen += 1
            break
print('TOTAL matches:', seen)
