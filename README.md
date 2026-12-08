# Titan Souls 日本語化パッチ（非公式）

PC 版「Titan Souls」（Steam 版・Amazon Games 版）を日本語で表示する非公式パッチと、その翻訳・ビルド用のツールです。
言語メニューの「TITAN」（暗号文字の言語）の枠を「日本語」に置き換え、日本語の文字は東雲フォント（12 ドット）で表示します。

- ダウンロード: [Releases](../../releases/latest) の `TitanSouls_JP_Patch_v*.zip`
- 利用者向けの説明: [docs/README_dist.txt](docs/README_dist.txt)（配布 zip の README.txt）

## 使い方（要約）

1. zip を好きな場所にすべて展開する
2. ゲームを終了した状態で `TitanSoulsJP_Patch.exe` を実行し、「1」を入力して Enter（ゲームフォルダは自動で探す）
3. ゲームを起動する（言語は日本語になっている。OPTIONS → LANGUAGE で切り替え可。日本語は SPANISH の次）

元に戻すときは `アンインストール.bat`（または `TitanSoulsJP_Patch.exe` で「2」）。

このリポジトリにはゲームのデータや英語の原文は含めていません。訳文は id ごとの日本語だけで、フォントは
ゲームのフォントからの差分です。インストーラが利用者の PC のファイルから日本語版を組み立てます。

## しくみ

| 項目 | 内容 |
|---|---|
| エンジン | Acid Nerve の独自エンジン（32 ビット、MinGW、OpenGL）。`TITAN.exe` は Steam 版と Amazon Games 版で同じ |
| 文章 | `data\gametext.xml`。`<GameText id>` ごとに `<TextString language="english">` などが並ぶ（265 項目、英語で約 6,500 字）。言語の一覧は xml の言語名から作られ、言語メニューには言語名を大文字にしたものが文字コード順に並ぶ |
| 言語設定 | `data\config.txt` の `<language lang="…" />` |
| TITAN | 選ぶと全部の文字を `IMG\Titanese.ttf`（暗号文字）で描く言語。真理モード以外では、ボス名や老人の台詞もこの列の文を暗号文字で描く（exe が `"titan"` の列を直接読む） |
| 日本語の言語 | titan の列を言語名「日本語」の列に置き換える。UTF-8 の「日本語」は英字より後ろに並ぶので、SPANISH の次（元の TITAN の位置）に来る。暗号文字の表示は exe の 4 バイト（VA `0x56A44F` の命令の即値 `0x6EFFD4` "titan" → `0x6F00B0` "english"）を書き換えて英語の列から読ませる |
| 文字の描画 | fontstash＋stb_truetype。UTF-8 を読み、使う文字だけその場でアトラスに描く。フォントは `IMG\Andrios-Font.ttf`（1 ドット = 64 単位のドットフォント）だけ |
| フォント | 東雲ゴシック 12 ドット（BDF）の 1 ドットを 64×64 単位の正方形にして Andrios-Font に足す（かなと全角記号も東雲に置き換える）。ドットの格子に乗っているので、英字と同じくくっきり描かれる |
| ボタン表示 | 訳文の `#shoot#` `#roll#` `#run#` がボタンの絵になる。文の先頭に置くと絵が出ないので、前に文字を置く |

## フォルダ構成

```
tools/
  build_patch.py      訳文の正規化 → patch_data/strings_ja.tsv、フォント作成と差分、表記揺れレポート
  build_font.py       東雲フォント（BDF）の字形を Andrios-Font.ttf に足す
  make_fontdiff.py    元のフォントからの差分ファイルを作る（インストーラが当てる）
  apply_xml.py        gametext.xml の組み立て（開発用。インストーラと同じ処理）
  patch_exe.py        TITAN.exe の 4 バイトの書き換え（開発用。インストーラと同じ処理）
  make_release.py     配布 zip を作る
installer/Installer.cs   配布用インストーラ（.NET Framework 4 の csc でビルド）
patch_data/              配布 zip に入れる訳文 TSV とフォントの差分
translation/
  strings_ja.tsv          キーごとの手動訳（文章量が少ないので全て手で訳した）
  glossary_ja.tsv         用語集
  normalize_ja.tsv        後処理の正規化ルール
  consistency_report.txt  表記揺れレポート（用語集の訳語が無い訳文・カタカナ語の揺れ・ボタン記号・英単語の残り・未訳）
fonts/Shinonome_LICENSE.txt  東雲フォントのライセンス（東雲フォント本体は fonts/shinonome/ に各自で展開）
docs/                    配布用 README・リリースノート
.github/workflows/release.yml  v* タグで配布 zip を作って Releases に載せる
```

## ビルド手順

```powershell
# 東雲フォントを fonts/shinonome/ に展開しておく
#   http://openlab.ring.gr.jp/efont/dist/shinonome/shinonome-0.9.11p1.tar.bz2
pip install fonttools
cd tools
python build_patch.py                   # 訳文 TSV・フォントの差分・表記揺れレポート（--game でゲームフォルダを指定）
python make_release.py --version 1.0.0  # 配布 zip
```

PlayStation 版にしかない文章（`psn_*`、クロスセーブ、ソニーの表記など）は PC 版では表示されないので訳していません。

## ライセンス

- プログラムと訳文: MIT License（[LICENSE](LICENSE)）
- 日本語の文字: [東雲フォント](http://openlab.ring.gr.jp/efont/shinonome/)。パブリックドメイン（[fonts/Shinonome_LICENSE.txt](fonts/Shinonome_LICENSE.txt)）
- ゲームのフォント Andrios-Font（Copyright andrio- 2012、Creative Commons Attribution Share Alike）に日本語の字形を足して使う。フォントそのものは含めず、差分だけを配布する
