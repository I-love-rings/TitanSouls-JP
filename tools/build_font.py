# -*- coding: utf-8 -*-
"""Andrios-Font.ttf（ゲームのドットフォント。1 ドット = 64 単位、upm 1024）に東雲フォントの日本語を足す。

東雲フォント（http://openlab.ring.gr.jp/efont/shinonome/、パブリックドメイン）はビットマップフォント（BDF）
なので、1 ドットを 64×64 単位の正方形にして並べると、ゲームのドットの格子にぴったり乗った輪郭になる
（ゲームの英字と同じようにくっきり描かれる）。

  --size 12 / 14 / 16 : shnmk12.bdf / shnmk14.bdf / shnmk16.bdf（全角のドット数。既定は 12）

訳文に出てくる文字のうち、ゲームのフォントにない文字と、かな・全角文字（ゲームのフォントのかなは
8 ドットで漢字と大きさが合わないので置き換える）を追加する。

使い方: python build_font.py <Andrios-Font.ttf> <東雲の bdf フォルダ> <strings_ja.tsv> <出力.ttf> [--size 12]
必要: pip install fonttools
"""
import os
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen

UNIT = 64  # ゲームのフォントの 1 ドット


def needed_chars(tsv_path):
    chars = set()
    with open(tsv_path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#") or "\t" not in line:
                continue
            text = line.split("\t", 1)[1]
            chars.update(c for c in text if ord(c) > 0x7E)
    return chars


def is_cjk(cp):
    return (0x2000 <= cp <= 0x206F or 0x3000 <= cp <= 0x30FF or 0x4E00 <= cp <= 0x9FFF
            or 0xFF00 <= cp <= 0xFFEF)


def read_bdf(path):
    """JIS X 0208 の BDF を読み、{Unicode の文字: (幅, BBX, 行のリスト)} を返す。"""
    glyphs = {}
    with open(path, encoding="latin-1") as f:
        lines = iter(f.read().splitlines())
    for line in lines:
        if not line.startswith("STARTCHAR"):
            continue
        enc = dwidth = bbx = None
        rows = []
        for line in lines:
            key, _, val = line.partition(" ")
            if key == "ENCODING":
                enc = int(val)
            elif key == "DWIDTH":
                dwidth = int(val.split()[0])
            elif key == "BBX":
                bbx = tuple(int(v) for v in val.split())
            elif key == "BITMAP":
                for line in lines:
                    if line == "ENDCHAR":
                        break
                    rows.append(int(line, 16))
                break
        hi, lo = enc >> 8, enc & 0xFF
        try:
            ch = bytes([hi | 0x80, lo | 0x80]).decode("euc_jp")
        except UnicodeDecodeError:
            continue
        glyphs[ch] = (dwidth, bbx, rows)
    return glyphs


def glyph_from_bdf(bbx, rows):
    """点ごとに 64×64 単位の正方形（時計回り）を並べた TrueType グリフ。横に続く点は 1 本の長方形にまとめる。"""
    w, h, xoff, yoff = bbx
    nbits = ((w + 7) // 8) * 8
    pen = TTGlyphPen(None)
    for r, bits in enumerate(rows):
        y0 = (yoff + h - 1 - r) * UNIT
        y1 = y0 + UNIT
        c = 0
        while c < w:
            if not bits >> (nbits - 1 - c) & 1:
                c += 1
                continue
            c2 = c
            while c2 < w and bits >> (nbits - 1 - c2) & 1:
                c2 += 1
            x0, x1 = (xoff + c) * UNIT, (xoff + c2) * UNIT
            pen.moveTo((x0, y0))
            pen.lineTo((x0, y1))
            pen.lineTo((x1, y1))
            pen.lineTo((x1, y0))
            pen.closePath()
            c = c2
    return pen.glyph()


def main(argv):
    size = 12
    if "--size" in argv:
        i = argv.index("--size")
        size = int(argv[i + 1])
        del argv[i:i + 2]
    base_path, bdf_dir, tsv_path, out_path = argv[:4]
    base = TTFont(base_path, recalcBBoxes=False, recalcTimestamp=False)  # 元のグリフのバイト列を変えない（差分を小さくする）
    jp = read_bdf(os.path.join(bdf_dir, "shnmk%d.bdf" % size))
    order = list(base.getGlyphOrder())
    glyf = base["glyf"]
    hmtx = base["hmtx"]
    bcmap = base.getBestCmap()

    chars = needed_chars(tsv_path)
    add = sorted(c for c in chars if ord(c) not in bcmap or is_cjk(ord(c)))
    missing = [c for c in add if c not in jp]
    if missing:
        print("東雲フォントにない文字:", "".join(missing), file=sys.stderr)
        sys.exit(1)

    new_map = {}
    for c in add:
        dwidth, bbx, rows = jp[c]
        name = "jp%04X" % ord(c)
        g = glyph_from_bdf(bbx, rows)
        glyf[name] = g
        g.recalcBounds(glyf)
        hmtx[name] = (dwidth * UNIT, g.xMin if g.numberOfContours else 0)
        order.append(name)
        new_map[ord(c)] = name
    base.setGlyphOrder(order)
    for table in base["cmap"].tables:
        if table.isUnicode():
            table.cmap.update({k: v for k, v in new_map.items() if table.format != 4 or k <= 0xFFFF})
    base["maxp"].numGlyphs = len(order)
    if base["post"].formatType == 2.0:
        base["post"].formatType = 3.0
    for rec in base["name"].names:
        if rec.nameID in (1, 3, 4, 6):
            rec.string = rec.toUnicode().replace("TSfont", "TSfontJP")
        elif rec.nameID == 5:
            rec.string = rec.toUnicode() + "; JP glyphs from Shinonome %d (public domain)" % size
    base.save(out_path)
    print("追加した文字数:", len(add), "東雲", size, "ドット →", out_path)


if __name__ == "__main__":
    main(sys.argv[1:])
