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

In an interactive terminal, `live --open` shows the pairing code before starting the command. Submit the code in the browser to start capture. If the tab does not open, use the localhost URL printed in the terminal. Press Ctrl+C to cancel startup.

Open **Advanced → Run evidence** to check the run assessment and observation gaps. The [Live Graph guide](https://github.com/Irish-kw/ExecWeave/blob/main/docs/live-graph.md) explains live updates and artifact finalization.

### OpenCode on Windows

If an OpenCode reply appears in the terminal but is missing from a OneDrive recording, try a fresh local folder. In a Windows test, the same prompt and reply appeared in the live Dashboard and the saved recording with this output location. Run the command from your project in PowerShell.

```powershell
$run = Join-Path $env:LOCALAPPDATA ("Temp\ew-opencode-" + [guid]::NewGuid().ToString("N") + "\run")
python -m execweave live --open --output-dir "$run" -- opencode
```

## Inspect the execution graph

The dashboard is designed to keep large, multi-agent runs inspectable without changing the underlying evidence.

- **Execution graph:** agents, processes, files, network endpoints, tools, model/runtime entities, and supported relations.
- **Agent conversations:** read the published prompts, replies, and inter-agent messages for the run. Encrypted routes and records with no captured body are labeled as such.
- **Advanced** opens to **Filters**. Search the graph, change its view, or select an activity log category there. **Agent history** opens a recorded thread. **Run evidence** contains run assessment, export verification, and investigation tools. **Handoff evidence** lets you look up a message by agent pair and open its source event. Select a graph node, edge, or log row and choose **Inspect in Advanced** to open its **Selection evidence** directly.
- **Conversation rounds:** recent and historical rounds remain associated with the correct agent instead of being overwritten by later messages.
- **Node details:** inspect process identity, file history, network endpoints, tools, and provider conversation content.
- **Stable live updates:** the dashboard updates in place instead of replacing the whole document when a run changes state.
- **Large-run folding:** high-cardinality node types can collapse older members while keeping them inspectable.
- **Selection-focused layout:** selecting an agent or runtime object de-emphasizes unrelated graph traffic.

**Download GIF** saves the graph viewport as it appeared while this Dashboard page
was open and visible, including labels, folding, camera changes, and elapsed time
(sampled at up to 10 frames per second). It excludes the inspector and logs. A
reopened finished run has no recorded screen history and exports a still image.
Keep the viewport size fixed for a consistent frame; resizing adds padding rather
than rescaling older frames. Recording stops with an explicit message if the page
is hidden during a live run, rendering is paused, or the 64 MB recording limit is
reached; it never substitutes an animation reconstructed from the final graph.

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
└── integrity.json
```

Raw observations remain separate from derived semantic and correlation outputs.

The live server issues a separate finalization receipt. Open `finalization.json` to see the recorded outcome and observation status alongside the exported graph.
