"""Flip each write-count bit in memory on the published 171-write WL1 snapshot.

Uses the unmodified WL1 loader. No claim about the separate storage-correction
simulation, damaged fields, combined faults or snapshot repair.
"""
import csv
import hashlib
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
os.environ.setdefault("HME_SOURCE", str(BASE / "source"))
WL1 = Path(os.getenv("WL1_DIR", BASE / "work/experiments/revised_write_v1")).resolve()
sys.path.insert(0, str(WL1))
from field import RevisedField

SNAPSHOT_SHA = "64aafe63624b6f93fa964a12fb8c983017068a16f68a87a6f8dbc1cf6f93b7f6"


def main():
    source = (WL1 / "evidence/bank-102530000.wl1").read_bytes()
    if hashlib.sha256(source).hexdigest() != SNAPSHOT_SHA:
        raise ValueError("Unexpected WL1 fixture")
    original = RevisedField.from_bytes(source)
    if original.write_count != 171 or original.to_bytes() != source:
        raise ValueError("Failed intact round-trip")
    dtype, offset = original._control.dtype.fields["writes"]
    if dtype.str != "<u8" or offset != 40 or original._control.nbytes != 48:
        raise ValueError("Unexpected counter layout")
    rows = []
    for bit in range(64):
        changed = bytearray(source)
        changed[offset + bit // 8] ^= 1 << (bit % 8)
        n = int.from_bytes(changed[offset:offset + 8], "little")
        if n != (original.write_count ^ (1 << bit)):
            raise ValueError("Mutation error")
        try:
            RevisedField.from_bytes(bytes(changed))
        except ValueError as exc:
            rows.append((bit, original.write_count, n, "rejected", str(exc)))
        else:
            rows.append((bit, original.write_count, n, "accepted", ""))
    with (HERE / "count_header.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["bit_lsb_first", "intact_count", "changed_count", "loader", "exception_message"])
        writer.writerows(rows)
    rejected = sum(row[3] == "rejected" for row in rows)
    print(f"Original WL1 round-trip passed. Count-only single-bit errors rejected: {rejected}/64.")
    if rejected != 64:
        raise AssertionError("At least one incorrect count was accepted.")


if __name__ == "__main__":
    main()
