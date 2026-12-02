from __future__ import annotations

import json
import os
import socket
import struct
import subprocess
import sys
import threading
import time
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

import pytest

from execweave import agent_bootstrap, dashboard_codex_launch, live_core, top
from execweave.entry import main
from execweave.live import (
    _AUTHENTICATED_LIVE_HTML,
    _LiveState,
    _LocalThreadingHTTPServer,
    _PairingGate,
    _handler_factory,
    run_live,
)


_PROVIDER_COMMANDS = {
    **{name: [name] for name in sorted(agent_bootstrap._SUPPORTED_AGENTS)},
    "ollama-serve": ["ollama", "serve"],
    "python-agent": ["python", "agent.py"],
}
_LAUNCH_PATHS = {
    # subcommand prefix, whether ExecWeave opens the browser, stream with the code
    "live-open": (["live", "--open"], True, "out"),
    "live-manual-browser": (["live"], False, "out"),
    "top-open": (["top", "--open"], True, "err"),
}


@pytest.mark.parametrize("path", sorted(_LAUNCH_PATHS))
@pytest.mark.parametrize("provider", sorted(_PROVIDER_COMMANDS))
def test_every_live_path_pairs_before_dispatching_the_provider_command(
    tmp_path, monkeypatch, capsys, path, provider
):
    prefix, opens_browser, stream = _LAUNCH_PATHS[path]
    command = _PROVIDER_COMMANDS[provider]
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(dashboard_codex_launch, "_codex_help", lambda _exe: "      --no-daemon\n")
    # top normally opens a second terminal window for its own view.
    monkeypatch.setattr(top, "launch_dashboard_terminal", lambda *_a, **_k: True)
    announced = threading.Event()
    provider_started = threading.Event()
    allow_provider_exit = threading.Event()
    addresses: list[str] = []
    launched: list[list[str]] = []
    result: list[int | BaseException] = []

    def open_browser(address: str) -> None:
        addresses.append(address)

    def unexpected_browser(_address: str) -> bool:
        raise AssertionError("an interactive run must open the pairing tab without blocking")

    create_collector = live_core.create_collector

    def create_controlled_collector(**kwargs):
        collector = create_collector(**kwargs)
        run = collector.run

        def run_provider(argv):
            launched.append(list(argv))
            provider_started.set()
            assert allow_provider_exit.wait(timeout=10)
            return run([sys.executable, "-c", "pass"])

        collector.run = run_provider
        return collector

    def wait_for_pairing(gate):
        announced.set()
        return original_wait(gate)

    original_wait = _PairingGate.wait_for_pairing
    monkeypatch.setattr(_PairingGate, "wait_for_pairing", wait_for_pairing)
    monkeypatch.setattr(live_core, "_open_pairing_browser", open_browser)
    monkeypatch.setattr(live_core.webbrowser, "open", unexpected_browser)
    monkeypatch.setattr(live_core, "create_collector", create_controlled_collector)
    output = tmp_path / "run"

    def run_cli():
        try:
            result.append(main([
                *prefix, "--no-files", "--no-network", "--linger", "0",
                "--watch-root", str(tmp_path), "--output-dir", str(output), "--", *command,
            ]))
        except BaseException as exc:
            result.append(exc)
            announced.set()

    worker = threading.Thread(target=run_cli, daemon=True)
    worker.start()
    url = code = None
    try:
        assert announced.wait(timeout=10)
        assert not result, result
        captured = capsys.readouterr()
        lines = (captured.out if stream == "out" else captured.err).splitlines()
        code, = [
            line.removeprefix("ExecWeave pairing code: ")
            for line in lines
            if line.startswith("ExecWeave pairing code: ")
        ]
        assert any("start the command" in line and "Ctrl+C" in line for line in lines)
        if opens_browser:
            url, = addresses
            assert any("If the browser tab does not open, use the URL above." in line for line in lines)
        else:
            assert not addresses
            assert any("Open the URL above in a browser" in line for line in lines)
            url = next(
                line.removeprefix("ExecWeave live: ")
                for line in captured.out.splitlines()
                if line.startswith("ExecWeave live: ")
            )
        if path.startswith("live"):
            assert f"ExecWeave live: {url}" in captured.out.splitlines()
        assert code not in url
        with urlopen(url, timeout=3) as response:
            assert b"one-time pairing code" in response.read()
        wrong_pairing = Request(url + "pair", data=b"code=wrong")
        with pytest.raises(HTTPError) as wrong:
            urlopen(wrong_pairing, timeout=3)
        assert wrong.value.code == 403
        # A mistyped code returns to the form with an explanation, not a dead end.
        rejected = wrong.value.read()
        assert b'name="code"' in rejected and b"was not accepted" in rejected
        # The provider must not take over the terminal while the code is needed.
        assert not provider_started.wait(timeout=0.2)
        assert not launched

        cookies = CookieJar()
        browser = build_opener(HTTPCookieProcessor(cookies))
        pairing = Request(url + "pair", data=urlencode({"code": code}).encode())
        with browser.open(pairing, timeout=3) as response:
            assert response.geturl() == url
            assert b"one-time pairing code" not in response.read()
        assert any(cookie.has_nonstandard_attr("HttpOnly") for cookie in cookies)
        assert provider_started.wait(timeout=3)
        assert launched == ([["codex", "--no-daemon"]] if command == ["codex"] else [command])
        with pytest.raises(HTTPError) as already_used:
            urlopen(pairing, timeout=3)
        assert already_used.value.code == 403
    finally:
        if url and code and not provider_started.is_set():
            try:
                urlopen(Request(url + "pair", data=urlencode({"code": code}).encode()), timeout=2).close()
            except OSError:
                pass
        allow_provider_exit.set()
        worker.join(timeout=10)
    assert not worker.is_alive()
    assert result == [0]
    assert (output / "viewer.html").is_file()


@pytest.mark.parametrize("path", sorted(_LAUNCH_PATHS))
def test_redirected_runs_never_wait_for_pairing(tmp_path, monkeypatch, capsys, path):
    prefix, _opens_browser, _stream = _LAUNCH_PATHS[path]
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: False)
    monkeypatch.setattr(live_core.webbrowser, "open", lambda _url: True)
    monkeypatch.setattr(top, "launch_dashboard_terminal", lambda *_a, **_k: True)

    def unexpected_wait(self):
        raise AssertionError("A redirected run must not wait for pairing")

    monkeypatch.setattr(_PairingGate, "wait_for_pairing", unexpected_wait)
    assert main([
        *prefix, "--no-files", "--no-network", "--linger", "0",
        "--watch-root", str(tmp_path), "--output-dir", str(tmp_path / "run"),
        "--", sys.executable, "-c", "pass",
    ]) == 0
    captured = capsys.readouterr()
    assert "start the command" not in captured.out + captured.err


def test_cancel_pairing_closes_server_without_starting_provider(tmp_path, monkeypatch):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    addresses: list[str] = []
    monkeypatch.setattr(live_core, "_open_pairing_browser", addresses.append)

    def interrupt_pairing(self):
        raise KeyboardInterrupt

    monkeypatch.setattr(_PairingGate, "wait_for_pairing", interrupt_pairing)
    output = tmp_path / "run"
    marker = tmp_path / "provider-started"
    assert main([
        "live", "--open", "--no-files", "--no-network", "--linger", "0",
        "--watch-root", str(tmp_path), "--output-dir", str(output),
        "--", sys.executable, "-c", f"from pathlib import Path; Path({str(marker)!r}).touch()",
    ]) == 130
    assert not marker.exists()
    assert json.loads((output / "finalization.json").read_text(encoding="utf-8"))["state"] == "failed"
    url, = addresses
    with pytest.raises(OSError):
        urlopen(url, timeout=2)


def test_pairing_browser_does_not_share_the_terminal_or_block_the_launcher(monkeypatch):
    waiting = threading.Event()
    done = threading.Event()
    calls = []

    class ForegroundBrowser:
        def wait(self):
            waiting.set()
            assert done.wait(timeout=3)

    def start_browser(argv, **options):
        calls.append((argv, options))
        return ForegroundBrowser()

    monkeypatch.setattr(live_core.subprocess, "Popen", start_browser)
    url = "http://127.0.0.1:58024/"
    try:
        live_core._open_pairing_browser(url)
        assert waiting.wait(timeout=3)
        argv, options = calls[0]
        assert argv == [sys.executable, "-m", "webbrowser", "-t", url]
        assert all(options[name] is subprocess.DEVNULL for name in ("stdin", "stdout", "stderr"))
        if os.name == "nt":
            assert options["creationflags"] == subprocess.CREATE_NO_WINDOW
        else:
            assert options["start_new_session"]
    finally:
        done.set()


def test_live_handler_requires_token_for_all_evidence_routes(tmp_path: Path) -> None:
    state = _LiveState("s1", tmp_path / "events.jsonl")
    token = "secret-token"
    server = _LocalThreadingHTTPServer(
        ("127.0.0.1", 0), _handler_factory(state, token, _PairingGate("pair-code"))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    base = f"http://{host}:{port}"
    try:
        with urlopen(base + "/", timeout=1) as response:
            html = response.read().decode("utf-8")
            assert response.status == 200
            assert "one-time pairing code" in html
            assert token not in html

        for path in ("/graph.json", "/live.json?after=-1", "/final"):
            with pytest.raises(HTTPError) as exc_info:
                urlopen(base + path, timeout=1)
            assert exc_info.value.code == 401

        # Historical query-token bootstrap is deliberately rejected.
        with pytest.raises(HTTPError) as exc_info:
            urlopen(base + "/graph.json?t=secret-token", timeout=1)
        assert exc_info.value.code == 401

        with pytest.raises(HTTPError) as exc_info:
            urlopen(Request(base + "/graph.json", headers={"X-ExecWeave-Token": "wrong"}), timeout=1)
        assert exc_info.value.code == 401

        request = Request(base + "/graph.json", headers={"X-ExecWeave-Token": token})
        with urlopen(request, timeout=1) as response:
            payload = json.loads(response.read().decode("utf-8"))
        assert payload["session_id"] == "s1"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_client_reset_during_live_response_is_a_clean_disconnect(tmp_path: Path) -> None:
    state = _LiveState("disconnect", tmp_path / "events.jsonl")
    token = "disconnect-token"

    class RecordingServer(_LocalThreadingHTTPServer):
        unexpected: list[tuple[type[BaseException], BaseException]] = []

        def handle_error(self, request, client_address) -> None:  # type: ignore[no-untyped-def]
            error_type, error, _ = sys.exc_info()
            if error_type is not None and error is not None and not isinstance(
                error, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)
            ):
                self.unexpected.append((error_type, error))
            super().handle_error(request, client_address)

    server = RecordingServer(
        ("127.0.0.1", 0), _handler_factory(state, token, _PairingGate("pair-code"))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for _ in range(8):
            client = socket.create_connection(server.server_address, timeout=2)
            client.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 256)
            client.sendall(
                f"GET / HTTP/1.1\r\nHost: localhost\r\nX-ExecWeave-Token: {token}\r\nConnection: close\r\n\r\n".encode()
            )
            # Winsock exposes ``linger`` as two unsigned shorts; POSIX uses two
            # ints. Supplying the four-byte Winsock layout to Linux/macOS is an
            # invalid socket option even though the reset behavior is portable.
            linger_format = "HH" if os.name == "nt" else "ii"
            client.setsockopt(
                socket.SOL_SOCKET,
                socket.SO_LINGER,
                struct.pack(linger_format, 1, 0),
            )
            client.close()
        time.sleep(0.25)
        assert server.unexpected == []
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_live_viewer_bootstrap_keeps_token_in_memory_and_uses_headers() -> None:
    """The token is read once, erased from the URL, and sent as a header.

    v0.7.9 keeps authentication on the live evidence channel and nothing else:
    completion no longer fetches or renders a separate ``/final`` document, so the
    authenticated page a reader ends on is the one they were already looking at.
    """
    # Historical test ID retained: the browser no longer owns the API token at all.
    assert "URLSearchParams(location.search)" not in _AUTHENTICATED_LIVE_HTML
    assert "liveAuthToken" not in _AUTHENTICATED_LIVE_HTML
    assert "X-ExecWeave-Token" not in _AUTHENTICATED_LIVE_HTML
    assert "credentials:'same-origin'" in _AUTHENTICATED_LIVE_HTML

    assert "fetch('/final'" not in _AUTHENTICATED_LIVE_HTML
    assert "location.href='/final'" not in _AUTHENTICATED_LIVE_HTML
    assert "document.write(" not in _AUTHENTICATED_LIVE_HTML


def test_run_live_announces_token_but_does_not_persist_it(tmp_path: Path) -> None:
    announced = threading.Event()
    observed: dict[str, object] = {}

    def announce(url: str) -> None:
        observed["url"] = url

    def announce_token(token: str) -> None:
        observed["token"] = token
        announced.set()

    def announce_pairing(code: str) -> None:
        observed["pairing"] = code

    def worker() -> None:
        try:
            observed["result"] = run_live(
                [sys.executable, "-c", "import time; time.sleep(0.35)"],
                watch_root=tmp_path,
                output_dir=tmp_path / "live-auth-run",
                poll_interval=0.05,
                collect_filesystem=False,
                collect_network=False,
                port=0,
                open_browser=False,
                linger_seconds=0.05,
                announce=announce,
                announce_api_token=announce_token,
                announce_pairing_code=announce_pairing,
            )
        except BaseException as exc:
            observed["error"] = exc
            announced.set()

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    assert announced.wait(timeout=5)
    if "error" in observed:
        raise observed["error"]  # type: ignore[misc]

    base = str(observed["url"])
    parsed = urlsplit(base)
    assert parsed.query == "" and parsed.fragment == ""
    token = str(observed["token"])
    pairing = str(observed["pairing"])
    assert token and pairing and token != pairing

    request = Request(base + "live.json?after=-1", headers={"X-ExecWeave-Token": token})
    with urlopen(request, timeout=1) as response:
        payload = json.loads(response.read().decode("utf-8"))
    assert payload["kind"] == "snapshot"

    thread.join(timeout=8)
    assert not thread.is_alive()
    if "error" in observed:
        raise observed["error"]  # type: ignore[misc]

    result = observed["result"]
    assert result.live_url == base  # type: ignore[union-attr]
    assert "?t=" not in result.to_dict()["live_url"]  # type: ignore[union-attr]
    for artifact in (
        result.event_stream,  # type: ignore[union-attr]
        result.graph,  # type: ignore[union-attr]
        result.viewer,  # type: ignore[union-attr]
    ):
        text = artifact.read_text(encoding="utf-8")
        assert token not in text
        assert pairing not in text
