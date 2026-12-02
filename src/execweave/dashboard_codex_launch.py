"""Run an interactive Codex dashboard session with its own hook environment."""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile

from .agent_bootstrap import supported_agent
from .command import resolve_launch_command


def _codex_help(executable: str) -> str:
    # Ask this executable, so older Codex releases keep their own supported argv.
    # Probe with a fixed argument, never with user-provided prompts or flags.
    try:
        # A Windows launcher may leave a descendant holding stdout after a
        # timeout. A file lets us wait for the launcher without waiting for EOF.
        with tempfile.TemporaryFile() as output:
            subprocess.run(resolve_launch_command([executable, "--help"]), stdin=subprocess.DEVNULL,
                           stdout=output, stderr=subprocess.DEVNULL, timeout=4, check=True)
            output.seek(0)
            return output.read(128 * 1024).decode("utf-8", errors="replace").replace("\r\n", "\n")
    except (OSError, subprocess.SubprocessError):
        print("ExecWeave could not check Codex's --no-daemon support. "
              "Recording isolation is unverified for this launch.", file=sys.stderr, flush=True)
        return ""


def dashboard_provider_command(command: list[str]) -> list[str]:
    if supported_agent(command) != "codex":
        return command
    args = command[1:]
    options = args[:args.index("--")] if "--" in args else args
    if any(arg in {"-V", "--version", "-h", "--help", "--no-daemon", "--remote"}
           or arg.startswith("--remote=") for arg in options):
        return command
    help_text = _codex_help(command[0])
    if not re.search(r"^ +--no-daemon(?:[ \t]|$)", help_text, re.MULTILINE):
        return command

    commands_section = help_text.partition("Commands:\n")[2].partition("\n\n")[0]
    commands = {}
    for name, description in re.findall(r"^  ([\w-]+) +([^\n]*)", commands_section, re.MULTILINE):
        commands[name] = name
        aliases = re.search(r"\[(?:alias|aliases): ([\w, -]+)\]", description)
        if aliases:
            for alias in aliases[1].split(","):
                commands[alias.strip()] = name
    # Skip option values while looking for the first positional argument.
    # A prompt after '--' is always a prompt, even if its text is 'exec'.
    value_options = set()
    for short, long in re.findall(r"^ *(?:(-\w), )?(--[\w-]+) +<[^>]+>", help_text, re.MULTILINE):
        value_options.add(long)
        if short:
            value_options.add(short)
    tail = iter(options)
    for arg in tail:
        if arg in value_options:
            next(tail, None)
        elif not arg.startswith("-"):
            if arg in commands and commands[arg] not in {"agents", "resume", "fork"}:
                return command
            break
    return [command[0], "--no-daemon", *args]
