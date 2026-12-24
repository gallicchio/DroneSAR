#!/usr/bin/env python3
"""Report which PDF page (from pdftotext form feeds) contains each regex."""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
pages = path.read_text(errors='replace').split('\f')
for pattern in sys.argv[2:]:
    rx = re.compile(pattern, re.I)
    hits = []
    for number, page in enumerate(pages, 1):
        for line in page.splitlines():
            if rx.search(line):
                hits.append((number, line.strip()))
                break
    print(pattern)
    for number, line in hits:
        print(f'  PDF page {number}: {line[:140]}')
