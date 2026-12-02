# Linux向けZENZランタイムの構築

## 概要

MozkeyのZENZライブ補正機能をLinux環境で利用するための構築手順です。

既存のmacOS向けPOSIXランタイムをベースとして、Linuxにおけるプロセス起動、プロセス監視、Unixドメインソケット通信に対応しています。

## ランタイム構成

```text
mozc_server
└── mozc_zenz_scorer
    └── mozc_zenz_guard
        └── llama-server
```

ZENZモデルの推論にはllama.cppを使用します。

## 必要な環境

- Linux x86_64
- Git
- Bazelisk
- C++コンパイラ
- CMake
- Ninja
- curl
- Python 3

現在はArch LinuxにおけるCPU推論で動作確認を行っています。

## 固定ソースバージョン

### llama.cpp

- Repository: https://github.com/ggml-org/llama.cpp.git
- Tag: `v0.7.0`
- Commit: `620d2225cc436ab0b001e3200e590e3b286ef9ab`

### ZENZモデル

- Repository: https://huggingface.co/Miwa-Keita/zenz-v3.2-small-gguf
- Revision: `c67e03e07d215c869f591b274c1631170d3e11fe`
- Original filename: `ggml-model-Q5_K_M.gguf`
- Runtime filename: `zenz-v3.2-small-Q5_K_M.gguf`
- SHA-256: `29c223d4c23327b80fd13ebb5ab2555057a46317997d5da391584ffbef0db673`

## llama.cppの取得

以下のコマンドはリポジトリのルートから実行してください。

```bash
mkdir -p dist/zenz-runtime

git clone \
    --depth 1 \
    --branch v0.7.0 \
    https://github.com/ggml-org/llama.cpp.git \
    dist/zenz-runtime/llama.cpp
```

取得したコミットを確認します。

```bash
git -C dist/zenz-runtime/llama.cpp rev-parse HEAD
```

固定ソースバージョンに記載されたコミットと一致していることを確認してください。

## 互換性パッチの適用

ZENZモデルのトークナイザーへの対応と、Linux上でのプロセス監視に必要なパッチを適用します。

```bash
git -C dist/zenz-runtime/llama.cpp apply \
    --check \
    "$PWD/src/mac/installer/zenz_runtime/patches/llama-vocab-gpt2-small-japanese-char.patch"

git -C dist/zenz-runtime/llama.cpp apply \
    "$PWD/src/mac/installer/zenz_runtime/patches/llama-vocab-gpt2-small-japanese-char.patch"
```

```bash
git -C dist/zenz-runtime/llama.cpp apply \
    --check \
    "$PWD/src/unix/installer/zenz_runtime/patches/llama-server-linux.patch"

git -C dist/zenz-runtime/llama.cpp apply \
    "$PWD/src/unix/installer/zenz_runtime/patches/llama-server-linux.patch"
```

## llama-serverのビルド

```bash
cmake \
    -S dist/zenz-runtime/llama.cpp \
    -B dist/zenz-runtime/build \
    -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_SHARED_LIBS=OFF \
    -DGGML_NATIVE=ON \
    -DGGML_VULKAN=OFF \
    -DGGML_CUDA=OFF \
    -DLLAMA_BUILD_TESTS=OFF \
    -DLLAMA_BUILD_EXAMPLES=OFF \
    -DLLAMA_BUILD_SERVER=ON \
    -DLLAMA_BUILD_UI=OFF \
    -DLLAMA_USE_PREBUILT_UI=OFF
```

```bash
cmake --build dist/zenz-runtime/build \
    --target llama-server \
    --parallel 8
```

この構成はビルドを実行するCPU向けに最適化されます。他のCPUへのバイナリ配布を想定した構成ではありません。

## ZENZモデルの取得

```bash
mkdir -p dist/zenz-runtime/runtime/models

curl --fail --location \
    "https://huggingface.co/Miwa-Keita/zenz-v3.2-small-gguf/resolve/c67e03e07d215c869f591b274c1631170d3e11fe/ggml-model-Q5_K_M.gguf" \
    --output dist/zenz-runtime/runtime/models/zenz-v3.2-small-Q5_K_M.gguf
```

SHA-256を確認します。

```bash
sha256sum \
    dist/zenz-runtime/runtime/models/zenz-v3.2-small-Q5_K_M.gguf
```

固定ソースバージョンに記載されたSHA-256と一致しない場合は、インストールしないでください。

## ZENZヘルパーのビルド

```bash
cd src

bazelisk build \
    --config oss_linux \
    --config release_build \
    //zenz_scorer:mozc_zenz_scorer \
    //zenz_scorer:mozc_zenz_guard
```

## ランタイムのインストール

既存のMozkeyおよびZENZランタイムが動作している場合は、安全に停止してからインストールしてください。

以下のコマンドは `src` ディレクトリで実行します。

```bash
sudo install -d -m755 \
    /usr/lib/mozkey/ZenzRuntime/models
```

```bash
sudo install -m755 \
    bazel-bin/zenz_scorer/mozc_zenz_scorer \
    bazel-bin/zenz_scorer/mozc_zenz_guard \
    ../dist/zenz-runtime/build/bin/llama-server \
    /usr/lib/mozkey/ZenzRuntime/
```

```bash
sudo install -m644 \
    ../dist/zenz-runtime/runtime/models/zenz-v3.2-small-Q5_K_M.gguf \
    /usr/lib/mozkey/ZenzRuntime/models/
```

インストール後のディレクトリ構成は以下のとおりです。

```text
/usr/lib/mozkey/ZenzRuntime/
├── mozc_zenz_scorer
├── mozc_zenz_guard
├── llama-server
└── models/
    └── zenz-v3.2-small-Q5_K_M.gguf
```

## ZENZライブ補正の有効化

Mozkeyの設定ツールを起動します。

```bash
/usr/lib/mozkey/mozc_tool --mode=config_dialog
```

ライブ変換とZENZライブ補正を有効にしてください。

ZENZランタイムはMozkeyから必要に応じて起動されるため、通常利用時にllama-serverを手動で起動する必要はありません。

## 動作確認

日本語入力を行った後、関連するプロセスを確認します。

```bash
ps -eo pid,ppid,comm | grep -E \
    'mozc_server|mozc_zenz|llama-server'
```

Unixドメインソケットを確認します。

```bash
command ss -xlpn | grep mozc_zenz
```

プロセスの存在だけでは推論の成功を保証できません。ZENZの有効時と無効時の変換結果を比較するなど、実際の日本語入力でも動作を確認してください。

## 検証済み項目

開発環境では以下の動作を確認しています。

- ZENZモデルの読み込みとCPU推論
- Unixドメインソケット経由の推論リクエスト
- Mozkeyからのランタイム自動起動
- Fcitx5におけるZENZライブ補正
- ランタイムの正常終了
- Scorer、Guard、llama-serverの異常終了時の関連プロセス終了
- 残存ソケットからの再起動

## 制限事項

- Arch Linux x86_64以外の環境では未検証です。
- GPU推論は未検証です。
- クリーンな環境からの一連の構築手順は未検証です。
- 正式なLinux向けパッケージングおよびビルド検証機構は未実装です。
- 長時間稼働時の安定性は未検証です。
- Linux版の包括的なセキュリティ監査は実施していません。
- ZENZによるライブ補正が意図しない変換結果を生成する場合があります。

## ライセンス

- llama.cpp / ggml: MIT License
- ZENZ v3.2-small GGUF: Apache License 2.0

モデルおよびコンパイル済みランタイムは、新規のGitコミットに含めません。

再配布する場合は、各プロジェクトのライセンスおよび著作権表示に関する条件を確認してください。

既存のランタイムに関するライセンス情報は、以下を参照してください。

- [Third-party notices](../THIRD_PARTY_NOTICES.md)
- [ZENZ runtime licenses](../src/mac/installer/zenz_runtime/licenses/)

## 関連ドキュメント

- [Mozkey for Linux (Fcitx5)](linux-fcitx5.md)
- [Linux向け追加辞書の生成](linux-dictionary.md)
- [macOS Zenz runtime assets](../src/mac/installer/zenz_runtime/README.md)
