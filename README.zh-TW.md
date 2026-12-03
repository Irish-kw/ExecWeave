# ExecWeave

<!-- i18n-nav:start -->
<p align="center">
  <a href="README.md">English</a> |
  <strong>繁體中文</strong> |
  <a href="README.zh-CN.md">简体中文</a> |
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
  <img src="https://raw.githubusercontent.com/Irish-kw/ExecWeave/main/docs/assets/codex.gif" alt="ExecWeave 即時 Dashboard 示範" width="100%">
</p>

## 安裝

```bash
python -m pip install -U execweave
```

**在多角色 Agent 工作流程中，ExecWeave 會自動標示已記錄發送事件、卻未觀察到對應接收事件的交接，指出發送者與接收角色，並將 `message_receive_not_observed` 寫入 `graph.json`。這代表觀測缺口，不等於證明訊息傳送失敗。**

## 快速開始

選一行執行即可。`--` 左邊是 ExecWeave 的選項，右邊是它要啟動的指令。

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

ExecWeave 是一個 local-first 的 AI Agent 與 AI 開發工具可觀測性專案。它把 Provider 層的語意資訊與作業系統層的執行證據整合到同一個互動式 Execution Graph 中，同時保留不同證據層級之間的界線。

前五行分別啟動 Claude Code、OpenAI Codex、Google Antigravity（`agy`）、Cursor 和 OpenCode。`ollama serve` 會啟動本機 Ollama 伺服器，再從另一個終端機送出請求。

在互動式終端機中，`live` 會先顯示一次性 pairing code，等你在瀏覽器輸入後才啟動指令。

| 模式 | 何時、在哪裡看 |
| --- | --- |
| `live` | 執行中在瀏覽器看即時 Dashboard。加 `--open` 會自動開啟瀏覽器。 |
| `record` | 執行中收集，結束後看存下來的 `viewer.html`。加 `--open` 會在指令結束後自動開啟。 |
| `top` | 執行中在另一個終端機視窗看即時狀態，原本的終端機仍可和 Codex 互動。加 `--open` 也會開啟瀏覽器。 |

也可以先跑內建範例，無須安裝 Provider 或 hook。跑完後開啟 `observation-negative/viewer.html`。

```bash
python -m execweave.observation_demo --output-dir ./observation-negative
```

`execution_state=succeeded` 不代表完整觀測，也不等於經過獨立任務驗證。

執行目錄包含 `graph.json`、`viewer.html` 和 `conversations.json`。即時執行另會寫入 `finalization.json`。

### Provider integration 授權

自 0.8.35 起，`live` 只檢查 hook 設定，不會自動安裝或改寫。請在使用者自己的環境明確執行 `execweave hooks install antigravity`（也支援 `claude`、`codex`、`cursor`、`opencode`），不要使用 sudo。`execweave hooks status antigravity` 只讀取設定。Provider 本身仍可能要求授權；**完成設定不等於已送出證據**。缺少證據與觀測不完整會獨立於行程退出結果記錄。

**Live 隱私與驗證（0.8.35）**

`execweave live` 與 `execweave top` 預設會保存 integration 真正暴露的完整 Provider／Model 內容（Prompt、Response、Tool value 等），因為 run 留在使用者自己的機器上供使用者檢視。若某次 run 不能保存這些 plaintext，請加上 `--metadata-only`；`--capture-content` 仍可使用，作用是明確選擇預設行為。無效的 capture policy 會在自動 recorder 邊界 fail closed 成 metadata-only。

Live dashboard 不再把 API credential 放進 `?t=...`。公開顯示的 URL 不含 credential；瀏覽器以一次性 pairing code 經 POST body 換取 `HttpOnly; SameSite=Strict` cookie，非瀏覽器 API client 則使用私有的 `X-ExecWeave-Token` header。

## 文件

詳細指南請見 [ExecWeave wiki](https://github.com/Irish-kw/ExecWeave/wiki)。

| 指南 | 內容 |
| --- | --- |
| [Dashboard](https://github.com/Irish-kw/ExecWeave/wiki/Dashboard) | Dashboard 分頁、執行檔案、重新開啟 run、GIF 匯出 |
| [CLI 與整合](https://github.com/Irish-kw/ExecWeave/wiki/CLI-and-integrations) | Provider hook 與授權、Ollama、LM Studio、LiteLLM Proxy、gateway、framework adapter |
| [Runtime 與證據](https://github.com/Irish-kw/ExecWeave/wiki/Runtime-and-evidence) | 證據模型、觀測缺口、`complete_from_source: true`、隱私、live 驗證、Linux backend |

- [Wiki 指南](docs/wiki/Home.md)
- [即時 Dashboard](docs/live-graph.zh-TW.md)
- [觀測完整度與範例](docs/observation-integrity.md)
- [執行紀錄完整性](docs/run-integrity.zh-TW.md)

## 授權

ExecWeave 採用 **PolyForm Noncommercial License 1.0.0**。完整條款請參閱 [LICENSE](LICENSE)。
