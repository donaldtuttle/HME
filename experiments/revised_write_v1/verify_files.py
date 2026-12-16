"""Offline integrity check requiring only the Python standard library."""
import hashlib
from pathlib import Path
root = Path(__file__).resolve().parent
lines = (root/'SHA256SUMS').read_text(encoding='utf8').splitlines()
for row in lines:
    h,f = row.split('  ',1)
    if hashlib.sha256((root/f).read_bytes()).hexdigest()!=h:
        raise ValueError('Changed file '+f)
print('Verified',len(lines),'files')
