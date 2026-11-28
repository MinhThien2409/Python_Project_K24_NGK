from docx import Document
from docx.oxml.ns import qn

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v12.docx'
d = Document(SRC)

print('=== SECTION PROPS ===')
for i, s in enumerate(d.sections):
    print(i, 'start_type=', s.start_type, 'orient=', s.orientation,
          'w=', s.page_width, 'h=', s.page_height,
          'margins L/R/T/B=', s.left_margin, s.right_margin, s.top_margin, s.bottom_margin)

print()
print('=== TABLE 0 XML properties ===')
t = d.tables[0]
tblPr = t._tbl.tblPr
print(tblPr.xml[:1200])
print('first cell shading:')
tc = t.rows[0].cells[0]._tc
print(tc.tcPr.xml[:800] if tc.tcPr is not None else 'none')

print()
print('=== TC TABLE (8 cols) widths ===')
# find the 8-col TC table
for tb in d.tables:
    if len(tb.columns) == 8 and tb.rows[0].cells[0].text.strip() == 'Mã TC':
        print('rows', len(tb.rows))
        for i, col in enumerate(tb.columns):
            print(' col', i, col.width)
        print(' tblPr:', tb._tbl.tblPr.xml[:600])
        break
