import os
import random
import struct
import tempfile
import unittest

import numpy as np

import tq1_58_to_pq2_0 as tool


def tq_block(codes, scale):
    """Packed with Python integers, independently of the tool's limb arithmetic."""
    return sum(c * 3 ** i for i, c in enumerate(codes)).to_bytes(51, "little") + struct.pack("<e", scale)


def pq_values(block):
    scale, = struct.unpack_from("<e", block)
    return [scale * ((block[2 + e // 4] >> (2 * (e % 4)) & 3) - 1) for e in range(128)]


def gguf(tensors, keys=()):
    s = tool.packed_string
    head = struct.pack("<4sIQQ", b"GGUF", 3, len(tensors), len(keys)) + b"".join(keys)
    data = b""
    for name, dims, kind, raw in tensors:
        data += bytes(-len(data) % 32)
        head += s(name) + struct.pack("<I%dQIQ" % len(dims), len(dims), *dims, kind, len(data))
        data += raw
    return head + bytes(-len(head) % 32) + data


class Blocks(unittest.TestCase):
    def setUp(self):
        rng = random.Random(7)
        self.codes = [[0] * 256, [1] * 256, [2] * 256, [0] * 255 + [2], [2] + [0] * 255]
        self.codes += [[rng.randrange(3) for _ in range(256)] for _ in range(300)]
        self.scales = [0.0, -0.5, 6e-8, 65504.0, 1.0] + [rng.uniform(-0.1, 0.1) for _ in range(300)]
        self.src = np.frombuffer(b"".join(map(tq_block, self.codes, self.scales)), np.uint8).reshape(-1, 53)

    def test_values_and_order_survive(self):
        out = tool.tq_to_pq(self.src)
        for codes, scale, row in zip(self.codes, self.scales, out):
            d, = struct.unpack("<e", struct.pack("<e", scale))
            raw = row.tobytes()
            self.assertEqual(pq_values(raw[:34]) + pq_values(raw[34:]), [d * (c - 1) for c in codes])
        self.assertTrue(np.array_equal(tool.pq_to_tq(out), self.src))

    def test_refuses_blocks_that_are_not_trits(self):
        for raw in (b"\xff" * 51 + b"\0\0", (3 ** 256).to_bytes(51, "little") + b"\0\0", bytes(51) + b"\x00\x7e"):
            with self.assertRaises(tool.FormatError):
                tool.tq_to_pq(np.frombuffer(raw, np.uint8).reshape(1, 53))


class Files(unittest.TestCase):
    def convert(self, data, **kwargs):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a"), os.path.join(d, "b")
            with open(a, "wb") as f:
                f.write(data)
            try:
                tool.convert(a, b, **kwargs)
            finally:
                self.left = sorted(os.listdir(d))
            with open(b, "rb") as f:
                return f.read()

    def tensors(self):
        blocks = b"".join(tq_block([i % 3] * 256, i / 8) for i in range(4))
        return [("norm", (3,), 0, struct.pack("<3f", 1, 2, 3)), ("ffn", (512, 2), 144, blocks),
                ("down", (32, 1), 3, bytes(range(20)))]

    def test_file(self):
        s = tool.packed_string
        keys = [s("general.file_type") + struct.pack("<II", 4, 145), s("keep") + struct.pack("<II", 4, 9)]
        out = tool.Gguf(self.convert(gguf(self.tensors(), keys)))
        self.assertEqual([t[:3] for t in out.tensors], [("norm", (3,), 0), ("ffn", (512, 2), 142), ("down", (32, 1), 3)])
        self.assertEqual(out.bytes_of(out.tensors[2]).tobytes(), bytes(range(20)))
        names = [k for k, _ in out.keys]
        self.assertIn("keep", names)
        self.assertNotIn("general.file_type", names)
        self.assertEqual(self.left, ["a", "b"])

    def test_failures_leave_no_output(self):
        good = gguf(self.tensors())
        broken = self.tensors()
        broken[1] = broken[1][:3] + (b"\xff" * 53 * 4,)
        for data, kwargs in ((good, {"expected": "0" * 64}), (good[:-40], {}), (gguf(broken), {}),
                             (gguf(self.tensors()[:1]), {})):
            with self.assertRaises(tool.FormatError):
                self.convert(data, **kwargs)
            self.assertEqual(self.left, ["a"])


if __name__ == "__main__":
    unittest.main()
