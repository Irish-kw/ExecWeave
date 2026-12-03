# ExecWeave

<!-- i18n-nav:start -->
<p align="center">
  <a href="README.md">English</a> |
  <a href="README.zh-TW.md">繁體中文</a> |
  <a href="README.zh-CN.md">简体中文</a> |
  <a href="README.ja.md">日本語</a> |
  <a href="README.ko.md">한국어</a> |
  <strong>Français</strong> |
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
  <img src="https://raw.githubusercontent.com/Irish-kw/ExecWeave/main/docs/assets/codex.gif" alt="Démonstration du dashboard ExecWeave" width="100%">
</p>

## Installation

```bash
python -m pip install -U execweave
```

**Dans les flux d’agents à plusieurs rôles, ExecWeave signale automatiquement les transmissions enregistrées dont l’événement d’envoi n’a pas d’événement de réception correspondant observé. Il identifie l’émetteur et le destinataire et consigne `message_receive_not_observed` dans `graph.json`. Il s’agit d’une lacune d’observation, non d’une preuve d’échec de livraison.**

## Démarrage rapide

Choisissez une seule ligne. `--` sépare les options d’ExecWeave de la commande à lancer.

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

ExecWeave est un projet d’observabilité local-first pour les agents IA et les outils de développement assistés par IA. Il combine la sémantique fournie par les providers avec les preuves d’exécution observées au niveau du système d’exploitation, puis les présente dans un Execution Graph interactif sans confondre les différents niveaux de preuve.

Les cinq premières lignes lancent Claude Code, OpenAI Codex, Google Antigravity (`agy`), Cursor et OpenCode. `ollama serve` lance un serveur Ollama local auquel vous pouvez envoyer des requêtes depuis un autre terminal.

Dans un terminal interactif, `live` affiche un code d’appairage à usage unique et ne lance la commande qu’après sa saisie dans le navigateur.

| Mode | Où et quand suivre l’exécution |
| --- | --- |
| `live` | Suivez le tableau de bord dans le navigateur pendant l’exécution. `--open` ouvre automatiquement le navigateur. |
| `record` | Collectez les données pendant l’exécution et consultez le fichier `viewer.html` à la fin. `--open` ouvre le fichier après la fin de la commande. |
| `top` | Suivez l’exécution dans une autre fenêtre de terminal. Le terminal d’origine reste disponible pour interagir avec Codex. `--open` ouvre aussi le navigateur. |

La démo intégrée ne nécessite ni provider ni hook. Ouvrez `observation-negative/viewer.html` à la fin.

```bash
python -m execweave.observation_demo --output-dir ./observation-negative
```

La tâche de l’exemple peut réussir alors que les preuves d’observation restent incomplètes. Vérifiez `observation-negative/graph.json` et `observation-negative/finalization.json` : `execution_state=succeeded` ne prouve ni une observation complète ni une validation indépendante de la tâche.

Le dossier d’exécution contient `graph.json`, `viewer.html` et `conversations.json`. Les exécutions en direct produisent aussi `finalization.json`.

### Autorisation de l’intégration Provider

Depuis la version 0.8.35, `live` vérifie uniquement la configuration des hooks : il ne les installe ni ne les modifie. Exécutez explicitement `execweave hooks install antigravity` (ou `claude`, `codex`, `cursor`, `opencode`) dans votre environnement utilisateur, sans sudo. `execweave hooks status antigravity` contrôle la configuration sans écriture. Une autorisation supplémentaire du provider peut rester nécessaire. **Un hook configuré ne prouve pas la réception des preuves.** L’absence de preuve de réception et l’observation incomplète sont enregistrées indépendamment du code de sortie.

**Confidentialité et authentification Live (0.8.35)**

Par défaut, `execweave live` et `execweave top` enregistrent l’intégralité du contenu provider/modèle exposé par l’intégration (prompts, réponses, valeurs des outils), car l’exécution reste sur votre machine. Pour éviter de conserver ce texte en clair, utilisez `--metadata-only`. `--capture-content` sélectionne explicitement le comportement par défaut. Une politique de capture invalide déclenche un repli sécurisé vers metadata-only aux frontières des enregistreurs automatiques.

Le dashboard Live ne place plus d’identifiant API dans `?t=...`. L’URL affichée ne contient aucun identifiant. Le navigateur échange un code d’association à usage unique envoyé dans le corps POST contre un cookie `HttpOnly; SameSite=Strict` ; les clients API utilisent l’en-tête privé `X-ExecWeave-Token`.

## Documentation

Les guides détaillés se trouvent dans le [wiki ExecWeave](https://github.com/Irish-kw/ExecWeave/wiki).

| Guide | Sujets |
| --- | --- |
| [Tableau de bord](https://github.com/Irish-kw/ExecWeave/wiki/Dashboard) | Onglets du tableau de bord, fichiers d’exécution, réouverture, export GIF |
| [CLI et intégrations](https://github.com/Irish-kw/ExecWeave/wiki/CLI-and-integrations) | Hooks des providers et approbation, Ollama, LM Studio, LiteLLM Proxy, passerelles, adaptateurs de frameworks |
| [Runtime et preuves](https://github.com/Irish-kw/ExecWeave/wiki/Runtime-and-evidence) | Modèle de preuves, lacunes d’observation, `complete_from_source: true`, confidentialité, authentification live, backends Linux |

- [Guides du wiki](docs/wiki/Home.md)
- [Tableau de bord en direct](docs/live-graph.fr.md)
- [Intégrité de l’observation et démo](docs/observation-integrity.md)
- [Intégrité des exécutions](docs/run-integrity.fr.md)

## Licence

ExecWeave est distribué sous la **PolyForm Noncommercial License 1.0.0**. Consultez [LICENSE](LICENSE) pour les conditions complètes.
