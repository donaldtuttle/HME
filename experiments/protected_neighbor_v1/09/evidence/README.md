# Approximate-key replay bundle

Download all three parts into the same directory, or use this directory in a clone.

- [Part 1](HME-Approximate-Key-09-Evidence.zip.001)
- [Part 2](HME-Approximate-Key-09-Evidence.zip.002)
- [Part 3](HME-Approximate-Key-09-Evidence.zip.003)

From that directory, run this command with Python 3.12 to reconstruct the original ZIP and verify its SHA-256 digest. Choose an output directory with room for the extracted files and replay.

```sh
python -c "from pathlib import Path; from hashlib import sha256; n = 'HME-Approximate-Key-09-Evidence.zip'; data = b''.join(Path(n + '.' + i).read_bytes() for i in ('001', '002', '003')); assert sha256(data).hexdigest() == '40df651d1c0513eb4c726923e68cc2495c253d012bf7b4ad35917c931846d44a'; Path(n).write_bytes(data)"
python -m zipfile -e HME-Approximate-Key-09-Evidence.zip hme-09
cd hme-09
python replay09.py --workers 8
```

[Study reports and replay environments](../../README.md#replay-a-study)
