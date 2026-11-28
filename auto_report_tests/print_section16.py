from docx import Document

d = Document(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13.docx')
for i, p in enumerate(d.paragraphs):
    t = p.text.strip()
    if 'trình bày' in t or t.startswith('1.6'):
        print(i, '|', p.style.name, '|', t[:130])
