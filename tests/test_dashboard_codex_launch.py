from __future__ import annotations

import pytest

from execweave import dashboard_codex_launch as launch


HELP = """Usage: codex [OPTIONS] [PROMPT]

Commands:
  exec     Run non-interactively [aliases: e, run]
  resume   Resume a prior session [alias: r]
  fork     Branch an existing session
  agents   Browse sessions
  future   A separate future subcommand

Options:
  -m, --model <MODEL>
      --remote <ADDR>
      --no-daemon
"""


@pytest.mark.parametrize(("args", "isolated"), [
    ([], True), (["resume", "--last"], True), (["fork", "id"], True), (["agents"], True),
    (["-m", "exec", "ask something"], True), (["--", "exec"], True),
    (["--", "--remote"], True), (["--no-daemon"], False),
    (["resume", "--remote=ws://localhost:1"], False), (["exec", "test"], False),
    (["e", "test"], False), (["run", "test"], False), (["r", "--last"], True),
    (["-m", "x", "future"], False), (["--version"], False),
])
def test_private_tui_preserves_original_arguments_and_noninteractive_commands(monkeypatch, args, isolated):
    executable = r"C:\provider path\codex.exe"
    monkeypatch.setattr(launch, "_codex_help", lambda _exe: HELP)
    command = [executable, *args]
    assert launch.dashboard_provider_command(command) == (
        [executable, "--no-daemon", *args] if isolated else command
    )


def test_old_codex_does_not_receive_unknown_option(monkeypatch):
    monkeypatch.setattr(launch, "_codex_help", lambda _exe: HELP.replace("--no-daemon", "--old-option"))
    assert launch.dashboard_provider_command(["codex", "hello"]) == ["codex", "hello"]


def test_non_codex_never_runs_capability_probe(monkeypatch):
    monkeypatch.setattr(launch, "_codex_help", lambda _exe: pytest.fail("unexpected probe"))
    assert launch.dashboard_provider_command(["claude"]) == ["claude"]


def test_timeout_reports_unverified_isolation(monkeypatch, capsys):
    def timeout(*args, **kwargs):
        raise launch.subprocess.TimeoutExpired("codex --help", 4)

    monkeypatch.setattr(launch.subprocess, "run", timeout)
    assert launch.dashboard_provider_command(["codex", "resume", "--last"]) == ["codex", "resume", "--last"]
    assert "isolation is unverified" in capsys.readouterr().err
