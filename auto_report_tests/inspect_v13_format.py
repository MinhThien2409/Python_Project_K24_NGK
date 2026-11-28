from docx import Document
from docx.shared import Pt

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v12.docx'
d = Document(SRC)

def dump_par(i):
    p = d.paragraphs[i]
    print('--- P%d style=%s align=%s' % (i, p.style.name, p.alignment))
    print('   text:', p.text[:80])
    pf = p.paragraph_format
    print('   spacing before=%s after=%s line=%s first_indent=%s left=%s' % (
        pf.space_before, pf.space_after, pf.line_spacing, pf.first_line_indent, pf.left_indent))
    for r in p.runs[:3]:
        print('   run:', repr(r.text[:40]), 'bold=', r.bold, 'italic=', r.italic,
              'font=', r.font.name, 'size=', r.font.size, 'color=', r.font.color.rgb if r.font.color and r.font.color.rgb else None)

for idx in (168, 169, 176, 178, 182, 416, 417, 893, 895, 104):
    dump_par(idx)

print()
print('=== TABLE STYLES ===')
for ti, t in enumerate(d.tables[:6]):
    print(ti, 'style=', t.style.name if t.style else None, 'rows=', len(t.rows), 'cols=', len(t.columns))
    print('   alignment=', t.alignment, 'autofit=', t.autofit)
    for cell in t.rows[0].cells[:3]:
        for p in cell.paragraphs[:1]:
            for r in p.runs[:1]:
                print('   cell run:', repr(r.text[:20]), 'bold=', r.bold, 'font=', r.font.name, 'size=', r.font.size)

sec = d.sections[0]
print()
print('=== SECTION ===')
print('page', sec.page_width, sec.page_height, 'margins', sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin)
print('orient', sec.orientation)

print()
print('=== STYLES ===')
for name in ('Normal', 'Heading 1', 'Heading 2', 'Heading 3', 'Caption'):
    try:
        st = d.styles[name]
        f = st.font
        print(name, 'font=', f.name, 'size=', f.size, 'bold=', f.bold)
    except KeyError:
        print(name, 'MISSING')
