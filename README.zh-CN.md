# ExecWeave

<!-- i18n-nav:start -->
<p align="center">
  <a href="README.md">English</a> |
  <a href="README.zh-TW.md">繁體中文</a> |
  <strong>简体中文</strong> |
  <a href="README.ja.md">日本語</a> |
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
  <img src="https://raw.githubusercontent.com/Irish-kw/ExecWeave/main/docs/assets/codex.gif" alt="ExecWeave 实时 Dashboard 演示" width="100%">
</p>

## 安装

```bash
python -m pip install -U execweave
```

**在多角色 Agent 工作流中，ExecWeave 会自动标记已记录发送事件、但未观察到对应接收事件的交接，指出发送方和接收角色，并将 `message_receive_not_observed` 写入 `graph.json`。这表示观测存在缺口，并不能证明消息传递失败。**

## 快速开始

选择一行运行即可。`--` 左侧是 ExecWeave 的选项，右侧是它要启动的命令。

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

ExecWeave 是一个 local-first 的 AI Agent 与 AI 开发工具可观测性项目。它把 Provider 层语义与操作系统运行时证据整合到同一个交互式 Execution Graph 中，同时保留不同证据层级之间的边界。

前五行分别启动 Claude Code、OpenAI Codex、Google Antigravity（`agy`）、Cursor 和 OpenCode。`ollama serve` 启动本地 Ollama 服务器，可从另一个终端发送请求。

在交互式终端中，`live` 会先显示一次性 pairing code，等你在浏览器中输入后才启动命令。

| 模式 | 何时、在哪里查看 |
| --- | --- |
| `live` | 运行期间在浏览器查看实时 Dashboard。加 `--open` 会自动打开浏览器。 |
| `record` | 运行期间采集，结束后查看保存的 `viewer.html`。加 `--open` 会在命令退出后自动打开。 |
| `top` | 运行期间在另一个终端窗口查看实时状态，原终端仍可与 Codex 交互。加 `--open` 也会打开浏览器。 |

也可以先运行内置示例，无需安装 Provider 或 hook。完成后打开 `observation-negative/viewer.html`。

```bash
python -m execweave.observation_demo --output-dir ./observation-negative
```

运行目录包含 `graph.json`、`viewer.html` 和 `conversations.json`。实时运行还会写入 `finalization.json`。

## 文档

详细指南请见 [ExecWeave wiki](https://github.com/Irish-kw/ExecWeave/wiki)。

| 指南 | 内容 |
| --- | --- |
| [Dashboard](https://github.com/Irish-kw/ExecWeave/wiki/Dashboard) | Dashboard 标签页、运行文件、重新打开运行、GIF 导出 |
| [CLI 与集成](https://github.com/Irish-kw/ExecWeave/wiki/CLI-and-integrations) | Provider hook 与授权、Ollama、LM Studio、LiteLLM Proxy、gateway、framework adapter |
| [Runtime 与证据](https://github.com/Irish-kw/ExecWeave/wiki/Runtime-and-evidence) | 证据模型、观测缺口、`complete_from_source: true`、隐私、live 身份验证、Linux backend |

## 许可

ExecWeave 使用 **PolyForm Noncommercial License 1.0.0**。完整条款见 [LICENSE](LICENSE)。
