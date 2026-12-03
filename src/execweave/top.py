from __future__ import annotations

import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit, urlunsplit
from urllib.request import Request, urlopen

import psutil

from .collector import infer_agent_name
from .live import LiveResult, run_live
from .live_core import interactive_terminal, pairing_instructions


_ATTACH_TOKEN_PREFIX = "execweave-top-"
_ATTACH_TOKEN_SUFFIX = ".token"
_LIVE_TOKEN_HEADER = "X-ExecWeave-Token"


@dataclass
class TerminalState:
    event_count: int = 0
    node_count: int = 0
    edge_count: int = 0
    sequence: int = -1
    finished: bool = False
    compact: bool = False
    connection_status: str = "CONNECTING"
    nodes: dict[str, dict[str, object]] = field(default_factory=dict)
    edges: dict[str, dict[str, object]] = field(default_factory=dict)
    recent: deque[str] = field(default_factory=lambda: deque(maxlen=8))

    @staticmethod
    def _edge_id(edge: dict[str, object]) -> str:
        value = edge.get("id")
        if isinstance(value, str) and value:
            return value
        return f"{edge.get('source')}:{edge.get('relation')}:{edge.get('target')}"

    def apply_snapshot(self, payload: dict[str, object], sequence: int) -> None:
        self.sequence = sequence
        self.event_count = int(payload.get("event_count", 0) or 0)
        self.node_count = int(payload.get("node_count", 0) or 0)
        self.edge_count = int(payload.get("edge_count", 0) or 0)
        self.compact = bool(payload.get("live_payload_compact"))
        self.nodes = {
            str(node.get("id")): node
            for node in payload.get("nodes", [])
            if isinstance(node, dict) and node.get("id")
        }
        self.edges = {
            self._edge_id(edge): edge
            for edge in payload.get("edges", [])
            if isinstance(edge, dict)
        }
        self.connection_status = "LIVE"

    def apply_update(self, update: dict[str, object]) -> None:
        self.sequence = int(update.get("sequence", self.sequence) or self.sequence)
        final_graph = update.get("final_graph")
        if update.get("terminal") and isinstance(final_graph, dict):
            # The web client and Top must consume the same authoritative final
            # entities, including canonical identity replacement, before stopping.
            self.apply_snapshot(final_graph, self.sequence)
            return
        self.event_count = int(update.get("event_count", self.event_count) or 0)
        self.node_count = int(update.get("node_count", self.node_count) or 0)
        self.edge_count = int(update.get("edge_count", self.edge_count) or 0)
        if update.get("live_payload_compact"):
            self.compact = True
        for key in ("nodes_added", "nodes_updated"):
            for node in update.get(key, []):
                if not isinstance(node, dict) or not node.get("id"):
                    continue
                self.nodes[str(node["id"])] = node
                self._remember_node(node)
        for key in ("edges_added", "edges_updated"):
            for edge in update.get(key, []):
                if not isinstance(edge, dict):
                    continue
                self.edges[self._edge_id(edge)] = edge
                self._remember_edge(edge)

    def _remember_node(self, node: dict[str, object]) -> None:
        node_type = str(node.get("type") or "node")
        name = str(node.get("name") or node.get("id") or "")
        self.recent.append(f"{node_type:<18} {name}")

    def _remember_edge(self, edge: dict[str, object]) -> None:
        relation = str(edge.get("relation") or "edge")
        target = str(edge.get("target") or "")
        count = int(edge.get("count", 1) or 1)
        suffix = f" x{count}" if count > 1 else ""
        self.recent.append(f"{relation:<18} {target}{suffix}")

    def apply_response(self, response: dict[str, object]) -> None:
        kind = response.get("kind")
        if kind == "snapshot":
            graph = response.get("graph")
            if isinstance(graph, dict):
                self.apply_snapshot(graph, int(response.get("sequence", 0) or 0))
        elif kind == "delta":
            base = int(response.get("base_sequence", self.sequence) or 0)
            if self.sequence >= 0 and base != self.sequence:
                self.sequence = -1
                self.connection_status = "RESYNCING"
                return
            for update in response.get("updates", []):
                if isinstance(update, dict):
                    expected = self.sequence + 1
                    sequence = int(update.get("sequence", expected) or expected)
                    if self.sequence >= 0 and sequence != expected:
                        self.sequence = -1
                        self.connection_status = "RESYNCING"
                        return
                    self.apply_update(update)
            self.connection_status = "LIVE"
        elif kind == "noop":
            self.sequence = int(response.get("sequence", self.sequence) or self.sequence)
            self.event_count = int(response.get("event_count", self.event_count) or 0)
            self.node_count = int(response.get("node_count", self.node_count) or 0)
            self.edge_count = int(response.get("edge_count", self.edge_count) or 0)
            self.connection_status = "LIVE"
        self.finished = bool(response.get("live_finished"))
        if self.finished:
            self.connection_status = "FINISHED"


def _entity_type_count(state: TerminalState, *types: str) -> int | None:
    if state.compact and not state.nodes:
        return None
    wanted = set(types)
    return sum(1 for node in state.nodes.values() if str(node.get("type")) in wanted)


def _model_summary(state: TerminalState) -> str:
    names: list[str] = []
    for node in state.nodes.values():
        node_type = str(node.get("type") or "")
        attributes = node.get("attributes") if isinstance(node.get("attributes"), dict) else {}
        if node_type == "model":
            value = node.get("name") or node.get("id")
            if value:
                names.append(str(value))
        for key in ("resolved_model", "requested_model"):
            value = attributes.get(key)
            if isinstance(value, str) and value:
                names.append(value)
    unique = list(dict.fromkeys(names))
    if not unique:
        return "-"
    if len(unique) == 1:
        return unique[0]
    return f"{unique[0]} +{len(unique) - 1}"


def _process_metrics(state: TerminalState, cache: dict[int, psutil.Process]) -> tuple[str, str]:
    pids: set[int] = set()
    for node in state.nodes.values():
        if node.get("type") != "process":
            continue
        attributes = node.get("attributes")
        if not isinstance(attributes, dict):
            continue
        pid = attributes.get("pid")
        if isinstance(pid, int) and pid > 0:
            pids.add(pid)
    if not pids:
        return "-", "-"
    cpu = 0.0
    rss = 0
    measured = 0
    for pid in pids:
        try:
            process = cache.get(pid)
            if process is None:
                process = psutil.Process(pid)
                process.cpu_percent(interval=None)
                cache[pid] = process
            cpu += process.cpu_percent(interval=None)
            rss += process.memory_info().rss
            measured += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            cache.pop(pid, None)
    if not measured:
        return "-", "-"
    rss_mb = rss / (1024 * 1024)
    return f"{cpu:.1f}%", f"{rss_mb:.0f}M"


def _format_count(value: int | None) -> str:
    return "-" if value is None else str(value)


def _evidence_summary(state: TerminalState) -> str:
    types = {str(node.get("type") or "") for node in state.nodes.values()}
    semantic = bool(types & {"agent", "tool", "tool_call", "mcp_server", "model", "command"})
    return "runtime+semantic" if semantic else "runtime"


def format_dashboard(
    state: TerminalState,
    *,
    command: list[str],
    process_cache: dict[int, psutil.Process] | None = None,
    width: int | None = None,
) -> str:
    cache = process_cache if process_cache is not None else {}
    width = width or shutil.get_terminal_size((120, 30)).columns
    width = max(80, width)
    agent = infer_agent_name(command)
    cpu, rss = _process_metrics(state, cache)
    procs = _entity_type_count(state, "process")
    tools = _entity_type_count(state, "tool_call")
    files = _entity_type_count(state, "file")
    network = _entity_type_count(state, "network_endpoint")
    infer = sum(
        1
        for node in state.nodes.values()
        if "inference" in str(node.get("type") or "").lower()
    )
    if state.compact and not state.nodes:
        infer_value: str = "-"
    else:
        infer_value = str(infer)
    model = _model_summary(state)
    command_text = " ".join(command) or "-"
    max_command = max(12, width - 94)
    if len(command_text) > max_command:
        command_text = command_text[: max(1, max_command - 1)] + "…"
    header = (
        "AGENT           CPU    RSS   PROCS TOOLS FILES NET INFER MODEL                 "
        "EVENTS TRACE             COMMAND"
    )
    row = (
        f"{agent[:15]:<15} {cpu:>6} {rss:>6} {_format_count(procs):>5} "
        f"{_format_count(tools):>5} {_format_count(files):>5} {_format_count(network):>3} "
        f"{infer_value:>5} {model[:21]:<21} {state.event_count:>6} "
        f"{_evidence_summary(state):<17} {command_text}"
    )
    title = (
        f"ExecWeave Top  [{state.connection_status}]  seq={state.sequence}  "
        f"nodes={state.node_count}  edges={state.edge_count}"
    )
    lines = [title[:width], "─" * min(width, max(len(title), 80)), header[:width], row[:width]]
    if state.compact:
        lines.extend(
            [
                "",
                "Large-graph protective mode: category details are bounded; "
                "collection and the Web Viewer remain available.",
            ]
        )
    if state.recent:
        lines.extend(["", "Recent activity"])
        lines.extend(f"  {item}"[:width] for item in reversed(state.recent))
    lines.extend(
        [
            "",
            "This dashboard is attached to the live session; the Agent remains interactive "
            "in the original terminal.",
        ]
    )
    return "\n".join(lines)


def _split_authenticated_live_url(raw: str) -> tuple[str, str]:
    parsed = urlsplit(raw)
    values = parse_qs(parsed.query).get("t", [])
    if len(values) != 1 or not values[0]:
        raise ValueError("live server did not provide an authentication token")
    base = urlunsplit((parsed.scheme, parsed.netloc, parsed.path or "/", "", ""))
    return base, values[0]


def _create_attach_token_file(token: str) -> Path:
    if not token:
        raise ValueError("live authentication token must not be empty")
    fd, raw_path = tempfile.mkstemp(prefix=_ATTACH_TOKEN_PREFIX, suffix=_ATTACH_TOKEN_SUFFIX)
    path = Path(raw_path)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(token)
        if os.name != "nt":
            os.chmod(path, 0o600)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path


def _consume_attach_token_file(raw_path: str | Path) -> str:
    path = Path(raw_path).expanduser().resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()
    if path.parent != temp_root:
        raise ValueError("detached dashboard token file must be in the system temp directory")
    if not (path.name.startswith(_ATTACH_TOKEN_PREFIX) and path.name.endswith(_ATTACH_TOKEN_SUFFIX)):
        raise ValueError("invalid detached dashboard token file name")
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 512:
            raise ValueError("invalid detached dashboard token file")
        if os.name != "nt":
            if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
                raise ValueError("detached dashboard token file permissions are not private")
        token = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError("detached dashboard token file is unavailable") from exc
    finally:
        path.unlink(missing_ok=True)
    if not token:
        raise ValueError("detached dashboard token file is empty")
    return token


class TerminalTopClient:
    def __init__(
        self,
        *,
        live_url: str,
        token: str,
        command: list[str],
        refresh_seconds: float,
        stream: TextIO,
        stop_event: threading.Event,
    ) -> None:
        if not token:
            raise ValueError("live authentication token must not be empty")
        self.live_url = live_url.rstrip("/")
        self.token = token
        self.command = list(command)
        self.refresh_seconds = max(0.1, refresh_seconds)
        self.stream = stream
        self.stop_event = stop_event
        self.state = TerminalState()
        self.process_cache: dict[int, psutil.Process] = {}
        self._interactive = bool(getattr(stream, "isatty", lambda: False)())
        self._last_noninteractive_render = 0.0

    def _fetch(self) -> dict[str, object]:
        url = f"{self.live_url}/live.json?after={self.state.sequence}"
        request = Request(url, headers={_LIVE_TOKEN_HEADER: self.token})
        with urlopen(request, timeout=max(1.0, self.refresh_seconds * 4)) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("live endpoint returned a non-object payload")
        return payload

    def _render(self, *, force: bool = False) -> None:
        now = time.monotonic()
        if not self._interactive and not force and now - self._last_noninteractive_render < 5.0:
            return
        self._last_noninteractive_render = now
        dashboard = format_dashboard(
            self.state,
            command=self.command,
            process_cache=self.process_cache,
        )
        if self._interactive:
            self.stream.write("\x1b]0;ExecWeave Top\x07")
            self.stream.write("\x1b[2J\x1b[H")
        self.stream.write(dashboard + "\n")
        self.stream.flush()

    def run(self) -> None:
        while not self.stop_event.is_set():
            try:
                response = self._fetch()
                self.state.apply_response(response)
                self._render(force=self.state.finished)
                if self.state.finished:
                    return
            except (HTTPError, URLError, OSError, ValueError, json.JSONDecodeError):
                self.state.connection_status = "RECONNECTING"
                self._render()
            self.stop_event.wait(self.refresh_seconds)


def run_attached_top(
    live_url: str,
    *,
    token: str,
    command: list[str],
    refresh_seconds: float = 0.50,
    stream: TextIO | None = None,
) -> None:
    """Render an existing authenticated live session in the current terminal."""
    stop_event = threading.Event()
    client = TerminalTopClient(
        live_url=live_url,
        token=token,
        command=command,
        refresh_seconds=refresh_seconds,
        stream=stream or sys.stdout,
        stop_event=stop_event,
    )
    try:
        client.run()
    except KeyboardInterrupt:
        stop_event.set()


def _dashboard_attach_argv(
    live_url: str,
    *,
    token_file: Path,
    command: list[str],
    refresh_seconds: float,
) -> list[str]:
    return [
        sys.executable,
        "-m",
        "execweave",
        "top",
        "--attach",
        live_url,
        "--attach-token-file",
        str(token_file),
        "--attach-command-json",
        json.dumps(command, ensure_ascii=False),
        "--refresh",
        str(refresh_seconds),
    ]


def _launch_macos_terminal(argv: list[str]) -> bool:
    osascript = shutil.which("osascript")
    if osascript is None:
        return False
    command = shlex.join(argv)
    escaped = command.replace("\\", "\\\\").replace('"', '\\"')
    script = (
        'tell application "Terminal"\n'
        "activate\n"
        f'do script "{escaped}"\n'
        "end tell"
    )
    subprocess.Popen(
        [osascript, "-e", script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return True


def _launch_linux_terminal(argv: list[str]) -> bool:
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return False
    candidates = (
        ("x-terminal-emulator", ["-e"]),
        ("gnome-terminal", ["--"]),
        ("konsole", ["-e"]),
        ("kitty", []),
        ("alacritty", ["-e"]),
    )
    for executable, prefix in candidates:
        path = shutil.which(executable)
        if path is None:
            continue
        subprocess.Popen(
            [path, *prefix, *argv],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    return False


def launch_dashboard_terminal(
    live_url: str,
    *,
    token_file: Path,
    command: list[str],
    refresh_seconds: float,
) -> bool:
    """Launch the Top client in a separate terminal without touching Agent stdio."""
    argv = _dashboard_attach_argv(
        live_url,
        token_file=token_file,
        command=command,
        refresh_seconds=refresh_seconds,
    )
    try:
        if os.name == "nt":
            creationflags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            subprocess.Popen(argv, creationflags=creationflags)
            return True
        if sys.platform == "darwin":
            return _launch_macos_terminal(argv)
        return _launch_linux_terminal(argv)
    except OSError:
        return False


def run_top(
    command: list[str],
    *,
    watch_root: str | Path,
    output_dir: str | Path | None = None,
    poll_interval: float = 0.10,
    refresh_seconds: float = 0.50,
    collect_filesystem: bool = True,
    collect_network: bool = True,
    port: int = 0,
    open_browser: bool = False,
    linger_seconds: float = 2.0,
    content_capture: str = "full",
    stream: TextIO | None = None,
) -> LiveResult:
    if not command:
        raise ValueError("command must not be empty")

    stop_event = threading.Event()
    terminal_thread: threading.Thread | None = None
    token_file: Path | None = None
    access: dict[str, str | None] = {"url": None, "token": None}
    dashboard_started = False

    def maybe_start_dashboard() -> None:
        nonlocal terminal_thread, token_file, dashboard_started
        live_url, token = access["url"], access["token"]
        if dashboard_started or live_url is None or token is None:
            return
        dashboard_started = True
        if stream is not None:
            client = TerminalTopClient(
                live_url=live_url, token=token, command=command,
                refresh_seconds=refresh_seconds, stream=stream, stop_event=stop_event,
            )
            terminal_thread = threading.Thread(
                target=client.run, name="execweave-top-inline", daemon=True,
            )
            terminal_thread.start()
            return

        token_file = _create_attach_token_file(token)
        launched = launch_dashboard_terminal(
            live_url, token_file=token_file, command=command,
            refresh_seconds=refresh_seconds,
        )
        if not launched:
            attach = shlex.join(
                _dashboard_attach_argv(
                    live_url, token_file=token_file, command=command,
                    refresh_seconds=refresh_seconds,
                )
            )
            print(
                "ExecWeave Top: no GUI terminal was detected. "
                f"Open another terminal and run: {attach}",
                file=sys.stderr, flush=True,
            )

    def announce(live_url: str) -> None:
        access["url"] = live_url
        maybe_start_dashboard()

    def announce_api_token(token: str) -> None:
        access["token"] = token
        maybe_start_dashboard()

    # The browser pairing code is printed only with --open. The provider then
    # waits for it, so an interactive provider cannot clear the code first.
    wait_for_browser_pairing = open_browser and interactive_terminal()

    def announce_pairing_code(code: str) -> None:
        if open_browser:
            print(f"ExecWeave pairing code: {code}", file=sys.stderr, flush=True)
            if wait_for_browser_pairing:
                print(pairing_instructions(browser_opened=True), file=sys.stderr, flush=True)

    try:
        return run_live(
            command,
            watch_root=watch_root,
            output_dir=output_dir,
            poll_interval=poll_interval,
            collect_filesystem=collect_filesystem,
            collect_network=collect_network,
            port=port,
            open_browser=open_browser,
            wait_for_browser_pairing=wait_for_browser_pairing,
            linger_seconds=max(linger_seconds, refresh_seconds * 2),
            content_capture=content_capture,
            announce=announce,
            announce_api_token=announce_api_token,
            announce_pairing_code=announce_pairing_code,
        )
    finally:
        stop_event.set()
        if terminal_thread is not None:
            terminal_thread.join(timeout=3)
        if token_file is not None:
            token_file.unlink(missing_ok=True)
