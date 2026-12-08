# -*- coding: utf-8 -*-
"""TITAN.exe の 4 バイトを書き換える（開発用。配布はインストーラが同じことをする）。

真理モード以外でボス名・台詞を暗号文字で描くとき、exe は言語「titan」の列を読む。
日本語化では titan の列を消すので、読む列を「english」に変える。
  VA 0x56A44F: mov dword ptr [esp], 0x6EFFD4 ("titan") → 0x6F00B0 ("english")
使い方: python patch_exe.py <TITAN.exe> [--undo]
"""
import sys

OFFSET = 0x169852
ORIG = bytes.fromhex("d4ff6e00")
NEW = bytes.fromhex("b0006f00")


def main(path, undo=False):
    d = bytearray(open(path, "rb").read())
    cur = bytes(d[OFFSET:OFFSET + 4])
    src, dst = (NEW, ORIG) if undo else (ORIG, NEW)
    if cur == dst:
        print("適用済み")
        return
    if cur != src:
        sys.exit("想定と違う exe です: " + cur.hex())
    d[OFFSET:OFFSET + 4] = dst
    open(path, "wb").write(d)
    print("書き換えました")


if __name__ == "__main__":
    main(sys.argv[1], "--undo" in sys.argv)
