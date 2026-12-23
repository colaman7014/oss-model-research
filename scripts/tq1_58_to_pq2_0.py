#!/usr/bin/env python3
"""Repack the TQ1_58 tensors of a GGUF as PQ2_0, which Splash 1.9.1 loads.

    python3 scripts/tq1_58_to_pq2_0.py SOURCE.gguf OUTPUT.gguf [--sha256 HEX]

TQ1_58 (type 144, HCHs' llama.cpp fork): 256 trits as a 51-byte little-endian
base-3 integer, then an FP16 scale. PQ2_0 (type 142): an FP16 scale, then 128
2-bit codes. Both decode as scale * (code - 1), so one block becomes two that
repeat its scale and nothing is quantized again. Other tensors are copied.

The output is read back and re-encoded to base 3 before it takes its name:
every TQ1_58 block must reproduce the source's bytes. Needs numpy.
"""
import argparse
import hashlib
import mmap
import os
import struct
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

TQ1_58, PQ2_0 = 144, 142
BLOCK = 256
# type id: (elements, bytes) of a block, for the types that may be copied
TYPES = {0: (1, 4), 1: (1, 2), 2: (32, 18), 3: (32, 20), 8: (32, 34), 12: (256, 144),
         14: (256, 210), 30: (1, 2), PQ2_0: (128, 34), TQ1_58: (256, 53)}
SCALARS = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
STRING, ARRAY = 8, 9
# Keys that describe the source's packing or its fork's runtime.
DROPPED = ("general.file_type", "muse-glimmer.ffn.", "muse-glimmer.kv_cache.",
           "muse-glimmer.header_padding")
CHUNK = 1 << 16  # blocks a thread converts at a time

B10 = 3 ** 10
# 10 trits -> 20 bits of codes; 8 codes (16 bits) -> their base-3 value
TRITS_TO_BITS = np.zeros(B10, np.uint64)
for _i in range(10):
    TRITS_TO_BITS |= (np.arange(B10, dtype=np.uint64) // np.uint64(3 ** _i) % np.uint64(3)) << np.uint64(2 * _i)
BITS_TO_TRITS = np.zeros(1 << 16, np.uint64)
for _i in range(8):
    BITS_TO_TRITS += ((np.arange(1 << 16, dtype=np.uint64) >> np.uint64(2 * _i)) & np.uint64(3)) * np.uint64(3 ** _i)


class FormatError(ValueError):
    pass


def tq_to_pq(src):
    """(n, 53) TQ1_58 bytes -> (n, 68) bytes, two PQ2_0 blocks a row."""
    n = len(src)
    if not np.isfinite(src[:, 51:].copy().view("<f2")).all():
        raise FormatError("a TQ1_58 scale is not finite")
    padded = np.zeros((n, 52), np.uint8)
    padded[:, :51] = src[:, :51]
    limbs = padded.view("<u4").T.astype(np.uint64)
    words = np.zeros((8, n), np.uint64)
    for i in range(13):  # 12 digits of 3^20, then one of 3^16
        divisor = np.uint64(3 ** (20 if i < 12 else 16))
        top = -(-(408 - 31 * i) // 32)  # limbs still in use: a pass removes over 31 bits
        rem = np.zeros(n, np.uint64)
        for j in range(top - 1, -1, -1):
            value = (rem << np.uint64(32)) | limbs[j]
            limbs[j] = value // divisor
            rem = value - limbs[j] * divisor
        high = rem // np.uint64(B10)
        bits = TRITS_TO_BITS[rem - high * np.uint64(B10)] | (TRITS_TO_BITS[high] << np.uint64(20))
        word, shift = divmod(40 * i, 64)
        words[word] |= bits << np.uint64(shift)
        if shift > 24 and word < 7:  # the last digit's 32 bits end word 7
            words[word + 1] |= bits >> np.uint64(64 - shift)
    if limbs.any():
        raise FormatError("a TQ1_58 block holds an integer of more than 256 trits")
    codes = words.T.astype("<u8").copy().view(np.uint8).reshape(n, 64)
    out = np.empty((n, 68), np.uint8)
    out[:, 0:2] = out[:, 34:36] = src[:, 51:]
    out[:, 2:34], out[:, 36:68] = codes[:, :32], codes[:, 32:]
    return out


def pq_to_tq(src):
    """The inverse, by multiplication; refuses pairs no TQ1_58 block decodes to."""
    n = len(src)
    if (src[:, 0:2] != src[:, 34:36]).any():
        raise FormatError("two halves of a block differ in scale")
    codes = np.concatenate([src[:, 2:34], src[:, 36:68]], axis=1)
    if (codes & (codes >> 1) & 0x55).any():
        raise FormatError("a PQ2_0 code is 3, which is no trit")
    digits = BITS_TO_TRITS[codes.view("<u2")].T  # 32 digits of 3^8
    limbs = np.zeros((13, n), np.uint64)
    for i in range(15, -1, -1):
        carry = digits[2 * i] + digits[2 * i + 1] * np.uint64(3 ** 8)
        for j in range(13):
            value = limbs[j] * np.uint64(3 ** 16) + carry
            limbs[j] = value & np.uint64(0xFFFFFFFF)
            carry = value >> np.uint64(32)
    out = np.empty((n, 53), np.uint8)
    out[:, :51] = limbs.T.astype("<u4").copy().view(np.uint8).reshape(n, 52)[:, :51]
    out[:, 51:] = src[:, 0:2]
    return out


class Gguf:
    """The header of a little-endian GGUF v3, with each key's raw bytes."""

    def __init__(self, buf):
        self.buf, self.pos = buf, 0
        magic, version = self.take("4sI")
        if magic != b"GGUF" or version != 3:
            raise FormatError("not a GGUF v3 file")
        tensors, keys = self.take("QQ")
        self.keys, self.tensors, self.alignment = [], [], 32
        for _ in range(keys):
            start = self.pos
            name = self.string()
            kind, = self.take("I")
            value = self.pos
            self.skip(kind)
            if name == "general.alignment":
                self.alignment, = struct.unpack_from("<I", buf, value)
            self.keys.append((name, bytes(buf[start:self.pos])))
        for _ in range(tensors):
            name = self.string()
            rank, = self.take("I")
            dims = self.take("%dQ" % rank)
            kind, offset = self.take("IQ")
            if kind not in TYPES:
                raise FormatError("%s has type %d, which this tool does not copy" % (name, kind))
            self.tensors.append((name, dims, kind, offset))
        self.data = align(self.pos, self.alignment)
        for name, dims, kind, offset in self.tensors:
            if offset % self.alignment or self.data + offset + nbytes(name, dims, kind) > len(buf):
                raise FormatError("%s is misaligned or runs past the end of the file" % name)

    def take(self, fmt):
        values = struct.unpack_from("<" + fmt, self.buf, self.pos)
        self.pos += struct.calcsize("<" + fmt)
        return values

    def string(self):
        size, = self.take("Q")
        self.pos += size
        return bytes(self.buf[self.pos - size:self.pos]).decode()

    def skip(self, kind):
        if kind == STRING:
            size, = self.take("Q")
            self.pos += size
        elif kind == ARRAY:
            item, count = self.take("IQ")
            if item in SCALARS:
                self.pos += SCALARS[item] * count
            else:
                for _ in range(count):
                    self.skip(item)
        elif kind in SCALARS:
            self.pos += SCALARS[kind]
        else:
            raise FormatError("unknown metadata type %d" % kind)

    def bytes_of(self, tensor):
        name, dims, kind, offset = tensor
        return np.frombuffer(self.buf, np.uint8, nbytes(name, dims, kind), self.data + offset)


def align(size, to):
    return (size + to - 1) // to * to


def nbytes(name, dims, kind):
    elements, size = TYPES[kind]
    count = 1
    for d in dims:
        count *= d
    if dims[0] % elements:
        raise FormatError("%s: rows of %d are not whole blocks of %d" % (name, dims[0], elements))
    return count // elements * size


def packed_string(text):
    raw = text.encode()
    return struct.pack("<Q", len(raw)) + raw


def new_header(src, source_sha256):
    keys = [raw for name, raw in src.keys if not name.startswith(DROPPED)]
    for name, value in (("conversion.source_sha256", source_sha256),
                        ("conversion.note", "TQ1_58 repacked losslessly as PQ2_0")):
        keys.append(packed_string(name) + struct.pack("<I", STRING) + packed_string(value))
    parts, offset = [], 0
    for name, dims, kind, _ in src.tensors:
        kind = PQ2_0 if kind == TQ1_58 else kind
        parts.append(packed_string(name) + struct.pack("<I%dQIQ" % len(dims), len(dims), *dims, kind, offset))
        offset = align(offset + nbytes(name, dims, kind), src.alignment)
    head = struct.pack("<4sIQQ", b"GGUF", 3, len(parts), len(keys)) + b"".join(keys + parts)
    return head + bytes(align(len(head), src.alignment) - len(head))


def in_chunks(pool, function, *arrays):
    spans = range(0, len(arrays[0]), CHUNK)
    return pool.map(lambda i: function(*(a[i:i + CHUNK] for a in arrays)), spans)


def write(src, out, source_sha256, pool):
    head = new_header(src, source_sha256)
    out.write(head)
    for tensor in src.tensors:
        raw = src.bytes_of(tensor)
        out.write(bytes(align(out.tell(), src.alignment) - out.tell()))
        if tensor[2] == TQ1_58:
            for part in in_chunks(pool, tq_to_pq, raw.reshape(-1, 53)):
                out.write(part.data)
        else:
            out.write(raw.data)


def verify(src, dst, pool):
    """Compare a written file with its source; returns (repacked, copied) tensors."""
    if [t[:2] for t in src.tensors] != [t[:2] for t in dst.tensors]:
        raise FormatError("tensor names or shapes differ")
    kept = [raw for name, raw in src.keys if not name.startswith(DROPPED)]
    if [raw for name, raw in dst.keys if not name.startswith("conversion.")] != kept:
        raise FormatError("metadata differs")
    repacked = 0
    for a, b in zip(src.tensors, dst.tensors):
        x, y = src.bytes_of(a), dst.bytes_of(b)
        if a[2] == TQ1_58:
            same = b[2] == PQ2_0 and all(in_chunks(
                pool, lambda p, q: np.array_equal(p, pq_to_tq(q)), x.reshape(-1, 53), y.reshape(-1, 68)))
            repacked += 1
        else:
            same = b[2] == a[2] and np.array_equal(x, y)
        if not same:
            raise FormatError("%s differs from the source" % a[0])
    return repacked, len(src.tensors) - repacked


def sha256(buf):
    digest = hashlib.sha256()
    for i in range(0, len(buf), 1 << 24):
        digest.update(buf[i:i + (1 << 24)])
    return digest.hexdigest()


def convert(source, output, expected=None):
    if os.path.exists(output):
        raise FormatError("%s already exists" % output)
    partial = output + ".partial"
    with open(source, "rb") as f, ThreadPoolExecutor(os.cpu_count()) as pool:
        buf = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        digest = sha256(buf)
        if expected and digest != expected.lower():
            raise FormatError("source SHA-256 is %s, not %s" % (digest, expected))
        src = Gguf(buf)
        if not any(t[2] == TQ1_58 for t in src.tensors):
            raise FormatError("the source has no TQ1_58 tensor")
        try:
            with open(partial, "wb") as out:
                write(src, out, digest, pool)
                out.flush()
                os.fsync(out.fileno())
            with open(partial, "rb") as g:
                written = mmap.mmap(g.fileno(), 0, access=mmap.ACCESS_READ)
                counts = verify(src, Gguf(written), pool)
                result = sha256(written)
            os.rename(partial, output)
        except BaseException:
            if os.path.exists(partial):
                os.unlink(partial)
            raise
    return digest, result, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source")
    parser.add_argument("output")
    parser.add_argument("--sha256", help="refuse a source with another digest")
    args = parser.parse_args()
    try:
        source, result, (repacked, copied) = convert(args.source, args.output, args.sha256)
    except (FormatError, OSError, struct.error) as error:
        sys.exit("error: %s" % error)
    print("source  sha256 %s" % source)
    print("output  sha256 %s  %d bytes" % (result, os.path.getsize(args.output)))
    print("verified: %d tensors repacked, %d copied" % (repacked, copied))


if __name__ == "__main__":
    main()
