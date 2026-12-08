# -*- coding: utf-8 -*-
"""gametext.xml の言語「titan」の列を言語「日本語」の列に置き換える（開発用。配布はインストーラが同じことをする）。

言語メニューは xml にある言語名のアルファベット（バイト）順。TITAN（暗号文字の言語）を消して
言語名「日本語」を足すと、SPANISH の次（元の TITAN の位置）に来る。
titan の列は真理モード以外でボス名や台詞を暗号文字で描くのにも使われているので、
exe の参照先を english の列に変える（tools/patch_exe.py）。

使い方: python apply_xml.py <元の gametext.xml> <strings_ja.tsv> <出力.xml>
"""
import re
import sys
from xml.sax.saxutils import escape

LANG = "日本語"


def load_tsv(path):
    d = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#") or "\t" not in line:
                continue
            k, v = line.split("\t", 1)
            d[k] = v.replace("\\n", "\n")
    return d


def main(src, tsv, out):
    ja = load_tsv(tsv)
    text = open(src, encoding="utf-8-sig", newline="").read()
    text = re.sub(r'\s*<TextString language="(japanese|%s)">.*?</TextString>' % LANG, "", text, flags=re.S)
    nl = "\r\n" if "\r\n" in text else "\n"
    used = set()

    def block(m):
        gid = m.group(1)
        body = m.group(0)
        eng = re.search(r'<TextString language="english">(.*?)</TextString>', body, re.S)
        tit = re.search(r'([ \t]*)<TextString language="titan">.*?</TextString>', body, re.S)
        if not eng or not tit:
            return body
        if gid in ja:
            val = escape(ja[gid])
            used.add(gid)
        else:
            val = eng.group(1)
        line = '%s<TextString language="%s">%s</TextString>' % (tit.group(1), LANG, val)
        return body[:tit.start()] + line + body[tit.end():]

    text = re.sub(r'<GameText id="([^"]*)">.*?</GameText>', block, text, flags=re.S)
    unknown = set(ja) - used
    if unknown:
        print("xml にない id:", sorted(unknown), file=sys.stderr)
        sys.exit(1)
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        f.write(text)
    print("訳した id:", len(used))


if __name__ == "__main__":
    main(*sys.argv[1:4])
