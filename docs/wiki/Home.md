# ExecWeave Wiki

Start with the [project README](https://github.com/Irish-kw/ExecWeave#quick-start) for installation and launcher examples.

| Guide | What you can find |
| --- | --- |
| [Dashboard and run files](Dashboard.md) | Try the offline demo, use the Dashboard tabs (graph, conversations, run overview, advanced), reopen runs, and export GIFs. |
| [CLI and integrations](CLI-and-integrations.md) | Install in a virtual environment, set up provider hooks, and use Ollama, model gateways, and framework adapters. |
| [Runtime and evidence](Runtime-and-evidence.md) | Interpret graph evidence and observation gaps, run Linux backends, and understand privacy, live authentication, and local integrity checks. |

See also the [release history](https://github.com/Irish-kw/ExecWeave/blob/main/CHANGELOG.md), [run integrity guide](https://github.com/Irish-kw/ExecWeave/blob/main/docs/run-integrity.md), and [evidence grades](https://github.com/Irish-kw/ExecWeave/blob/main/docs/evidence-grades.md).

## Develop locally

```bash
git clone https://github.com/Irish-kw/ExecWeave.git
cd ExecWeave
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check .
```

To run the browser tests, install the `e2e` extra, install Chromium with `python -m playwright install chromium`, and run `python -m pytest -m viewer_e2e`.
