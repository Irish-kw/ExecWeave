# ExecWeave

<!-- i18n-nav:start -->
<p align="center">
  <a href="README.md">English</a> |
  <a href="README.zh-TW.md">繁體中文</a> |
  <a href="README.zh-CN.md">简体中文</a> |
  <a href="README.ja.md">日本語</a> |
  <a href="README.ko.md">한국어</a> |
  <a href="README.fr.md">Français</a> |
  <strong>Deutsch</strong> |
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
  <img src="https://raw.githubusercontent.com/Irish-kw/ExecWeave/main/docs/assets/codex.gif" alt="ExecWeave Live-Dashboard" width="100%">
</p>

## Installation

```bash
python -m pip install -U execweave
```

**In Multi-Rollen-Agentenabläufen markiert ExecWeave automatisch aufgezeichnete Übergaben, bei denen zu einem Sendeereignis kein passendes Empfangsereignis beobachtet wurde. Es benennt Absender und Empfänger und hält `message_receive_not_observed` in `graph.json` fest. Das ist eine Beobachtungslücke, kein Beweis für eine fehlgeschlagene Zustellung.**

## Schnellstart

Führen Sie eine der Zeilen aus. `--` trennt die ExecWeave-Optionen vom gestarteten Befehl.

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

ExecWeave ist ein local-first Observability-Projekt für KI-Agenten und KI-gestützte Entwicklungswerkzeuge. Es verbindet Provider-Semantik mit Betriebssystem-Runtime-Evidence in einem interaktiven Execution Graph und hält die unterschiedlichen Evidenzebenen ausdrücklich getrennt.

Die ersten fünf Zeilen starten Claude Code, OpenAI Codex, Google Antigravity (`agy`), Cursor und OpenCode. `ollama serve` startet einen lokalen Ollama-Server, an den Sie aus einem zweiten Terminal Anfragen senden können.

In einem interaktiven Terminal zeigt `live` einen einmaligen Pairing-Code an und startet den Befehl erst, nachdem Sie ihn im Browser eingegeben haben.

| Modus | Wann und wo Sie den Lauf sehen |
| --- | --- |
| `live` | Während des Laufs im Browser verfolgen. `--open` öffnet das Live-Dashboard automatisch. |
| `record` | Während des Laufs aufzeichnen und anschließend die gespeicherte `viewer.html` ansehen. `--open` öffnet sie nach Ende des Befehls. |
| `top` | Den Lauf live in einem separaten Terminalfenster verfolgen. Das ursprüngliche Terminal bleibt für die Interaktion mit Codex verfügbar. `--open` öffnet zusätzlich den Browser. |

Die integrierte Demo benötigt weder Provider noch Hooks. Öffnen Sie danach `observation-negative/viewer.html`.

```bash
python -m execweave.observation_demo --output-dir ./observation-negative
```

Die Beispielaufgabe kann erfolgreich sein, obwohl Beobachtungsdaten unvollständig bleiben. Prüfen Sie `observation-negative/graph.json` und `observation-negative/finalization.json`; `execution_state=succeeded` beweist weder eine vollständige Beobachtung noch eine unabhängige Aufgabenvalidierung.

Das Ausgabeverzeichnis enthält `graph.json`, `viewer.html` und `conversations.json`. Live-Läufe speichern zusätzlich `finalization.json`.

### Provider-Integration freigeben

Seit 0.8.35 überprüft `live` die Hook-Konfiguration nur; es installiert oder überschreibt keine Hooks. Installieren Sie `execweave hooks install antigravity` (alternativ `claude`, `codex`, `cursor` oder `opencode`) ausdrücklich in Ihrer eigenen Benutzerumgebung, ohne sudo. `execweave hooks status antigravity` prüft die Konfiguration ohne Änderungen. Gegebenenfalls ist auch die Freigabe durch den Provider nötig. **Konfiguriert bedeutet nicht, dass Beobachtungsdaten eingegangen sind.** Fehlende Zustellbelege und unvollständige Beobachtung werden unabhängig vom Prozess-Exit erfasst.

**Live-Datenschutz und Authentifizierung (0.8.35)**

`execweave live` und `execweave top` erfassen standardmäßig vollständige Provider-/Modellinhalte, soweit die Integration sie bereitstellt (Prompts, Antworten und Tool-Werte); der Lauf bleibt zur Prüfung auf Ihrem Rechner. Wenn Klartext nicht gespeichert werden darf, verwenden Sie `--metadata-only`. `--capture-content` wählt weiterhin ausdrücklich das Standardverhalten. Ungültige Capture-Richtlinien schalten automatische Recorder nach dem Fail-Closed-Prinzip auf metadata-only.

Das Live-Dashboard überträgt keine API-Zugangsdaten mehr über `?t=...`. Die angezeigte URL enthält keine Zugangsdaten. Browser tauschen einen einmaligen Pairing-Code im POST-Body gegen ein `HttpOnly; SameSite=Strict`-Cookie ein; API-Clients verwenden den privaten Header `X-ExecWeave-Token`.

## Dokumentation

Ausführliche Anleitungen finden Sie im [ExecWeave-Wiki](https://github.com/Irish-kw/ExecWeave/wiki).

| Anleitung | Themen |
| --- | --- |
| [Dashboard](https://github.com/Irish-kw/ExecWeave/wiki/Dashboard) | Dashboard-Tabs, Laufdateien, erneutes Öffnen, GIF-Export |
| [CLI und Integrationen](https://github.com/Irish-kw/ExecWeave/wiki/CLI-and-integrations) | Provider-Hooks und Freigabe, Ollama, LM Studio, LiteLLM Proxy, Gateways, Framework-Adapter |
| [Runtime und Evidenz](https://github.com/Irish-kw/ExecWeave/wiki/Runtime-and-evidence) | Evidenzmodell, Beobachtungslücken, `complete_from_source: true`, Datenschutz, Live-Authentifizierung, Linux-Backends |

- [Wiki-Anleitungen](docs/wiki/Home.md)
- [Live-Dashboard](docs/live-graph.de.md)
- [Beobachtungsintegrität und Demo](docs/observation-integrity.md)
- [Integrität von Läufen](docs/run-integrity.de.md)

## Lizenz

ExecWeave wird unter der **PolyForm Noncommercial License 1.0.0** bereitgestellt. Die vollständigen Bedingungen stehen in [LICENSE](LICENSE).
