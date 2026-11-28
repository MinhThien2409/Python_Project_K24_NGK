from docx import Document

d = Document(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13.docx')
for p in d.paragraphs:
    t = p.text
    if '–5.' in t or '– 5.' in t or '6.2–' in t:
        print(repr(t[:220]))
