# -*- coding: utf-8 -*-
"""元の Andrios-Font.ttf から日本語版を作るための差分ファイルを作る（ゲームのフォントそのものは配布しない）。

形式（リトルエンディアン）:
  "TSJPDIF1"  8 バイト
  元のファイルの SHA-256（32 バイト）、できあがりの SHA-256（32 バイト）、できあがりの大きさ（u32）
  命令の数（u32）、命令 × 数:
    0 = 元のファイルから写す: u8 0, u32 位置, u32 長さ
    1 = 新しいバイト列を足す: u8 1, u32 長さ, バイト列
インストーラ（installer/Installer.cs の ApplyDiff）が同じ形式で読む。

使い方: python make_fontdiff.py <元.ttf> <日本語版.ttf> <出力.diff>
"""
import hashlib
import struct
import sys


K = 16  # 一致を探す単位（バイト）


def make(orig, new):
    """元のファイルの K バイトごとの断片を索引にして、一致するところは「写す」、ほかは「足す」にする。"""
    index = {}
    for i in range(len(orig) - K + 1):
        index.setdefault(orig[i:i + K], i)
    ops = []
    lit = bytearray()
    j = 0
    while j < len(new):
        i = index.get(new[j:j + K]) if j + K <= len(new) else None
        if i is None:
            lit.append(new[j])
            j += 1
            continue
        n = K
        while i + n < len(orig) and j + n < len(new) and orig[i + n] == new[j + n]:
            n += 1
        if lit:
            ops.append((1, bytes(lit)))
            lit = bytearray()
        ops.append((0, i, n))
        j += n
    if lit:
        ops.append((1, bytes(lit)))
    return ops


def apply(orig, ops):
    out = bytearray()
    for op in ops:
        if op[0] == 0:
            out += orig[op[1]:op[1] + op[2]]
        else:
            out += op[1]
    return bytes(out)


def main(orig_path, new_path, out_path):
    orig = open(orig_path, "rb").read()
    new = open(new_path, "rb").read()
    ops = make(orig, new)
    assert apply(orig, ops) == new
    buf = bytearray(b"TSJPDIF1")
    buf += hashlib.sha256(orig).digest() + hashlib.sha256(new).digest()
    buf += struct.pack("<II", len(new), len(ops))
    copied = 0
    for op in ops:
        if op[0] == 0:
            buf += struct.pack("<BII", 0, op[1], op[2])
            copied += op[2]
        else:
            buf += struct.pack("<BI", 1, len(op[1])) + op[1]
    open(out_path, "wb").write(buf)
    print("差分: %d バイト（命令 %d、元から写す %d / %d バイト）→ %s" % (len(buf), len(ops), copied, len(new), out_path))


if __name__ == "__main__":
    main(*sys.argv[1:4])
