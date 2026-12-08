# -*- coding: utf-8 -*-
"""訳文から配布用のデータを作り、表記揺れレポートを書く。

  translation/strings_ja.tsv     キーごとの手動訳（id<TAB>訳文）。文章量が少ない（約 6,500 字）ので全て手で訳した
  translation/normalize_ja.tsv   後処理の正規化ルール（正規表現<TAB>置換後）
  translation/glossary_ja.tsv    用語集（英語<TAB>訳語|訳語…<TAB>メモ）
  → patch_data/strings_ja.tsv          正規化した訳文（インストーラが読む）
  → work/Andrios-Font-JP.ttf             東雲 12 ドットを足したゲームのフォント（配布しない）
  → patch_data/fonts/Andrios-Font-JP.diff 元のフォントからの差分（インストーラが利用者の PC で当てる）
  → translation/consistency_report.txt   用語集の訳語がない訳文・カタカナ語の揺れ・ボタン記号の食い違い・未訳

英語の原文はゲームの data/gametext.xml から読む（日本語化済みなら gametext.xml.orig）。原文は配布物に含めない。

使い方: python build_patch.py [--game <ゲームフォルダ>] [--install]
  --install : 開発用。ゲームに直接入れる（tools/apply_xml.py・patch_exe.py と同じ処理）
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_font  # noqa: E402
import make_fontdiff  # noqa: E402

DEFAULT_GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Titan Souls"
BDF_DIR = os.path.join(ROOT, "fonts", "shinonome", "shinonome-0.9.11", "bdf")
# PC 版では出ない（PlayStation・PSN・クロスセーブ用）ので訳さない項目
SKIP = re.compile(r"^(psn_|Manual_License|Manual_MoreInfo|Manual_PlayStation|SafeNotification|TRP_desc|"
                  r"NETWORK_SERVICES|CONTENT_RESTRICTION|m_crossSave)")


def read_tsv(path, cols=2):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#") or "\t" not in line:
                continue
            rows.append((line.split("\t") + [""] * cols)[:cols])
    return rows


def english(game):
    xml = os.path.join(game, "data", "gametext.xml")
    if os.path.exists(xml + ".orig"):
        xml += ".orig"
    root = ET.parse(xml).getroot()
    d = {}
    for g in root:
        for t in g:
            if t.get("language") == "english":
                d.setdefault(g.get("id"), t.text or "")
    return d


def normalize(text, rules):
    for pat, rep in rules:
        text = re.sub(pat, rep, text)
    return text


def report(en, ja, glossary):
    out = []
    out.append("# 表記揺れレポート（build_patch.py が作る）\n")

    out.append("## 用語集の訳語が訳文にない項目")
    n = 0
    for term, targets, *_ in glossary:
        pat = re.compile(r"\b%s\b" % re.escape(term), re.I)
        alts = [t for t in targets.split("|") if t]
        for k, v in ja.items():
            if pat.search(en.get(k, "")) and not any(a in v for a in alts):
                out.append("- %s: 「%s」→「%s」/ 原文: %s / 訳: %s" % (k, term, targets, en[k], v))
                n += 1
    out.append("（%d 件）\n" % n)

    out.append("## カタカナ語の揺れの候補（長音・中黒を除くと同じになる語）")
    words = defaultdict(set)
    for v in ja.values():
        for w in re.findall(r"[ァ-ヴー・]{2,}", v):
            words[w.replace("ー", "").replace("・", "")].add(w)
    n = 0
    for key, ws in sorted(words.items()):
        if len(ws) > 1:
            out.append("- " + " / ".join(sorted(ws)))
            n += 1
    out.append("（%d 件）\n" % n)

    out.append("## ボタン記号（#…#）の食い違い・文頭のボタン記号（文頭だとボタンの絵が出ない）")
    n = 0
    for k, v in ja.items():
        a, b = sorted(re.findall(r"#\w+#", en.get(k, ""))), sorted(re.findall(r"#\w+#", v))
        if a != b or v.startswith("#"):
            out.append("- %s: 原文 %s / 訳 %s" % (k, a, v))
            n += 1
    out.append("（%d 件）\n" % n)

    out.append("## 英単語が残る訳文（OK・数字・ボタン記号以外）")
    n = 0
    for k, v in ja.items():
        rest = re.sub(r"#\w+#|\bOK\b", "", v)
        if re.search(r"[A-Za-z]{2,}", rest):
            out.append("- %s: %s" % (k, v))
            n += 1
    out.append("（%d 件）\n" % n)

    out.append("## 未訳（PC 版で出ない項目を除く）")
    n = 0
    for k, v in en.items():
        if k not in ja and not SKIP.match(k) and v.strip():
            out.append("- %s: %s" % (k, v))
            n += 1
    out.append("（%d 件）\n" % n)
    return "\n".join(out) + "\n"


def main(argv):
    game = DEFAULT_GAME
    if "--game" in argv:
        game = argv[argv.index("--game") + 1]
    en = english(game)
    rules = read_tsv(os.path.join(ROOT, "translation", "normalize_ja.tsv"))
    glossary = read_tsv(os.path.join(ROOT, "translation", "glossary_ja.tsv"), 3)
    ja = {}
    for k, v in read_tsv(os.path.join(ROOT, "translation", "strings_ja.tsv")):
        if k not in en:
            sys.exit("gametext.xml にない id: " + k)
        ja[k] = normalize(v, rules)

    os.makedirs(os.path.join(ROOT, "patch_data", "fonts"), exist_ok=True)
    tsv = os.path.join(ROOT, "patch_data", "strings_ja.tsv")
    with open(tsv, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Titan Souls 日本語化パッチの訳文（id<TAB>訳文）。ここにない id は英語のまま。\n")
        for k, v in ja.items():
            f.write("%s\t%s\n" % (k, v.replace("\n", "\\n")))
    print("訳文:", len(ja), "項目 →", tsv)

    os.makedirs(os.path.join(ROOT, "work"), exist_ok=True)
    font = os.path.join(ROOT, "work", "Andrios-Font-JP.ttf")
    orig_font = os.path.join(game, "IMG", "Andrios-Font.ttf")
    if os.path.exists(orig_font + ".orig"):
        orig_font += ".orig"
    build_font.main([orig_font, BDF_DIR, tsv, font, "--size", "12"])
    make_fontdiff.main(orig_font, font, os.path.join(ROOT, "patch_data", "fonts", "Andrios-Font-JP.diff"))

    rep = os.path.join(ROOT, "translation", "consistency_report.txt")
    with open(rep, "w", encoding="utf-8", newline="\n") as f:
        f.write(report(en, ja, glossary))
    print("レポート →", rep)

    if "--install" in argv:
        import subprocess
        exe = os.path.join(ROOT, "build", "TitanSoulsJP_Patch.exe")
        subprocess.run([exe, game, "-q"], check=True)


if __name__ == "__main__":
    main(sys.argv[1:])
