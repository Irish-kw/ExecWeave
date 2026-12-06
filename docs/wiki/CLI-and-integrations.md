# CLI and integrations

## Install in a virtual environment

ExecWeave requires Python 3.10 or newer. Use a user-owned environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U execweave
```

On Windows PowerShell, you can invoke the environment's executables directly:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U execweave
.\.venv\Scripts\execweave.exe doctor
.\.venv\Scripts\execweave.exe live --open -- claude
```

## Choose a CLI mode

Put ExecWeave options before `--`. Everything after it is the command and arguments ExecWeave launches, such as `ollama serve`.

| Mode | During the run | After the command exits |
| --- | --- | --- |
| `live` | Serves the live Dashboard on localhost. In an interactive terminal the command starts after the browser pairing code is submitted. `--open` opens the pairing page in the browser. | Saves the graph and an offline `viewer.html`. |
| `record` | Collects the run without serving a live Dashboard. | Saves the graph and `viewer.html`. `--open` opens the saved viewer. |
| `top` | Shows a live Dashboard in a separate terminal window. The original terminal remains available for the running command. `--open` also opens the browser Dashboard and, in an interactive terminal, starts the command after the pairing code is submitted. | Saves run artifacts through the same live session. |

`execweave doctor` reports which collectors are available on this machine.

A provider command must already be installed and available on your PATH. Google Antigravity uses `agy`. ExecWeave also accepts `antigravity`. On Windows, `cursor` uses the Cursor installation on PATH, and explicit launcher paths are respected.

## Provider hook setup

```bash
execweave hooks status claude
execweave hooks install claude
execweave hooks status claude
```

Use the provider name you need: `claude`, `codex`, `antigravity`, `cursor`, or `opencode`. Install the hook as your regular user, without `sudo`. `live` only checks hook configuration; it never installs or rewrites it. The provider may still ask you to approve the integration. A configured hook establishes readiness, and specialized events must still arrive to appear in a run.

If the provider CLI works but hook status reports `bootstrap_failed`, check the reported configuration path and its syntax. For Claude Code this includes making sure its settings file contains valid JSON. Live collection can continue with OS runtime evidence when provider instrumentation is unavailable.

Provider guides: [Claude Code](https://github.com/Irish-kw/ExecWeave/blob/main/docs/claude-code-hooks.md), [Codex](https://github.com/Irish-kw/ExecWeave/blob/main/docs/codex-hooks.md), [Antigravity](https://github.com/Irish-kw/ExecWeave/blob/main/docs/antigravity-hooks.md), [Cursor](https://github.com/Irish-kw/ExecWeave/blob/main/docs/cursor-hooks.md), and [OpenCode](https://github.com/Irish-kw/ExecWeave/blob/main/docs/opencode-plugin.md).

## Ollama

ExecWeave supports two common local Ollama workflows.

### Managed server capture

Start Ollama through ExecWeave:

```bash
execweave live --open -- ollama serve
```

Then use Ollama normally from another terminal:

```bash
ollama run deepseek-r1:1.5b
```

SDK calls, OpenAI-compatible local requests, and `curl` requests that reach the managed local endpoint can be associated with the same ExecWeave run. The second terminal does not need another ExecWeave wrapper.

Managed relay mode is intentionally limited to local loopback endpoints. ExecWeave does not rewrite wildcard or externally exposed Ollama listeners.

### Direct client capture

If an Ollama server is already running, you can wrap the client directly:

```bash
execweave live --open -- ollama run deepseek-r1:1.5b
```

This mode does not start an Ollama server. A reachable upstream server is still required.

In both modes the relay forwards every request and, by default, records each inference exchange so the prompts and responses appear in the run and on the dashboard. Add `--metadata-only` (for example, `execweave live --metadata-only --open -- ollama serve`) when the conversation must not be stored.

## Supported integrations

| Integration | OS-runtime observation | Specialized evidence |
| --- | --- | --- |
| Claude Code | Yes when launched under ExecWeave | native hooks and provider-supplied conversation/tool content |
| OpenAI Codex | Yes | lifecycle hooks, validated rollout transcripts, agent/subagent routing where exposed |
| Google Antigravity | Yes | passive hooks and conversation/subagent routing where exposed |
| Cursor | Yes | native hooks and task/subagent routing where exposed |
| OpenCode | Yes | project plugin, session/task routing, supplied plugin content |
| Ollama | Yes | managed local relay and model-runtime evidence |
| llama.cpp | Yes | model-runtime event/exchange/probe integration |
| vLLM | Yes | model-runtime event/exchange/probe integration |
| LM Studio | When the local process is observed | model-runtime catalog/runtime evidence |
| LiteLLM Proxy | When the local proxy is observed | gateway metadata and event integration |
| OpenRouter | Local client only; the remote service process is not observable | caller-supplied gateway event/exchange evidence |

Provider identifiers such as a tool-call ID, session ID, rollout thread ID, or subagent route are logical identities. They are not automatically OS process IDs. ExecWeave links layers only when the available evidence supports the link.

## Agent and IDE recorders

```bash
execweave-claude-record --open -- claude
execweave-codex-record --open -- codex
execweave-antigravity-record --open -- antigravity
execweave-cursor-record --open -- cursor
execweave-opencode-plugin --install
execweave-opencode-record --open -- opencode
```

## Gateways and model runtimes

```bash
execweave-inference-gateway event --gateway openrouter --sidecar gateway.jsonl
execweave-inference-gateway exchange --gateway openrouter --sidecar gateway.jsonl
execweave-model-runtime event --runtime ollama --sidecar model-runtime.jsonl
execweave-model-runtime exchange --runtime ollama --sidecar model-runtime.jsonl
execweave-model-runtime probe --runtime ollama --sidecar model-runtime.jsonl
```

`event` records one-sided event evidence. `exchange` records a caller-supplied request/response pair; it does not claim transparent wire interception.

## Framework Adapter SDK

ExecWeave includes an optional authoritative adapter SDK for CAMEL Workforce,
AutoGen AgentChat/Core, and MetaGPT. Adapters emit canonical agent, task,
message, model, and tool records; they do not infer logical conversations from
process names or network traffic. Content capture is opt-in and hidden
reasoning/private reasoning is never captured by the SDK. Transport credentials
are removed from semantic metadata.

See [the framework adapter guide](https://github.com/Irish-kw/ExecWeave/blob/main/docs/framework-adapters.md) for the public
API, compatibility matrix, live/final parity contract, and official CAMEL,
AutoGen, and MetaGPT paper references. Current framework versions still require
the corresponding optional dependency and an authoritative callback or event
boundary in the application.

Paper context: Li et al., *CAMEL: Communicative Agents for "Mind" Exploration of Large Language Model Society* ([arXiv:2303.17760](https://arxiv.org/abs/2303.17760), 2023); Wu et al., *AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation* ([arXiv:2308.08155](https://arxiv.org/abs/2308.08155), 2023); Hong et al., *MetaGPT: Meta Programming for a Multi-Agent Collaborative Framework* ([OpenReview, ICLR 2024](https://openreview.net/forum?id=VtmBAGCN7o)).

Run this inside the application that ExecWeave launches, for example `execweave record -- python my_app.py`. The launcher provides the semantic sidecar the adapter writes to. Outside a launched run, set `EXECWEAVE_SEMANTIC_SIDECAR` to a writable file path first; otherwise the adapter raises `semantic output is disabled`.

```python
from execweave.framework_adapters import AdapterContext, CAMELAdapter
context = AdapterContext.from_environment("camel", capture_mode="prompt_and_response")
adapter = CAMELAdapter(context)
task = adapter.task_created("task-1", content="Inspect the endpoint and report completion.")
```

When the application is launched by `execweave record` or `execweave live`,
the adapter automatically joins that run and the finished Dashboard is built
from the merged runtime plus framework evidence. Task prompts and routed
messages remain local content references and are visible from their task and
agent nodes.

## Native OpenAI Agents SDK integration

For Python applications built with `agents.Agent`, `Runner.run`, and
`@function_tool`, ExecWeave provides an optional native trace processor.
Install `execweave[agents]` and register
`install_agents_sdk_tracing(capture_mode="metadata_only")` before running any
agents. It records SDK Agent, generation, tool and handoff spans separately
from observed OS effects, including source IDs and trace coverage gaps.
SDK results do not certify remote-host effects. See
[the Agents SDK guide](https://github.com/Irish-kw/ExecWeave/blob/main/docs/openai-agents-sdk.md).

## Custom OpenAI Python scripts

Use `execweave record -- python my_agent.py` or `execweave live --open -- python my_agent.py` to observe the runtime. For **OpenAI API-key single-/multi-Agent semantic evidence**, wrap the official SDK with `OpenAIAgentRecorder` and explicitly record each Agent's send/receive handoffs. No API key is read by the adapter, and HTTPS cannot reveal roles by itself. See [OpenAI Python integration](https://github.com/Irish-kw/ExecWeave/blob/main/docs/openai-python.md) for synchronous/async calls, privacy and limitations.
