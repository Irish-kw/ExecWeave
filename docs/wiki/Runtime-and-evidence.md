# Runtime and evidence

## Evidence model

ExecWeave separates four broad layers:

```text
Agent / IDE semantics and supplied content
                ↓
Inference gateway / routing evidence
                ↓
Model runtime / inference-server evidence
                ↓
OS runtime evidence: process / file / network
```

A relationship is marked causal only when the underlying telemetry supports a causal claim. Conservative bridges remain explicit derived evidence, for example:

```text
inferred: true
causal: false
```

An exact shared request identity can prove identity without proving causality:

```text
identity_exact: true
inferred: false
causal: false
```

If attribution is ambiguous, ExecWeave should leave the edge absent rather than invent a stronger relationship.

### Full-fidelity supplied content

Supported integrations can preserve complete values explicitly supplied by provider hooks, plugins, or APIs in a local SHA-256 content-addressed store:

```text
<run-root>/content/sha256/<sha256>.<json|txt|bin>
```

Depending on the integration, this can include prompts, messages, request/response objects, tool inputs/results, assistant responses, exposed reasoning text, shell output, and supplied file content.

`complete_from_source: true` means ExecWeave stored the complete value delivered by that integration point. It does **not** mean ExecWeave observed hidden model state or provider-side data that was never exposed.

## Handoff observation gaps

In multi-role agent workflows, ExecWeave flags recorded handoffs where a send event has no matching observed receive event. It identifies the sender and recipient and records `message_receive_not_observed` in `graph.json`. The Dashboard shows the gap as a handoff alert above the graph and as **Receive not observed** in **Agent conversations**.

This is an observation gap, not proof of failed delivery. The receiver may have run outside the observed scope, or its provider may not expose a receive event.

Likewise, `execution_state=succeeded` only records how the process exited. It does not establish complete observation or independent task verification. **Run overview** reports these axes separately.

## Runtime and graph commands

The graph examples use the output from the Dashboard guide. The `strace` backend is Linux-only.

```bash
execweave doctor
execweave run --backend portable -- your-command
execweave run --backend strace -- your-command
execweave graph-summary ./my-run/graph.json
execweave graph-filter ./my-run/graph.json --causal-only --output causal.graph.json
execweave graph-focus ./my-run/graph.json NODE_ID --hops 2 --output focused.graph.json
execweave path ./my-run/graph.json SOURCE TARGET --causal-only
execweave analyze ./my-run/graph.json --output analysis.json
execweave-rule-pack ./my-run/graph.json --rule-pack local-policy.json --output report.json
execweave-integrity seal ./my-run
execweave-integrity verify ./my-run
```

## Per-call lanes (Linux, root)

The `lane` backend binds each routed shell call to the processes it starts. A root launcher starts every call in its own cgroup v2 lane and records the call id, lane, and launched process in a hash-chained, Ed25519-signed ledger. A root eBPF sensor (bpftrace) stamps each recorded event with the cgroup id of the acting task, and the auditor attributes events to calls by matching that id against the ledger, so attribution does not depend on command text, timing, or process-tree reconstruction.

Requirements: Linux with cgroup v2 and Landlock ABI 6 or later (Linux 6.12+ for signal scoping; sender pidfds need Linux 6.5+), root, `bpftrace`, and `pip install "execweave[lane]"`.

```bash
sudo execweave lane doctor
sudo execweave run --backend lane --agent-user "$USER" -- your-agent-command
execweave lane verify .execweave/runs/<run-id>/lane/ledger.jsonl
execweave lane audit .execweave/runs/<run-id>/lane --output-dir audit-out
```

The command runs as `--agent-user` in the agent lane. A call gets its own lane only when it is routed through the launcher: a harness hook or shell shim runs the launch client (`execweave-lane-exec`, the `EW_LANE_EXEC` path exported to the command) with the call id. `execweave-lane-claude-hook` is a Claude Code `PreToolUse` hook that does this for Bash tool calls; `execweave/lane/hooks/` also contains Cursor and Antigravity hooks and a bash shim for Codex. By default the launcher requires sender pidfds and runs each call in its own Landlock domain with signal scoping (`--call-isolation`, `--no-require-pidfd`).

Outputs in the run directory: `lane/ledger.jsonl` and `lane/ledger_pub.pem` (the signed ledger), `lane/sensor.log`, `events.jsonl` (ExecWeave event stream), `lane_attribution.json` (call id to lane and root process), and `meta.json`.

Limits: the call id is only as trustworthy as the harness and hook that supply it; a hook that is bypassed, or a process outside every lane, is not attributed to a call; the sensor can lose events under load, and lost events cannot be recovered; work that an existing daemon performs for a later call stays in the lane of the call that started the daemon unless delegation grants are used.

## Limits and privacy

- The portable collector runs on Linux, macOS, and Windows. Portable filesystem observation is session-correlated rather than always process-causal, and polling can miss sufficiently short-lived activity.
- **Process lifetime identity:** portable process tracking distinguishes PID reuse with the process creation time. A reused PID is recorded as a new process lifetime instead of being collapsed into the earlier process.
- **Explicit degraded-state reporting:** terminal network collection health is reported as `available`, `degraded`, `unavailable`, `not_sampled`, or `not_requested`. A finished live conversation is considered synchronized only after the final conversation fetch succeeds; stopping polling alone is not treated as successful synchronization.
- **Failure ownership cleanup:** if the portable collector fails unexpectedly after launching a managed workload, it terminates the workload it owns before recording terminal session state. A filesystem observer that only partially starts is also torn down before the startup error propagates.
- Linux also provides a `strace` reference backend with stronger syscall-attributed evidence for supported executions.
- Provider semantics depend on what each integration actually exposes. Missing prompts, hidden reasoning, remote provider internals, and unexposed routing cannot be reconstructed reliably.
- Full-fidelity provider content may contain credentials, secrets, source code, prompts, tool values, model responses, shell output, and file contents. `live`/`top` store it by default because the run stays on the local machine; the run directory is owner-private, and `--metadata-only` keeps that plaintext out of the run entirely.
- Run artifacts are written through owner-private primitives. POSIX permissions are established before sensitive bytes are published; the Windows path applies a protected owner DACL. Final Windows guarantees still depend on the release CI matrix and are not inferred from Linux tests.
- Conversation isolation is an attribution rule, not a redaction boundary. Explicitly routed content may legitimately appear at more than one participant.
- A local integrity manifest detects changes relative to the manifest; it is not an adversary-resistant trusted logging system if both evidence and manifest remain inside the same writable trust boundary.
- Review the complete run directory before sharing it.

## Live access and capture settings

`live` and `top` store the content exposed by provider and model integrations by default. Use `--metadata-only` to keep prompts, responses, and tool values out of the run. `--capture-content` remains accepted and selects the default explicitly. An invalid capture-policy value fails closed to metadata-only at automatic recorder boundaries. The announced Dashboard URL has no credential. The browser submits a one-time pairing code by POST and receives an `HttpOnly; SameSite=Strict` cookie. Non-browser clients use the private `X-ExecWeave-Token` header.

In an interactive terminal, `live` (and `top --open`) wait for the pairing code before starting the command, so a provider that takes over the terminal cannot hide the code. A mistyped code returns to the pairing form; each code works once. Redirected or non-interactive runs start immediately.
