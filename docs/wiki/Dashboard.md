# Dashboard and run files

## Try it without a provider

```bash
python -m execweave.observation_demo --output-dir ./observation-negative
```

Open `observation-negative/viewer.html` in a browser. In PowerShell, run `Invoke-Item .\observation-negative\viewer.html`. Use a fresh output directory when rerunning the example.

This workload succeeds while observation remains incomplete. Inspect `graph.json` and `finalization.json` in the demo directory for the evidence and the finalization receipt. See the [observation integrity guide](https://github.com/Irish-kw/ExecWeave/blob/main/docs/observation-integrity.md) for what the demo validates.

## Open, save, and reopen

```bash
execweave live --open --metadata-only --output-dir ./my-run -- claude
execweave graph-summary ./my-run/graph.json
execweave view ./my-run/graph.json --open --output ./my-run/reopened.html
```

Use a fresh directory for `--output-dir`. Without that option, a live run defaults to `.execweave/runs/<run-id>/` under the watch root. The run also contains `viewer.html`, which opens directly without a live server.

In an interactive terminal, `live` shows the pairing code and waits before starting the command, for every provider. Submit the code in the browser to start capture; the browser then opens the Dashboard. With `--open` the pairing page opens automatically. Without it, or if the tab does not open, use the localhost URL printed in the terminal. Press Ctrl+C to cancel startup. Redirected or non-interactive runs start immediately.

Open **Run overview** to check the run assessment, delivery checks and observation gaps, then return to **Execution graph** to inspect the relevant agent, conversation, or handoff. The [Live Graph guide](https://github.com/Irish-kw/ExecWeave/blob/main/docs/live-graph.md) explains live updates and artifact finalization.

### OpenCode on Windows

If an OpenCode reply appears in the terminal but is missing from a OneDrive recording, try a fresh local folder. In a Windows test, the same prompt and reply appeared in the live Dashboard and the saved recording with this output location. Run the command from your project in PowerShell.

```powershell
$run = Join-Path $env:LOCALAPPDATA ("Temp\ew-opencode-" + [guid]::NewGuid().ToString("N") + "\run")
python -m execweave live --open --output-dir "$run" -- opencode
```

## Inspect the execution graph

The dashboard is designed to keep large, multi-agent runs inspectable without changing the underlying evidence.

The Dashboard has four tabs:

- **Execution graph:** agents, processes, files, network endpoints, tools, model/runtime entities, and supported relations, with the graph toolbar, handoff alerts, live logs, and search. The side panel shows the latest activity (time and transition) until you select a node, edge, or log row; it then shows that item, such as one conversation round or one tool call. Selecting a Raw JSON log row shows that event's JSON.
- **Agent conversations:** the published prompts, replies, and inter-agent messages as one readable thread. Search messages, filter to one conversation, and expand long messages. Consecutive messages on the same route are grouped, and only handoffs that need attention are highlighted. Encrypted routes and records with no captured body are labeled as such.
- **Run overview:** the run assessment (execution, task verification, observation completeness, recorded content), delivery checks for the exported run folder, and **Start with roles** for browsing recorded roles, calls, handoffs, and artifacts. **Show on graph** returns to the selected role in the graph.
- **Advanced:** **Agent history** opens one agent's recorded history independent of the graph selection. **Handoff evidence** lists each handoff by agent pair with its send, receive, and source records.

Across the tabs, the Dashboard also provides:

- **Conversation rounds:** recent and historical rounds remain associated with the correct agent instead of being overwritten by later messages.
- **Node details:** inspect process identity, file history, network endpoints, tools, and provider conversation content.
- **Stable live updates:** the dashboard updates in place instead of replacing the whole document when a run changes state.
- **Large-run folding:** high-cardinality node types can collapse older members while keeping them inspectable.
- **Selection-focused layout:** selecting an agent or runtime object de-emphasizes unrelated graph traffic.

**Download GIF** (available once the run has finished, in the live Dashboard and in a reopened `viewer.html`) saves a node-by-node topology replay of the graph viewport as `execweave-<session>.gif`. Nodes and edges appear in the order they were first observed. Every frame uses the Dashboard's real node positions, labels, edge paths, folding, theme, and camera, frozen at the moment you click the button, so keep the viewport size fixed and the graph settled before exporting. The GIF excludes the inspector and logs and is not a screen recording of the page. The export reports an error instead of saving a partial file if the graph viewport has no size, graph rendering is paused, or the GIF would exceed 64 MB. **Replay** plays the same run back on screen.

You can tune large-run rendering with:

```text
--fold-budget N
--viewer-max-nodes N
--viewer-max-edges N
--viewer-max-dom-elements N
```

## Run artifacts

A provider-integrated run can contain:

```text
.execweave/runs/<run-id>/
├── events.jsonl
├── graph.json
├── finalization.json (live runs)
├── fidelity.json (record runs)
├── viewer.html
├── semantic.jsonl
├── content/sha256/...
├── conversations.md
├── conversations.json
├── events.semantic.jsonl
├── graph.semantic.json
├── viewer.semantic.html
├── events.correlated.jsonl
├── graph.correlated.json
├── viewer.correlated.html
└── integrity.json (after `execweave-integrity seal`)
```

Raw observations remain separate from derived semantic and correlation outputs.

The live server issues a separate finalization receipt. Open `finalization.json` to see the recorded outcome and observation status alongside the exported graph.
