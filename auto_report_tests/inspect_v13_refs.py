from docx import Document
import re

SRC = r'D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v12.docx'
d = Document(SRC)

print('=== CAPTIONS (Bảng/Hình) ===')
for i, p in enumerate(d.paragraphs):
    t = p.text.strip()
    if re.match(r'^(Bảng|Hình)\s+\d', t):
        print(i, '|', p.style.name, '|', t[:100])

print()
print('=== REFERENCES to Chương/Bảng/Hình/mục ===')
for i, p in enumerate(d.paragraphs):
    t = p.text.strip()
    if not t:
        continue
    if re.search(r'(Chương|CHƯƠNG)\s*[1-9]', t) or re.search(r'(Bảng|Hình)\s*[4-7]\.', t):
        print(i, '|', p.style.name, '|', t[:200])
