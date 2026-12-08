// Titan Souls 日本語化パッチ インストーラ
// .NET Framework 4 の csc.exe でビルド（外部ライブラリ不要）。
//
// 1. data\gametext.xml: 各 GameText の <TextString language="titan">（暗号文字の言語 TITAN）を
//    <TextString language="日本語"> に置き換える。訳文は patch_data\strings_ja.tsv（訳のない項目は英語を写す）。
//    言語メニューは言語名の文字コード順なので、「日本語」は SPANISH の次（元の TITAN の位置）に来る。
// 2. TITAN.exe: 真理モード以外でボス名や台詞を暗号文字で描くとき exe は titan の列を読むので、
//    読む列を english に変える（4 バイト。VA 0x56A44F の命令の即値 0x6EFFD4 "titan" → 0x6F00B0 "english"）。
// 3. IMG\Andrios-Font.ttf: 東雲 12 ドットの日本語を足したものにする。ゲームのフォントは配布しないので、利用者の
//    元のフォントに差分（patch_data\fonts\Andrios-Font-JP.diff、tools/make_fontdiff.py の形式）を当てて作る。
// 4. data\config.txt: 言語を「日本語」にする。
// 元のファイルは *.orig として残すので、アンインストールで元に戻せる。組み立て方は tools/apply_xml.py・patch_exe.py と同じ。
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Security;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

static class Program
{
    const string TITLE = "Titan Souls 日本語化パッチ";
    const string EXE = "TITAN.exe";
    const string LANG = "日本語";
    static readonly string XML = Path.Combine("data", "gametext.xml");
    static readonly string CONFIG = Path.Combine("data", "config.txt");
    static readonly string FONT = Path.Combine("IMG", "Andrios-Font.ttf");
    const string FONT_DIFF = "Andrios-Font-JP.diff";
    const int EXE_OFFSET = 0x169852;
    static readonly byte[] EXE_ORIG = { 0xD4, 0xFF, 0x6E, 0x00 };
    static readonly byte[] EXE_NEW = { 0xB0, 0x00, 0x6F, 0x00 };
    const long EXE_SIZE = 3264000;
    static readonly UTF8Encoding Utf8Bom = new UTF8Encoding(true);

    static int Main(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        Console.WriteLine(TITLE);
        Console.WriteLine(new string('-', 60));
        bool uninstall = args.Any(a => a == "/u" || a == "-u" || a == "--uninstall");
        bool quiet = args.Any(a => a == "/q" || a == "-q");
        string gameArg = args.FirstOrDefault(a => !a.StartsWith("/") && !a.StartsWith("-"));
        try
        {
            string game = FindGame(gameArg, quiet);
            if (game == null) { Pause(quiet); return 1; }
            Console.WriteLine("ゲームフォルダ: " + game);
            if (!uninstall && !quiet)
            {
                Console.WriteLine();
                Console.WriteLine("  1) 日本語化する（再インストールも同じ）");
                Console.WriteLine("  2) 元に戻す（アンインストール）");
                Console.Write("番号を入力して Enter: ");
                string s = (Console.ReadLine() ?? "").Trim();
                if (s == "2") uninstall = true;
                else if (s != "1") { Console.WriteLine("中止しました。"); Pause(quiet); return 1; }
            }
            if (GameRunning(game))
                throw new Exception("ゲームが起動中です。終了してから実行してください。");
            if (uninstall)
                Console.WriteLine(Uninstall(game) ? "元に戻しました（言語は英語になります）。" : "日本語化は適用されていません。");
            else
            {
                Install(game);
                Console.WriteLine();
                Console.WriteLine("日本語化が完了しました。ゲームを起動してください。");
                Console.WriteLine("（言語は「OPTIONS → LANGUAGE」で切り替えられます。日本語は SPANISH の次です）");
            }
            Pause(quiet);
            return 0;
        }
        catch (UnauthorizedAccessException)
        {
            Console.WriteLine();
            Console.WriteLine("エラー: ゲームフォルダに書き込めません。");
            Console.WriteLine("TitanSoulsJP_Patch.exe を右クリックして「管理者として実行」してください。");
            Pause(quiet);
            return 2;
        }
        catch (Exception ex)
        {
            Console.WriteLine();
            Console.WriteLine("エラー: " + ex.Message);
            Pause(quiet);
            return 2;
        }
    }

    static void Pause(bool quiet)
    {
        if (quiet) return;
        Console.WriteLine("Enter キーで終了します。");
        Console.ReadLine();
    }

    static string HereDir() { return AppDomain.CurrentDomain.BaseDirectory; }

    static bool IsGame(string dir)
    {
        return !string.IsNullOrEmpty(dir) && File.Exists(Path.Combine(dir, EXE))
            && (File.Exists(Path.Combine(dir, XML)) || File.Exists(Path.Combine(dir, XML) + ".orig"));
    }

    static IEnumerable<string> SteamLibraries()
    {
        var roots = new List<string>();
        foreach (var env in new[] { "ProgramFiles(x86)", "ProgramFiles" })
        {
            string pf = Environment.GetEnvironmentVariable(env);
            if (!string.IsNullOrEmpty(pf)) roots.Add(Path.Combine(pf, "Steam"));
        }
        foreach (var root in roots)
        {
            yield return root;
            string vdf = Path.Combine(root, "steamapps", "libraryfolders.vdf");
            if (!File.Exists(vdf)) continue;
            string text;
            try { text = File.ReadAllText(vdf); } catch { continue; }
            foreach (Match m in Regex.Matches(text, "\"path\"\\s+\"([^\"]+)\""))
                yield return m.Groups[1].Value.Replace(@"\\", @"\");
        }
    }

    static string FindGame(string arg, bool quiet)
    {
        var cands = new List<string> { arg, HereDir(), Path.GetDirectoryName(HereDir().TrimEnd('\\')) };
        foreach (var lib in SteamLibraries())
            cands.Add(Path.Combine(lib, "steamapps", "common", "Titan Souls"));
        foreach (var d in new[] { "C", "D", "E", "F", "G" })
            cands.Add(d + @":\Amazon Games\Library\Titan Souls");
        var found = new List<string>();
        foreach (var c in cands)
            if (IsGame(c) && !found.Any(f => string.Equals(f, Path.GetFullPath(c).TrimEnd('\\'), StringComparison.OrdinalIgnoreCase)))
                found.Add(Path.GetFullPath(c).TrimEnd('\\'));
        if (found.Count == 1 || (found.Count > 1 && (quiet || !string.IsNullOrEmpty(arg)))) return found[0];
        if (found.Count > 1)
        {
            Console.WriteLine("ゲームフォルダが複数見つかりました。");
            for (int i = 0; i < found.Count; i++) Console.WriteLine("  " + (i + 1) + ") " + found[i]);
            Console.Write("番号を入力して Enter: ");
            int n;
            if (int.TryParse((Console.ReadLine() ?? "").Trim(), out n) && n >= 1 && n <= found.Count) return found[n - 1];
            Console.WriteLine("中止しました。");
            return null;
        }
        if (quiet) { Console.WriteLine("ゲームフォルダが見つかりません。"); return null; }
        Console.WriteLine("ゲームフォルダ（TITAN.exe と data フォルダがあるフォルダ）が見つかりませんでした。");
        Console.Write("フォルダのパスを入力して Enter: ");
        string p = (Console.ReadLine() ?? "").Trim().Trim('"');
        if (IsGame(p)) return Path.GetFullPath(p);
        Console.WriteLine("TITAN.exe / data\\gametext.xml が見つかりません: " + p);
        return null;
    }

    static bool GameRunning(string game)
    {
        string exe = Path.GetFullPath(Path.Combine(game, EXE));
        foreach (var p in Process.GetProcessesByName("TITAN"))
        {
            try
            {
                if (string.Equals(Path.GetFullPath(p.MainModule.FileName), exe, StringComparison.OrdinalIgnoreCase))
                    return true;
            }
            catch { return true; }  // 調べられないときは念のため起動中とみなす
        }
        return false;
    }

    // ------------------------------------------------------------ 訳文
    static Dictionary<string, string> LoadTsv()
    {
        string path = Path.Combine(HereDir(), "patch_data", "strings_ja.tsv");
        if (!File.Exists(path))
            throw new Exception("patch_data\\strings_ja.tsv が見つかりません。zip をすべて展開してください。");
        var d = new Dictionary<string, string>();
        foreach (var line in File.ReadAllLines(path, new UTF8Encoding(false)))
        {
            if (line.Length == 0 || line.StartsWith("#")) continue;
            int t = line.IndexOf('\t');
            if (t <= 0) continue;
            d[line.Substring(0, t)] = line.Substring(t + 1).Replace("\\n", "\n");
        }
        return d;
    }

    static readonly Regex Block = new Regex(@"<GameText id=""([^""]*)"">.*?</GameText>", RegexOptions.Singleline);
    static readonly Regex EngLine = new Regex(@"<TextString language=""english"">(.*?)</TextString>", RegexOptions.Singleline);
    static readonly Regex TitanLine = new Regex(@"([ \t]*)<TextString language=""titan"">.*?</TextString>", RegexOptions.Singleline);

    static string Assemble(string src, Dictionary<string, string> ja, out int hit, out int blocks)
    {
        var used = new HashSet<string>();
        int n = 0;
        string result = Block.Replace(src, m =>
        {
            string id = m.Groups[1].Value;
            string body = m.Value;
            var e = EngLine.Match(body);
            var t = TitanLine.Match(body);
            if (!e.Success || !t.Success) return body;
            n++;
            string val = ja.ContainsKey(id) ? SecurityElement.Escape(ja[id]) : e.Groups[1].Value;
            if (ja.ContainsKey(id)) used.Add(id);
            return body.Substring(0, t.Index) + t.Groups[1].Value
                + "<TextString language=\"" + LANG + "\">" + val + "</TextString>" + body.Substring(t.Index + t.Length);
        });
        hit = used.Count;
        blocks = n;
        return result;
    }

    // ------------------------------------------------------------ インストール
    static void Backup(string path)
    {
        if (!File.Exists(path + ".orig")) File.Copy(path, path + ".orig");
    }

    static void SetLanguage(string game, string lang)
    {
        string path = Path.Combine(game, CONFIG);
        if (!File.Exists(path)) return;  // 初回起動前は無い。ゲームが英語で作るので、オプションで切り替える
        string text = File.ReadAllText(path, Encoding.UTF8);
        string next = Regex.Replace(text, "<language lang=\"[^\"]*\"", "<language lang=\"" + lang + "\"");
        if (next != text) File.WriteAllText(path, next, new UTF8Encoding(false));
    }

    static byte[] Sha256(byte[] d)
    {
        using (var h = SHA256.Create()) return h.ComputeHash(d);
    }

    static bool Same(byte[] a, int off, byte[] b)
    {
        for (int i = 0; i < b.Length; i++) if (a[off + i] != b[i]) return false;
        return true;
    }

    // tools/make_fontdiff.py の差分を当てる
    static byte[] ApplyDiff(byte[] orig, byte[] diff)
    {
        if (diff.Length < 84 || Encoding.ASCII.GetString(diff, 0, 8) != "TSJPDIF1")
            throw new Exception("フォントの差分ファイルが壊れています。zip を展開し直してください。");
        if (!Same(diff, 8, Sha256(orig)))
        {
            if (Same(diff, 40, Sha256(orig)))
                throw new Exception("Andrios-Font.ttf はすでに日本語版ですが、元のファイル（.orig）がありません。\n"
                    + "Steam の「ゲームファイルの整合性を確認」や Amazon Games アプリの修復でゲームを元に戻してから、もう一度実行してください。");
            throw new Exception("IMG\\Andrios-Font.ttf が想定と違います（対応していない版の可能性があります）。");
        }
        int size = BitConverter.ToInt32(diff, 72), count = BitConverter.ToInt32(diff, 76), o = 80;
        var ms = new MemoryStream(size);
        for (int k = 0; k < count; k++)
        {
            byte op = diff[o++];
            if (op == 0)
            {
                int pos = BitConverter.ToInt32(diff, o), len = BitConverter.ToInt32(diff, o + 4);
                o += 8;
                ms.Write(orig, pos, len);
            }
            else
            {
                int len = BitConverter.ToInt32(diff, o);
                o += 4;
                ms.Write(diff, o, len);
                o += len;
            }
        }
        byte[] r = ms.ToArray();
        if (r.Length != size || !Same(diff, 40, Sha256(r)))
            throw new Exception("フォントの差分を当てられませんでした。zip を展開し直してください。");
        return r;
    }

    static bool BytesAt(byte[] d, int off, byte[] want)
    {
        if (off + want.Length > d.Length) return false;
        for (int i = 0; i < want.Length; i++) if (d[off + i] != want[i]) return false;
        return true;
    }

    static void PatchExe(string game)
    {
        string exe = Path.Combine(game, EXE);
        byte[] d = File.ReadAllBytes(exe);
        if (d.Length == EXE_SIZE && BytesAt(d, EXE_OFFSET, EXE_NEW))
        {
            Console.WriteLine("TITAN.exe: 書き換え済みです。");
            return;
        }
        if (d.Length != EXE_SIZE || !BytesAt(d, EXE_OFFSET, EXE_ORIG))
            throw new Exception("TITAN.exe が想定と違います（対応していない版の可能性があります）。");
        Backup(exe);
        Array.Copy(EXE_NEW, 0, d, EXE_OFFSET, EXE_NEW.Length);
        File.WriteAllBytes(exe, d);
        Console.WriteLine("TITAN.exe: 4 バイトを書き換えました（暗号文字の表示に英語の文を使う）。");
    }

    static void Install(string game)
    {
        var ja = LoadTsv();
        string diff = Path.Combine(HereDir(), "patch_data", "fonts", FONT_DIFF);
        if (!File.Exists(diff)) throw new Exception("patch_data\\fonts\\" + FONT_DIFF + " が見つかりません。zip をすべて展開してください。");
        string target = Path.Combine(game, FONT);
        byte[] fontJp = ApplyDiff(File.ReadAllBytes(File.Exists(target + ".orig") ? target + ".orig" : target),
                                  File.ReadAllBytes(diff));

        string xml = Path.Combine(game, XML);
        string src;
        if (File.Exists(xml + ".orig"))
        {
            Console.WriteLine("gametext.xml.orig（元のファイル）を読み込んでいます…");
            src = File.ReadAllText(xml + ".orig", Encoding.UTF8);
        }
        else
        {
            Console.WriteLine("gametext.xml を読み込んでいます…");
            src = File.ReadAllText(xml, Encoding.UTF8);
            if (src.Contains("language=\"" + LANG + "\""))
                throw new Exception("gametext.xml はすでに書き換えられていますが、元のファイル（.orig）がありません。\n"
                    + "Steam の「ゲームファイルの整合性を確認」や Amazon Games アプリの修復でゲームを元に戻してから、もう一度実行してください。");
        }
        int hit, blocks;
        string dst = Assemble(src, ja, out hit, out blocks);
        if (blocks == 0 || hit < ja.Count)
            throw new Exception("gametext.xml の項目が訳文と合いません（対応していない版の可能性があります）。");

        // 先に exe を確かめてから書き込む（対応していない版なら何も変えない）
        PatchExe(game);
        Backup(xml);
        File.WriteAllText(xml, dst, Utf8Bom);
        Console.WriteLine("文章: " + blocks + " 項目のうち " + hit + " 項目を日本語にしました（残りは英語のまま）。");

        Backup(target);
        File.WriteAllBytes(target, fontJp);
        Console.WriteLine("フォント: Andrios-Font.ttf に日本語（東雲 12 ドット）を足したものに差し替えました。");

        SetLanguage(game, LANG);
    }

    static bool Uninstall(string game)
    {
        bool any = false;
        foreach (var f in new[] { Path.Combine(game, XML), Path.Combine(game, FONT), Path.Combine(game, EXE) })
        {
            if (!File.Exists(f + ".orig")) continue;
            File.Copy(f + ".orig", f, true);
            File.Delete(f + ".orig");
            any = true;
        }
        // 言語が「日本語」のままだとゲームが英語に戻せないことがあるので、英語にしておく
        SetLanguage(game, "english");
        return any;
    }
}
