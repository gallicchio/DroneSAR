#!/usr/bin/env python3
from pypdf import PdfReader
from pathlib import Path
import sys
for fn in sys.argv[1:]:
 p=Path('project/datasheets')/fn
 out=Path('work/docs')/(fn+'.txt');out.parent.mkdir(exist_ok=True)
 r=PdfReader(p)
 with out.open('w') as f:
  for i,page in enumerate(r.pages):f.write(f'\n=== PDF PAGE {i+1} ===\n'+(page.extract_text() or ''))
 print(fn,len(r.pages),out)
