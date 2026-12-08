Titan Souls 日本語化パッチ（非公式）
====================================

PC 版「Titan Souls」（Steam 版・Amazon Games 版）のメニュー・ボス名・会話などを日本語で表示する非公式パッチです。

■ 対応
  PC 版「Titan Souls」（Steam 版・Amazon Games 版）

■ 入れ方
  1. この zip を好きな場所にすべて展開します。
  2. ゲームを終了した状態で TitanSoulsJP_Patch.exe を実行し、「1」を入力して Enter を押します。
     ゲームフォルダは自動で探します（Steam 版と Amazon Games 版の両方があるときは番号で選びます）。
     見つからないときは、TITAN.exe があるフォルダのパスを入力してください。
     「書き込めません」と出たときは、右クリックして「管理者として実行」してください。
  3. ゲームを起動します。言語は日本語に切り替わっています。

  言語は「OPTIONS（オプション）→ LANGUAGE（言語）」で切り替えられます。日本語は SPANISH の次です。
  初めてゲームを起動する前に入れた場合は、ゲームを起動してからこの設定で「日本語」を選んでください。

■ 元に戻し方
  アンインストール.bat を実行します（TitanSoulsJP_Patch.exe で「2」を選んでも同じです）。
  Steam の「ゲームファイルの整合性を確認」や、Amazon Games アプリの修復でも元に戻ります。
  （その場合は、オプションで言語を ENGLISH などに選び直してください）

■ 変更するファイル（元のファイルは「.orig」を付けて残します）
  data\gametext.xml       … 言語 TITAN の列を「日本語」の列に置き換える
  TITAN.exe               … 4 バイトだけ書き換える（下の「TITAN について」を参照）
  IMG\Andrios-Font.ttf    … ゲームのフォントに日本語の文字（東雲フォント 12 ドット）を足す
  data\config.txt         … 言語の設定を「日本語」にする
  セーブデータには触れません。

■ TITAN について
  ゲームには、すべての文字を暗号のような文字で表示する言語「TITAN」があります。
  このパッチは、言語メニューの TITAN の枠を「日本語」に置き換えます。
  真理（TRUTH）モード以外ではボス名などが暗号文字で表示されますが、この表示には元は TITAN の文が
  使われていました。TITAN をなくしても暗号文字が出るように、TITAN.exe の参照先を英語の文に変えています。

■ 注意
  ・非公式のパッチです。開発元・販売元への問い合わせはしないでください。利用は自己責任でお願いします。
  ・ゲームの更新でファイルが置き換わったときは、もう一度インストールしてください。
  ・PlayStation 版にしかない文章（PSN・クロスセーブなど）は英語のままです。
  ・スタッフクレジットは英語のままです。

■ フォント
  ・日本語の文字: 東雲フォント（東雲ゴシック 12 ドット）http://openlab.ring.gr.jp/efont/shinonome/
    パブリックドメイン（fonts\Shinonome_LICENSE.txt）
  ・ゲームのフォント Andrios-Font（Copyright andrio- 2012、Creative Commons Attribution Share Alike）に
    日本語の文字を足して使います。ゲームのフォントそのものは同梱せず、お使いの PC にあるフォントに
    差分（patch_data\fonts\Andrios-Font-JP.diff）を当てて作ります。

■ ライセンス
  プログラムと訳文: MIT License（LICENSE.txt）
