# ExecWeave

<!-- i18n-nav:start -->
<p align="center">
  <strong>English</strong> |
  <a href="README.zh-TW.md">繁體中文</a> |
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
  <img src="https://raw.githubusercontent.com/Irish-kw/ExecWeave/main/docs/assets/codex.gif" alt="ExecWeave live dashboard demo" width="100%">
</p>

## Install

```bash
python -m pip install -U execweave
```

**In multi-role agent workflows, ExecWeave automatically flags recorded handoffs where a send event has no matching observed receive event, identifies the sender and recipient, and records `message_receive_not_observed` in `graph.json`. This is an observation gap, not proof of failed delivery.**

## Quick start

Choose one example. `--` separates ExecWeave options from the command it launches.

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

ExecWeave is local-first observability for AI agents and AI-assisted development tools. It combines provider-level semantics with operating-system runtime evidence in one interactive execution graph.

The first five commands launch Claude Code, OpenAI Codex, Google Antigravity (`agy`), Cursor, and OpenCode. `ollama serve` starts a local Ollama server. Send requests from a second terminal.

In an interactive terminal, `live` prints a one-time pairing code and starts the command only after you enter that code in the browser.

| Mode | Where and when to look |
| --- | --- |
| `live` | Watch the live Dashboard in a browser during the run. `--open` opens the browser automatically. |
| `record` | Collect during the run and review the saved `viewer.html` afterward. `--open` opens it when the command exits. |
| `top` | Watch live activity in a separate terminal window. The original terminal stays interactive for Codex. Add `--open` to also open the browser. |

Try the built-in demo without a provider or hook, then open `observation-negative/viewer.html`.

```bash
python -m execweave.observation_demo --output-dir ./observation-negative
```

`execution_state=succeeded` is not the same as complete observation.

The run directory contains `graph.json`, `viewer.html`, and `conversations.json`. Live runs also save `finalization.json`.

**Conversation rounds** stay with the correct agent in both live and finished runs.

### Provider integration approval

Since 0.8.35, `live` only checks hook configuration; it never installs or rewrites it. Explicitly run `execweave hooks install antigravity` (or `claude`, `codex`, `cursor`, `opencode`) from your user-owned environment, without sudo. `execweave hooks status antigravity` checks setup without writing. Provider approval may still be required. **Configured does not mean evidence was delivered.** Missing delivery and incomplete observation are recorded independently of process exit.

**Live privacy and authentication (0.8.35)**

`execweave live` and `execweave top` record the complete provider/model content an integration exposes (prompts, responses, tool values) by default, because the run stays on your own machine for you to inspect. Add `--metadata-only` when a run must not store that plaintext; `--capture-content` remains accepted and selects the default explicitly. Invalid capture-policy values fail closed to metadata-only at automatic recorder boundaries.

The live dashboard no longer puts its API credential in `?t=...`. The announced URL contains no credential. Browser access uses a one-time pairing code submitted in a POST body and then an `HttpOnly; SameSite=Strict` cookie; non-browser API clients use the private `X-ExecWeave-Token` header.

## Documentation

Detailed guides live in the [ExecWeave wiki](https://github.com/Irish-kw/ExecWeave/wiki).

| Guide | Topics |
| --- | --- |
| [Dashboard](https://github.com/Irish-kw/ExecWeave/wiki/Dashboard) | Dashboard tabs, run files, reopening runs, GIF export |
| [CLI and integrations](https://github.com/Irish-kw/ExecWeave/wiki/CLI-and-integrations) | Provider hooks and approval, Ollama, LM Studio, LiteLLM Proxy, gateways, framework adapters |
| [Runtime and evidence](https://github.com/Irish-kw/ExecWeave/wiki/Runtime-and-evidence) | Evidence model, observation gaps, `complete_from_source: true`, privacy, live authentication, Linux backends |

- [Wiki guides](docs/wiki/Home.md)
- [Live Dashboard](docs/live-graph.md)
- [Observation integrity and the demo](docs/observation-integrity.md)
- [Run integrity](docs/run-integrity.md)

## License

ExecWeave is distributed under the **PolyForm Noncommercial License 1.0.0**. See [LICENSE](LICENSE) for the full terms.
