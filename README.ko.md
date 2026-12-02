# ExecWeave

<!-- i18n-nav:start -->
<p align="center">
  <a href="README.md">English</a> |
  <a href="README.zh-TW.md">繁體中文</a> |
  <a href="README.zh-CN.md">简体中文</a> |
  <a href="README.ja.md">日本語</a> |
  <strong>한국어</strong> |
  <a href="README.fr.md">Français</a> |
  <a href="README.de.md">Deutsch</a> |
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
  <img src="https://raw.githubusercontent.com/Irish-kw/ExecWeave/main/docs/assets/codex.gif" alt="ExecWeave live dashboard demo" width="100%">
</p>

## 설치

```bash
python -m pip install -U execweave
```

**여러 역할의 Agent 워크플로에서 ExecWeave는 기록된 전송 이벤트에 대응하는 수신 이벤트가 관측되지 않은 핸드오프를 자동으로 표시하고, 발신자와 수신자 역할을 식별하여 `graph.json`에 `message_receive_not_observed`를 기록합니다. 이는 관측 공백이며 실제 전달 실패를 입증하지 않습니다.**

## 빠른 시작

예제 중 한 줄을 선택해 실행하세요. `--`는 ExecWeave 옵션과 실행할 명령을 구분합니다.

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

ExecWeave는 AI Agent와 AI 지원 개발 도구를 위한 local-first 관측성 프로젝트입니다. Provider 수준의 의미 정보와 운영체제 runtime 증거를 하나의 대화형 Execution Graph로 결합합니다.

첫 다섯 줄은 각각 Claude Code, OpenAI Codex, Google Antigravity(`agy`), Cursor, OpenCode를 실행합니다. `ollama serve`는 로컬 Ollama 서버를 시작하며, 다른 터미널에서 요청을 보낼 수 있습니다.

대화형 터미널에서 `live`는 일회용 pairing code를 표시하고, 브라우저에 그 코드를 입력한 뒤에 명령을 시작합니다.

| 모드 | 언제, 어디서 확인하나요 |
| --- | --- |
| `live` | 실행 중 브라우저에서 실시간 Dashboard를 봅니다. `--open`으로 브라우저를 자동으로 엽니다. |
| `record` | 실행 중 기록하고 종료 후 저장된 `viewer.html`을 봅니다. `--open`은 명령이 끝난 뒤 파일을 엽니다. |
| `top` | 별도 터미널 창에서 실시간 상태를 봅니다. 기존 터미널은 Codex와 계속 상호작용할 수 있습니다. `--open`을 추가하면 브라우저도 열립니다. |

내장 데모는 Provider 또는 hook 설치 없이 실행할 수 있습니다. 완료 후 `observation-negative/viewer.html`을 여세요.

```bash
python -m execweave.observation_demo --output-dir ./observation-negative
```

이 예제는 작업이 성공해도 관측 증거가 불완전할 수 있습니다. `observation-negative/graph.json`과 `observation-negative/finalization.json`을 확인하세요. `execution_state=succeeded`는 관측의 완전성이나 작업의 독립적인 검증을 의미하지 않습니다.

실행 디렉터리에는 `graph.json`, `viewer.html`, `conversations.json`이 저장됩니다. 실시간 실행은 `finalization.json`도 저장합니다.

### Provider integration 승인

0.8.35부터 `live`는 hook 구성을 확인만 하며 설치하거나 수정하지 않습니다. 사용자 소유 환경에서 sudo 없이 `execweave hooks install antigravity`(또는 `claude`, `codex`, `cursor`, `opencode`)를 명시적으로 실행하세요. `execweave hooks status antigravity`는 구성을 변경하지 않고 확인합니다. Provider 승인이 추가로 필요할 수도 있습니다. **구성 완료가 증거 전달을 의미하지는 않습니다.** 수신 증거 누락과 관측 불완전성은 프로세스 종료 코드와 별도로 기록됩니다.

**Live 개인정보 보호 및 인증(0.8.35)**

`execweave live`와 `execweave top`은 integration이 노출하는 Provider/Model 내용(prompt, response, tool 값)을 기본적으로 모두 기록합니다. 실행 데이터는 사용자가 검토할 수 있도록 자신의 컴퓨터에 남습니다. 일반 텍스트를 저장하면 안 되는 경우 `--metadata-only`를 사용하세요. `--capture-content`는 기본 동작을 명시적으로 선택합니다. 잘못된 capture policy는 자동 recorder 경계에서 안전하게 metadata-only로 전환됩니다.

Live dashboard URL에는 더 이상 API credential이 `?t=...` 형태로 포함되지 않습니다. 표시되는 URL에는 인증 정보가 없습니다. 브라우저는 POST body로 일회성 pairing code를 보내 `HttpOnly; SameSite=Strict` cookie를 받으며, API client는 비공개 `X-ExecWeave-Token` header를 사용합니다.

## 문서

자세한 가이드는 [ExecWeave wiki](https://github.com/Irish-kw/ExecWeave/wiki)에 있습니다.

| 가이드 | 내용 |
| --- | --- |
| [Dashboard](https://github.com/Irish-kw/ExecWeave/wiki/Dashboard) | Dashboard 탭, 실행 파일, 실행 다시 열기, GIF 내보내기 |
| [CLI 및 통합](https://github.com/Irish-kw/ExecWeave/wiki/CLI-and-integrations) | Provider hook 및 승인, Ollama, LM Studio, LiteLLM Proxy, 게이트웨이, 프레임워크 어댑터 |
| [Runtime 및 증거](https://github.com/Irish-kw/ExecWeave/wiki/Runtime-and-evidence) | 증거 모델, 관측 공백, `complete_from_source: true`, 개인정보 보호, live 인증, Linux 백엔드 |

- [Wiki 가이드](docs/wiki/Home.md)
- [실시간 Dashboard](docs/live-graph.ko.md)
- [관측 완전성과 데모](docs/observation-integrity.md)
- [실행 기록 무결성](docs/run-integrity.ko.md)

## 라이선스

ExecWeave는 **PolyForm Noncommercial License 1.0.0**으로 배포됩니다. 전체 조건은 [LICENSE](LICENSE)를 참조하세요.
