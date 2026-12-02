# ExecWeave

<!-- i18n-nav:start -->
<p align="center">
  <a href="README.md">English</a> |
  <a href="README.zh-TW.md">繁體中文</a> |
  <a href="README.zh-CN.md">简体中文</a> |
  <a href="README.ja.md">日本語</a> |
  <a href="README.ko.md">한국어</a> |
  <a href="README.fr.md">Français</a> |
  <a href="README.de.md">Deutsch</a> |
  <strong>Русский</strong>
</p>
<!-- i18n-nav:end -->

<p align="center">
  <a href="https://pypi.org/project/execweave/"><img src="https://img.shields.io/pypi/v/execweave" alt="PyPI"></a>
  <a href="https://github.com/Irish-kw/ExecWeave/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Irish-kw/ExecWeave/ci.yml?branch=main" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-PolyForm%20Noncommercial-blue" alt="License"></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/Irish-kw/ExecWeave/main/docs/assets/codex.gif" alt="Демонстрация live dashboard ExecWeave" width="100%">
</p>

## Установка

```bash
python -m pip install -U execweave
```

**В многоагентных сценариях с несколькими ролями ExecWeave автоматически отмечает зафиксированные передачи, для которых событие отправки есть, а соответствующее событие получения не наблюдалось. Он указывает отправителя и получателя и записывает `message_receive_not_observed` в `graph.json`. Это пробел в наблюдении, а не доказательство сбоя доставки.**

## Быстрый старт

Выберите одну команду. `--` отделяет параметры ExecWeave от запускаемой команды.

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

ExecWeave — это local-first проект наблюдаемости для AI-агентов и инструментов разработки с ИИ. Он объединяет семантику, предоставляемую Provider, с runtime-evidence на уровне операционной системы и отображает их в одном интерактивном Execution Graph, не смешивая разные уровни доказательности.

Первые пять строк запускают Claude Code, OpenAI Codex, Google Antigravity (`agy`), Cursor и OpenCode. `ollama serve` запускает локальный сервер Ollama. Запросы можно отправлять из другого терминала.

В интерактивном терминале `live` показывает одноразовый код сопряжения и запускает команду только после ввода этого кода в браузере.

| Режим | Когда и где смотреть |
| --- | --- |
| `live` | Следите за выполнением в браузере. `--open` автоматически открывает панель наблюдения. |
| `record` | Записывайте данные во время выполнения и после завершения откройте сохранённый `viewer.html`. `--open` открывает его после выхода из команды. |
| `top` | Следите за выполнением в отдельном окне терминала. Исходный терминал остаётся доступен для работы с Codex. `--open` также открывает браузер. |

Для встроенной демонстрации не нужны провайдеры или хуки. После запуска откройте `observation-negative/viewer.html`.

```bash
python -m execweave.observation_demo --output-dir ./observation-negative
```

Задача в примере может завершиться успешно, даже если данные наблюдения неполные. Проверьте `observation-negative/graph.json` и `observation-negative/finalization.json`: `execution_state=succeeded` не доказывает полноту наблюдения или независимую проверку задачи.

В каталоге запуска сохраняются `graph.json`, `viewer.html` и `conversations.json`. При работе в режиме live также создаётся `finalization.json`.

### Разрешение Provider integration

Начиная с 0.8.35 команда `live` только проверяет настройки hook и не устанавливает и не изменяет их автоматически. Явно запустите `execweave hooks install antigravity` (или `claude`, `codex`, `cursor`, `opencode`) в пользовательской среде без sudo. `execweave hooks status antigravity` проверяет конфигурацию без записи. Дополнительно может потребоваться разрешение провайдера. **Настроенный hook не доказывает получение данных наблюдения.** Отсутствие подтверждения получения и неполнота наблюдения фиксируются независимо от кода завершения процесса.

**Конфиденциальность и аутентификация Live (0.8.35)**

По умолчанию `execweave live` и `execweave top` сохраняют всё содержимое Provider/Model, раскрываемое интеграцией (prompts, responses, значения tools), поскольку результаты запуска остаются на компьютере пользователя. Если нельзя сохранять открытый текст, используйте `--metadata-only`. `--capture-content` явно выбирает стандартное поведение. Недопустимая политика захвата на границах автоматических рекордеров безопасно переводится в режим metadata-only.

Live dashboard больше не передаёт API credential через `?t=...`. Отображаемый URL не содержит credential. Браузер отправляет одноразовый pairing code в теле POST и получает cookie `HttpOnly; SameSite=Strict`; API-клиенты используют закрытый заголовок `X-ExecWeave-Token`.

## Документация

Подробные руководства находятся в [вики ExecWeave](https://github.com/Irish-kw/ExecWeave/wiki).

| Руководство | Темы |
| --- | --- |
| [Dashboard](https://github.com/Irish-kw/ExecWeave/wiki/Dashboard) | Вкладки Dashboard, файлы запуска, повторное открытие, экспорт GIF |
| [CLI и интеграции](https://github.com/Irish-kw/ExecWeave/wiki/CLI-and-integrations) | Hooks провайдеров и одобрение, Ollama, LM Studio, LiteLLM Proxy, шлюзы, адаптеры фреймворков |
| [Runtime и доказательства](https://github.com/Irish-kw/ExecWeave/wiki/Runtime-and-evidence) | Модель доказательств, пробелы наблюдения, `complete_from_source: true`, конфиденциальность, аутентификация live, бэкенды Linux |

- [Руководства в вики](docs/wiki/Home.md)
- [Панель наблюдения](docs/live-graph.ru.md)
- [Целостность наблюдений и демонстрация](docs/observation-integrity.md)
- [Целостность записей запуска](docs/run-integrity.ru.md)

## Лицензия

ExecWeave распространяется по **PolyForm Noncommercial License 1.0.0**. Полный текст условий находится в [LICENSE](LICENSE).
