"""Binary file of convex box problems for box.cxx, format version 2.

File: 8 bytes magic b"MNBOXPRB", uint32 version, uint32 number of records (little endian),
then the records. Record: doubles n, low, seed, then A (n*n), c, lo, up, x0, xm (n each).

    python boxio.py verify FILE...     check files without running any fit

Files are written to a temporary name and renamed when complete, so a generation that is
interrupted cannot leave a file that looks valid.
"""
import math
import os
import struct
import sys

import numpy as np

MAGIC = b"MNBOXPRB"
VERSION = 2
MAX_DIM = 64  # the experiment uses 2 to 11
MAX_RECORDS = 1_000_000
MAX_SEED = 2**31 - 1


class FormatError(ValueError):
    pass


def pack(n, low, seed, A, c, lo, up, x0, xm):
    record = np.concatenate([[n, low, seed], np.ravel(A), c, lo, up, x0, xm]).astype("<f8")
    if record.size != 3 + n * n + 5 * n:
        raise FormatError(f"record of seed {seed} has {record.size} numbers, expected {3 + n * n + 5 * n}")
    return record.tobytes()


def write(path, records):
    """Write the packed records atomically. records is a list of bytes from pack()."""
    if len(records) > MAX_RECORDS:
        raise FormatError("too many records")
    tmp = f"{path}.tmp.{os.getpid()}"
    try:
        with open(tmp, "wb") as f:
            f.write(MAGIC + struct.pack("<II", VERSION, len(records)))
            for r in records:
                f.write(r)
            f.flush()
            os.fsync(f.fileno())
        verify(tmp)  # never publish a file that the reader would refuse
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def verify(path):
    """Check a file completely. Returns (number of records, {dimension: count}, list of seeds)."""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        data = f.read(16)
        if len(data) < 16:
            raise FormatError(f"{path}: {size} bytes, too short for the header")
        if data[:8] != MAGIC:
            raise FormatError(f"{path}: wrong magic {data[:8]!r}, not a version {VERSION} problem file")
        version, count = struct.unpack("<II", data[8:])
        if version != VERSION:
            raise FormatError(f"{path}: format version {version}, expected {VERSION}")
        if count > MAX_RECORDS:
            raise FormatError(f"{path}: header claims {count} records")
        dims, seeds, offset = {}, [], 16
        for k in range(count):
            head = f.read(24)
            if len(head) < 24:
                raise FormatError(f"{path}: record {k} at byte {offset}: file ends in the record header")
            n, low, seed = struct.unpack("<3d", head)
            if not (math.isfinite(n) and n == int(n) and 1 <= n <= MAX_DIM):
                raise FormatError(f"{path}: record {k} at byte {offset}: dimension {n!r} is not an integer from 1 to {MAX_DIM}")
            if not (math.isfinite(seed) and seed == int(seed) and 0 <= seed <= MAX_SEED):
                raise FormatError(f"{path}: record {k} at byte {offset}: seed {seed!r} is not an integer from 0 to {MAX_SEED}")
            if not math.isfinite(low):
                raise FormatError(f"{path}: record {k} at byte {offset}: minimum {low!r} is not finite")
            n = int(n)
            body = f.read(8 * (n * n + 5 * n))
            if len(body) < 8 * (n * n + 5 * n):
                raise FormatError(f"{path}: record {k} at byte {offset}: file ends inside the record")
            v = np.frombuffer(body, "<f8")
            A, c, lo, up, x0, xm = v[: n * n], *(v[n * n + i * n : n * n + (i + 1) * n] for i in range(5))
            if not (np.all(np.isfinite(A)) and np.all(np.isfinite(c)) and np.all(np.isfinite(x0)) and np.all(np.isfinite(xm))):
                raise FormatError(f"{path}: record {k} at byte {offset}: matrix, centre, start or minimum is not finite")
            # infinite limits are allowed, but only -inf below and +inf above
            if np.any(np.isnan(lo)) or np.any(np.isnan(up)) or np.any(lo == np.inf) or np.any(up == -np.inf) or np.any(lo > up):
                raise FormatError(f"{path}: record {k} at byte {offset}: invalid limits")
            if np.any(x0 < lo) or np.any(x0 > up) or np.any(xm < lo) or np.any(xm > up):
                raise FormatError(f"{path}: record {k} at byte {offset}: start or minimum outside the limits")
            dims[n] = dims.get(n, 0) + 1
            seeds.append(int(seed))
            offset += 24 + len(body)
        if f.read(1):
            raise FormatError(f"{path}: {size - offset} bytes after the last of {count} records")
    if seeds != sorted(set(seeds)):
        raise FormatError(f"{path}: seeds are not strictly increasing")
    return count, dims, seeds


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] != "verify":
        sys.exit(__doc__)
    bad = 0
    for name in sys.argv[2:]:
        try:
            count, dims, seeds = verify(name)
            span = f"seeds {seeds[0]} to {seeds[-1]}" if seeds else "no records"
            print(f"{name}: ok, {count} records, {span}, dimensions {min(dims, default=0)} to {max(dims, default=0)}, {os.path.getsize(name)} bytes")
        except (FormatError, OSError) as e:
            bad += 1
            print(f"INVALID {e}")
    sys.exit(1 if bad else 0)
