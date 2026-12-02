# ExecWeave

<!-- i18n-nav:start -->
<p align="center">
  <a href="README.md">English</a> |
  <a href="README.zh-TW.md">繁體中文</a> |
  <a href="README.zh-CN.md">简体中文</a> |
  <strong>日本語</strong> |
  <a href="README.ko.md">한국어</a> |
  <a href="README.fr.md">Français</a> |
  <a href="README.de.md">Deutsch</a> |
  <a href="README.ru.md">Русский</a>
</p>
<!-- i18n-nav:end -->

<p align="center">
  <a href="https://pypi.org/project/execweave/"><img src="https://img.shields.io/pypi/v/execweave" alt="PyPI"></a>
  <a href="https://github.com/Irish-kw/ExecWeave/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Irish-kw/ExecWeave/ci.yml?branch=main" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-PolyForm%20Noncommercial-blue" alt="License"></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/Irish-kw/ExecWeave/main/docs/assets/codex.gif" alt="ExecWeave live dashboard demo" width="100%">
</p>

## インストール

```bash
python -m pip install -U execweave
```

**複数ロールの Agent ワークフローでは、ExecWeave は記録された送信イベントに対応する受信イベントが観測されない引き継ぎを自動的に検出し、送信元と受信先のロールを特定して `graph.json` に `message_receive_not_observed` を記録します。これは観測上の欠落を示すものであり、配送失敗の証明ではありません。**

## クイックスタート

例を一つ選んで実行します。`--` は ExecWeave のオプションと起動するコマンドを区切ります。

```bash
execweave live --open -- claude
execweave live --open -- codex
execweave live --open -- agy
execweave live --open -- cursor
execweave live --open -- opencode
execweave live --open -- ollama serve
execweave record --open -- codex
execweave top -- codex
```

ExecWeave は、AI Agent と AI 支援開発ツール向けの local-first observability プロジェクトです。Provider 側のセマンティクスと OS runtime の証拠を 1 つのインタラクティブな Execution Graph に統合しつつ、証拠レイヤーの違いを明示的に保ちます。

最初の 5 行で Claude Code、OpenAI Codex、Google Antigravity（`agy`）、Cursor、OpenCode をそれぞれ起動します。`ollama serve` はローカルの Ollama サーバーを起動します。リクエストは別のターミナルから送信します。

対話型ターミナルでは、`live` は一回限りの pairing code を表示し、ブラウザーでそのコードを入力してからコマンドを起動します。

| モード | 確認するタイミングと場所 |
| --- | --- |
| `live` | 実行中にブラウザーでライブ Dashboard を確認します。`--open` でブラウザーが自動で開きます。 |
| `record` | 実行中に記録し、終了後に保存された `viewer.html` を確認します。`--open` は終了後に開きます。 |
| `top` | 別のターミナルウィンドウで実行中の状態を確認します。元のターミナルは Codex との対話に使えます。`--open` でブラウザーも開きます。 |

組み込みデモは Provider や hook のインストールなしで実行できます。完了後、`observation-negative/viewer.html` を開いてください。

```bash
python -m execweave.observation_demo --output-dir ./observation-negative
```

実行ディレクトリには `graph.json`、`viewer.html`、`conversations.json` が保存されます。ライブ実行では `finalization.json` も作成されます。

## ドキュメント

詳しいガイドは [ExecWeave wiki](https://github.com/Irish-kw/ExecWeave/wiki) にあります。

| ガイド | 内容 |
| --- | --- |
| [Dashboard](https://github.com/Irish-kw/ExecWeave/wiki/Dashboard) | Dashboard のタブ、実行ファイル、実行の再表示、GIF エクスポート |
| [CLI と連携](https://github.com/Irish-kw/ExecWeave/wiki/CLI-and-integrations) | Provider hook と承認、Ollama、LM Studio、LiteLLM Proxy、ゲートウェイ、フレームワークアダプター |
| [Runtime と証拠](https://github.com/Irish-kw/ExecWeave/wiki/Runtime-and-evidence) | 証拠モデル、観測上の欠落、`complete_from_source: true`、プライバシー、live 認証、Linux バックエンド |

## ライセンス

ExecWeave は **PolyForm Noncommercial License 1.0.0** の下で配布されます。詳細は [LICENSE](LICENSE) を参照してください。
