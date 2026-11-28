from docx import Document

d = Document(r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13.docx')
for i, s in enumerate(d.sections):
    print('--- section', i, s.orientation)
    for name, part in (('header', s.header), ('footer', s.footer)):
        txt = ' | '.join(p.text for p in part.paragraphs if p.text.strip())
        print(' ', name, 'linked=', part.is_linked_to_previous, '|', txt[:120])
        print('    xml fields:', part._element.xml.count('fldChar'), 'instr:', part._element.xml.count('instrText'))
