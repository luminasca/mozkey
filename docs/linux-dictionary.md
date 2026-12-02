# Linux向け追加辞書の生成

## 概要

Linux環境で追加辞書を生成できるように、既存のPowerShellベースの辞書生成ツールをPythonへ移植しています。

公開用のソースコードでは、生成済みの追加辞書を必要としない `sample` プロファイルを使用します。

## 必要な環境

- Python 3
- Git
- Bash
- Bazelisk
- 辞書生成に必要な外部コマンド
- 辞書データ取得のためのインターネット接続

## 辞書プロファイル

| Profile | Description |
|---|---|
| sample | リポジトリに含まれるサンプル辞書 |
| daily | 日常利用向けの追加辞書 |
| daily_core | Merge-UT、人名辞書、構文ガード辞書 |
| rich | 語彙を拡張した辞書 |
| max | 収録語彙を重視した辞書 |

Linux環境では `daily_core` プロファイルを使用した動作確認を行っています。

## 追加辞書の生成

以下のコマンドはリポジトリのルートで実行してください。

### 1. Merge-UT辞書の取得と生成

```bash
python3 tools/dictionary/import_merge_ut.py
```

### 2. 人名辞書の取得

```bash
python3 tools/dictionary/import_personal_names.py
```

### 3. 日常利用向け辞書の生成と検証

```bash
python3 tools/dictionary/profile_merge_ut.py --profile daily

python3 tools/dictionary/check_merge_ut_profile.py --profile daily
```

### 4. 構文ガード辞書の生成

```bash
python3 tools/dictionary/generate_syntax_guard_dictionary.py
```

### 5. 人名辞書のプロファイル生成

```bash
python3 tools/dictionary/profile_personal_names.py
```

### 6. daily_coreプロファイルへの切り替え

```bash
python3 tools/dictionary/use_merge_ut_profile.py --profile daily_core
```

daily_coreでは、ニコニコ大百科およびPixiv百科事典由来の追加辞書を使用しません。

## Mozkeyサーバーの再ビルド

```bash
cd src

bazelisk build \
    --config oss_linux \
    --config release_build \
    //server:mozc_server
```

生成されたサーバーを使用するには、既存のMozkeyサーバーを安全に停止したうえで、ビルド済みの実行ファイルをインストールしてください。

## sampleプロファイルへの復帰

リポジトリのルートで以下を実行します。

```bash
python3 tools/dictionary/use_merge_ut_profile.py --profile sample
```

プロファイルの切り替えだけでは、インストール済みのMozkeyには反映されません。再ビルドと再インストールが必要です。

## ライセンスと再配布

追加辞書には複数の外部データソースが使用されています。

生成済み辞書や、それらを組み込んだバイナリを再配布する場合は、各データソースのライセンス、著作権表示、再配布条件を確認してください。

本ブランチでは、新たに生成した辞書データをGitにコミットしない方針としています。

詳細は以下を参照してください。

- [Third-party notices](../THIRD_PARTY_NOTICES.md)
- [Dictionary README](../src/data/dictionary_koyasi/README.md)

## 制限事項

- Arch Linux x86_64での動作確認を行っています。
- クリーンな環境での生成手順の再現性は未検証です。
- daily_core以外の追加辞書プロファイルについては、Linux環境での一連の生成・動作試験を完了していません。
- 追加辞書の使用によって、すべての変換精度が向上するとは限りません。

## 関連ドキュメント

- [Mozkey for Linux (Fcitx5)](linux-fcitx5.md)
- [ZENZランタイムの構築とインストール](linux-zenz-runtime.md)
