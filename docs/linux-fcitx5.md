# Mozkey for Linux (Fcitx5)

## 概要

Mozkeyの実験的なFcitx5対応です。

Mozkey v1.1.0をベースに、Fcitx5フロントエンドの移植、ライブ変換、ZENZによるライブ補正、辞書生成ツールのLinux対応を行っています。

本ブランチは非公式の開発ブランチであり、正式なリリースではありません。

## 動作確認環境

- OS: Arch Linux
- Architecture: x86_64
- Input method framework: Fcitx5
- Build system: Bazelisk
- ZENZ inference: CPU

## 実装済み機能

- Fcitx5による日本語入力
- 通常変換
- ライブ変換
- ZENZライブ補正
- ユーザー辞書ツール
- 設定ツール
- 候補ウィンドウの表示
- Pythonによる追加辞書の生成
- ZENZランタイムのプロセス監視

## 必要なビルド環境

- Git
- Bazelisk
- C++コンパイラ（GCCまたはClang）
- pkg-config
- Qt 6
- Fcitx5

追加辞書の生成にはPython、ZENZランタイムの構築にはCMakeとNinjaが必要です。

### pkg-configによる依存関係の確認

```bash
pkg-config --modversion Qt6Core Qt6Gui Qt6Widgets
pkg-config --modversion Fcitx5Core Fcitx5Module
```

各ライブラリのバージョンが表示されることを確認してください。

Bazelのバージョンは、リポジトリ内の設定に従ってBazeliskで管理してください。

基本的なLinux向けビルド環境については、[既存のLinuxビルドドキュメント](build_mozc_for_linux.md)も参照してください。

## ビルド

リポジトリのルートから `src` ディレクトリに移動します。

```bash
cd src
```

Mozkey本体、設定・辞書ツール、レンダラー、Fcitx5プラグインをビルドします。

```bash
bazelisk build \
    --config oss_linux \
    --config release_build \
    //server:mozc_server \
    //gui/tool:mozc_tool \
    //renderer/qt:mozc_renderer \
    //unix/fcitx5:fcitx5-mozkey.so
```

## インストール

以下はArch Linux向けの手動インストール手順です。

```bash
sudo install -d /usr/lib/mozkey
sudo install -d /usr/lib/fcitx5
sudo install -d /usr/share/fcitx5/addon
sudo install -d /usr/share/fcitx5/inputmethod
```

```bash
sudo install -m755 \
    bazel-bin/server/mozc_server \
    bazel-bin/gui/tool/mozc_tool \
    bazel-bin/renderer/qt/mozc_renderer \
    /usr/lib/mozkey/
```

```bash
sudo install -m755 \
    bazel-bin/unix/fcitx5/fcitx5-mozkey.so \
    /usr/lib/fcitx5/
```

```bash
sudo install -m644 \
    unix/fcitx5/mozc-addon.conf \
    /usr/share/fcitx5/addon/mozkey.conf

sudo install -m644 \
    unix/fcitx5/mozc.conf \
    /usr/share/fcitx5/inputmethod/mozkey.conf
```

インストール後、Fcitx5を再起動し、入力メソッドの設定からMozkeyを追加してください。

## インストール先

| Component | Path |
|---|---|
| Mozkey server | `/usr/lib/mozkey/mozc_server` |
| Mozkey tool | `/usr/lib/mozkey/mozc_tool` |
| Mozkey renderer | `/usr/lib/mozkey/mozc_renderer` |
| Fcitx5 plugin | `/usr/lib/fcitx5/fcitx5-mozkey.so` |
| Addon configuration | `/usr/share/fcitx5/addon/mozkey.conf` |
| Input method configuration | `/usr/share/fcitx5/inputmethod/mozkey.conf` |
| ZENZ runtime | `/usr/lib/mozkey/ZenzRuntime/` |

## ライブ変換とZENZ

ライブ変換とZENZライブ補正は設定ツールから有効にできます。

```bash
/usr/lib/mozkey/mozc_tool --mode=config_dialog
```

ZENZライブ補正を利用する場合は、別途ZENZランタイムの構築と配置が必要です。

## 開発状況と制限事項

- Arch Linux x86_64以外の環境では未検証です。
- 自動インストーラーおよびディストリビューション向けパッケージは未実装です。
- クリーンな環境でのビルド手順の再現性は未検証です。
- 長時間稼働時の安定性は未検証です。
- Linux版の包括的なセキュリティ監査は実施していません。
- ZENZによる変換候補が意図した結果と異なる場合があります。

## Credits

- Mozc: https://github.com/google/mozc
- Mozkey: https://github.com/koyasi777/mozkey
- Fcitx5 frontend port: https://github.com/soichi11208/fcitx5-mozkey
- Fcitx5 frontend source revision: `e42f4071c4f71e0a42ae259fac3c828431aef20d`
- llama.cpp: https://github.com/ggml-org/llama.cpp
- ZENZ: https://huggingface.co/Miwa-Keita/zenz-v3.2-small-gguf

既存の著作権表示およびライセンスは各プロジェクトに帰属します。

詳細については、リポジトリ内の `LICENSE` および `THIRD_PARTY_NOTICES.md` を参照してください。
