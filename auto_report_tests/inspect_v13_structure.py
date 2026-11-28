from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v12.docx'
d = Document(SRC)
items = []
for child in d.element.body.iterchildren():
    if child.tag.endswith('}p'):
        items.append(('p', Paragraph(child, d)))
    elif child.tag.endswith('}tbl'):
        items.append(('t', Table(child, d)))

targets = ['CN-10 —', 'CN-03 —', 'CN-15 —']
for tgt in targets:
    start = None
    for i, (k, o) in enumerate(items):
        if k == 'p' and o.style.name == 'Heading 3' and o.text.strip().startswith(tgt):
            start = i
            break
    print('=' * 80)
    print('TARGET', tgt, 'at', start)
    if start is None:
        continue
    for k, o in items[start:start + 20]:
        if k == 'p':
            print('P', repr(o.style.name), '|', o.text.strip()[:130])
        else:
            print('TABLE rows=%d cols=%d' % (len(o.rows), len(o.columns)))
            for r in o.rows[:3]:
                print('   ', [c.text.strip()[:26] for c in r.cells])
