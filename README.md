# polish-law-mcp

[English](#english) · [Polski](#polski)

---

## English

**An [MCP](https://modelcontextprotocol.io) server that lets AI assistants search and read Polish legal texts.**
It reads the data published in **[polish-law](https://github.com/MikolajKondej/polish-law)** (consolidated
statutes as Markdown and JSON, CC0, refreshed daily). That data is produced by
**[polish-law-toolkit](https://github.com/MikolajKondej/polish-law-toolkit)**.

| Repository | What it holds |
|---|---|
| [polish-law](https://github.com/MikolajKondej/polish-law) | the texts (data only) |
| [polish-law-toolkit](https://github.com/MikolajKondej/polish-law-toolkit) | the software that downloads and reads the texts |
| **polish-law-mcp** (this one) | the MCP server for AI clients |

> **The texts have no official force.** They are *teksty ujednolicone*: current but unofficial, prepared by the
> Chancellery of the Sejm, and extracted automatically from PDF files, so errors are expected. Always check
> the text published in Dziennik Ustaw (Journal of Laws). The server repeats this in every answer.

### Tools

| Tool | What it does |
|---|---|
| `list_kinds` | kinds of text available (today `unified`) and their size |
| `search_acts` | find acts by words in title or address, diacritics ignored |
| `get_act` | metadata: title, what the text is based on, source PDF, versions |
| `get_act_text` | the act as Markdown, in pages |
| `get_provision` | one provision by citation (`art. 1 ust. 3 pkt 1`) with its sub-units |
| `search_provisions` | provisions containing all given words, in one act or in all |

Every tool takes `kind` (default `unified`). The data repository keeps each kind of text in its own top-level folder
with the same layout, so kinds added there later work without changing the server (list them in `POLISH_LAW_KINDS`,
or, with a local clone, they are discovered).

### Install and use

```bash
pip install git+https://github.com/MikolajKondej/polish-law-mcp
```

Claude Desktop / any MCP client (stdio):

```json
{ "mcpServers": { "polish-law": { "command": "polish-law-mcp" } } }
```

Two ways to read the data:

* **Over HTTP (default).** Nothing to download: files are fetched from `raw.githubusercontent.com` when needed.
  Searching inside provisions works within one act; searching all acts at once does not.
* **Local clone (faster, full search).** `git clone https://github.com/MikolajKondej/polish-law` and set
  `POLISH_LAW_DATA_DIR=/path/to/polish-law`. Searching all ~800 acts then takes about 10 seconds.

| Variable | Meaning |
|---|---|
| `POLISH_LAW_DATA_DIR` | path to a local clone of polish-law |
| `POLISH_LAW_REPO`, `POLISH_LAW_REF` | repository (`owner/name`) and branch for HTTP mode; defaults `MikolajKondej/polish-law`, `main` |
| `POLISH_LAW_KINDS` | comma-separated kinds for HTTP mode; default `unified` |

### Connecting to AI clients

The server speaks MCP over **stdio**: the client starts `polish-law-mcp` as a local process. Install it first
(`pip install git+https://github.com/MikolajKondej/polish-law-mcp`) and use the full path to the executable if it
is not on `PATH` (for a virtualenv: `.venv/Scripts/polish-law-mcp.exe` on Windows, `.venv/bin/polish-law-mcp`
elsewhere). Add `"env": { "POLISH_LAW_DATA_DIR": "..." }` (JSON) or the equivalent to use a local clone. Restart
the client after changing its configuration.

**Anthropic / Claude**

* *Claude Code (CLI and the Code tab of the desktop app):*
  `claude mcp add --scope user polish-law -- polish-law-mcp`, then `claude mcp list` should show it as Connected.
  With a local clone: `claude mcp add --scope user -e POLISH_LAW_DATA_DIR=/path/to/polish-law polish-law -- polish-law-mcp`.
* *Claude Desktop (chat):* edit `claude_desktop_config.json` (Settings > Developer > Edit Config; on Windows
  `%APPDATA%\Claude\`) and add the snippet shown above, then quit and reopen the app.

**OpenAI**

* *Codex CLI:* add to `~/.codex/config.toml`:
  ```toml
  [mcp_servers.polish-law]
  command = "polish-law-mcp"
  ```
* *OpenAI Agents SDK (Python):* use the stdio transport:
  ```python
  from agents.mcp import MCPServerStdio
  server = MCPServerStdio(params={"command": "polish-law-mcp"})
  ```
* *ChatGPT (web/app connectors) and the Responses API `mcp` tool* only talk to **remote** MCP servers over HTTPS, so
  they cannot start this stdio server. You would have to host it behind a public streamable-HTTP endpoint
  (for example run it with an MCP stdio-to-HTTP gateway). This repository does not provide that.

**Google Gemini**

* *Gemini CLI:* add to `~/.gemini/settings.json` (or `.gemini/settings.json` in a project):
  ```json
  { "mcpServers": { "polish-law": { "command": "polish-law-mcp" } } }
  ```
  Use `/mcp` inside Gemini CLI to check that it is connected.
* *Gemini API / Google AI Studio:* the Python and JS SDKs accept an MCP client session (stdio) as a tool; the
  Gemini web app does not load local MCP servers.

Client menus and file locations change between versions: if something differs, follow the client's own MCP
documentation and use the same command (`polish-law-mcp`, no arguments).

### Tests

```bash
pip install -e '.[test]' && python -m pytest
```

Licence: [Apache 2.0](LICENSE) for the code. The texts are CC0 (see polish-law).

---

## Polski

**Serwer [MCP](https://modelcontextprotocol.io), dzięki któremu asystenci AI wyszukują i czytają polskie teksty
prawne.** Czyta dane z repozytorium **[polish-law](https://github.com/MikolajKondej/polish-law)** (teksty
ujednolicone ustaw jako Markdown i JSON, CC0, odświeżane codziennie). Dane wytwarza program
**[polish-law-toolkit](https://github.com/MikolajKondej/polish-law-toolkit)**.

| Repozytorium | Co zawiera |
|---|---|
| [polish-law](https://github.com/MikolajKondej/polish-law) | teksty (same dane) |
| [polish-law-toolkit](https://github.com/MikolajKondej/polish-law-toolkit) | program pobierający i odczytujący teksty |
| **polish-law-mcp** (to) | serwer MCP dla klientów AI |

> **Teksty nie mają mocy urzędowej.** To teksty ujednolicone: aktualne, ale nieurzędowe, opracowane przez Kancelarię
> Sejmu i odczytane automatycznie z plików PDF, więc mogą zawierać błędy. Zawsze sprawdź tekst ogłoszony w
> Dzienniku Ustaw. Serwer powtarza to w każdej odpowiedzi.

### Narzędzia

`list_kinds` (rodzaje tekstów), `search_acts` (akty po słowach z tytułu, bez względu na polskie znaki),
`get_act` (metadane i wersje), `get_act_text` (akt jako Markdown, stronami), `get_provision` (przepis po
cytacie, np. `art. 1 ust. 3 pkt 1`, razem z jednostkami podrzędnymi), `search_provisions` (przepisy ze wszystkimi
podanymi słowami, w jednym akcie albo we wszystkich). Każde narzędzie przyjmuje `kind` (domyślnie `unified`);
nowe rodzaje tekstów w repozytorium danych (osobne katalogi o tym samym układzie) działają bez zmian w serwerze.

### Instalacja i użycie

```bash
pip install git+https://github.com/MikolajKondej/polish-law-mcp
```

Konfiguracja klienta MCP: `{ "mcpServers": { "polish-law": { "command": "polish-law-mcp" } } }`.

Domyślnie serwer pobiera pliki przez HTTP z GitHuba (wyszukiwanie w treści działa w obrębie jednego aktu).
Żeby przeszukiwać wszystkie akty naraz (ok. 10 s), sklonuj `polish-law` i ustaw `POLISH_LAW_DATA_DIR`.
Zmienne: `POLISH_LAW_DATA_DIR`, `POLISH_LAW_REPO`, `POLISH_LAW_REF`, `POLISH_LAW_KINDS` (opis wyżej).

### Podłączanie do klientów AI

Serwer mówi po MCP przez **stdio**: klient uruchamia `polish-law-mcp` jako lokalny proces. Najpierw zainstaluj
pakiet i, jeśli program nie jest w `PATH`, podaj pełną ścieżkę (venv: `.venv\Scripts\polish-law-mcp.exe` w Windows,
`.venv/bin/polish-law-mcp` gdzie indziej). Lokalny klon włączysz zmienną `POLISH_LAW_DATA_DIR` (w JSON: `"env"`).
Po zmianie konfiguracji zrestartuj klienta.

* **Claude Code** (CLI i zakładka Code w aplikacji): `claude mcp add --scope user polish-law -- polish-law-mcp`,
  potem `claude mcp list`.
* **Claude Desktop (czat):** w `claude_desktop_config.json` (Ustawienia > Developer > Edit Config; Windows:
  `%APPDATA%\Claude\`) dodaj wpis `mcpServers` z sekcji „Install and use”, zamknij i otwórz aplikację.
* **OpenAI Codex CLI:** w `~/.codex/config.toml` sekcja `[mcp_servers.polish-law]` z `command = "polish-law-mcp"`.
  **Agents SDK:** `MCPServerStdio(params={"command": "polish-law-mcp"})`. **ChatGPT (konektory) i narzędzie `mcp`
  w Responses API** łączą się tylko ze **zdalnymi** serwerami MCP przez HTTPS, więc tego serwera stdio nie uruchomią;
  trzeba by go wystawić publicznie przez bramkę stdio→HTTP (to repozytorium jej nie zawiera).
* **Gemini CLI:** w `~/.gemini/settings.json` ten sam wpis `mcpServers`; sprawdź poleceniem `/mcp`.
  Aplikacja webowa Gemini nie ładuje lokalnych serwerów MCP.

Menu i ścieżki plików zmieniają się między wersjami; w razie różnic użyj dokumentacji MCP danego klienta i tego
samego polecenia (`polish-law-mcp`, bez argumentów).

Licencja kodu: [Apache 2.0](LICENSE). Teksty: CC0 (zob. polish-law).
