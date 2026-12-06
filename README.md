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

### Connect to an AI client

The server speaks MCP over **stdio** by default (the client starts it), and over **Streamable HTTP** with
`polish-law-mcp --http` (serves `http://127.0.0.1:8000/mcp`; add `--host` / `--port` to change). In the examples below
`polish-law-mcp` is the command installed by `pip` (use its full path if it is not on `PATH`, e.g.
`.venv/bin/polish-law-mcp` or `.venv\Scripts\polish-law-mcp.exe`). To pass the local data clone, add
`POLISH_LAW_DATA_DIR` as an environment variable in the client's config.

**Claude**

* *Claude Code:* `claude mcp add --scope user polish-law -- polish-law-mcp`, then `claude mcp list`.
  With local data: `claude mcp add --scope user -e POLISH_LAW_DATA_DIR=/path/to/polish-law polish-law -- polish-law-mcp`.
* *Claude Desktop:* add to `claude_desktop_config.json` (Settings → Developer → Edit Config), then quit and restart the app:

  ```json
  { "mcpServers": { "polish-law": { "command": "polish-law-mcp" } } }
  ```
* *claude.ai (web, mobile):* only remote servers can be added as a custom connector, so run `--http` somewhere
  reachable from the internet and give the `/mcp` URL (see the warning below).

**OpenAI**

* *Codex CLI:* `codex mcp add polish-law -- polish-law-mcp`, or in `~/.codex/config.toml`:

  ```toml
  [mcp_servers.polish-law]
  command = "polish-law-mcp"
  ```
* *Responses API* talks to **remote** MCP servers only (Streamable HTTP or SSE), so the server must be reachable by URL:

  ```python
  from openai import OpenAI
  resp = OpenAI().responses.create(
      model="<a model of your choice>",
      tools=[{"type": "mcp", "server_label": "polish_law",
              "server_url": "https://YOUR-HOST/mcp", "require_approval": "never"}],
      input="What does art. 15 ust. 1 of the CIT act say?",
  )
  print(resp.output_text)
  ```
  A local server can be exposed through a tunnel; see OpenAI's
  [MCP guide](https://developers.openai.com/api/docs/guides/tools-connectors-mcp). ChatGPT uses remote servers
  the same way, through its connector settings.

**Gemini**

* *Gemini CLI:* `gemini mcp add --scope user polish-law polish-law-mcp`, or in `~/.gemini/settings.json`:

  ```json
  { "mcpServers": { "polish-law": { "command": "polish-law-mcp" } } }
  ```
  Check with `/mcp` inside the CLI. See the [Gemini CLI MCP docs](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md).

> **Warning for `--http`.** The server has no authentication. Bound to `127.0.0.1` (default) only your machine can reach it;
> if you expose it to the internet, put it behind a tunnel or proxy that adds access control. The data is public, but
> an open endpoint can be used by anyone and costs you bandwidth.

Client interfaces change often; if a command above no longer works, the client's own MCP documentation wins.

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

### Podłączenie do klienta AI

Serwer domyślnie mówi MCP przez **stdio** (klient sam go uruchamia), a przez **Streamable HTTP** po `polish-law-mcp --http`
(adres `http://127.0.0.1:8000/mcp`, zmiana: `--host`, `--port`). Poniżej `polish-law-mcp` to polecenie zainstalowane przez
`pip`; jeśli nie ma go w `PATH`, podaj pełną ścieżkę (np. `.venv\Scripts\polish-law-mcp.exe`). Lokalny klon danych
przekazujesz zmienną środowiskową `POLISH_LAW_DATA_DIR` w konfiguracji klienta.

* **Claude Code:** `claude mcp add --scope user polish-law -- polish-law-mcp`, sprawdzenie: `claude mcp list`.
* **Claude Desktop:** wpis `{ "mcpServers": { "polish-law": { "command": "polish-law-mcp" } } }` w
  `claude_desktop_config.json` (Ustawienia → Developer → Edit Config), potem pełny restart aplikacji.
* **claude.ai (web, telefon):** tylko serwery zdalne. Uruchom `--http` pod adresem dostępnym z internetu i podaj URL `/mcp`.
* **OpenAI Codex CLI:** `codex mcp add polish-law -- polish-law-mcp` albo tabela `[mcp_servers.polish-law]` z
  `command = "polish-law-mcp"` w `~/.codex/config.toml`.
* **OpenAI API (Responses) i ChatGPT:** tylko serwery zdalne (Streamable HTTP lub SSE): narzędzie
  `{"type": "mcp", "server_label": "polish_law", "server_url": "https://TWOJ-HOST/mcp"}`; lokalny serwer można
  udostępnić przez tunel ([dokumentacja OpenAI](https://developers.openai.com/api/docs/guides/tools-connectors-mcp)).
* **Gemini CLI:** `gemini mcp add --scope user polish-law polish-law-mcp` albo wpis `mcpServers` w
  `~/.gemini/settings.json` (jak wyżej); sprawdzenie: `/mcp` w CLI
  ([dokumentacja](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md)).

**Uwaga do `--http`:** serwer nie ma uwierzytelniania. Na `127.0.0.1` (domyślnie) widzi go tylko Twój komputer; wystawiając
go do internetu, użyj tunelu albo proxy z kontrolą dostępu. Interfejsy klientów zmieniają się często: jeśli polecenie
przestało działać, obowiązuje dokumentacja klienta.

Licencja kodu: [Apache 2.0](LICENSE). Teksty: CC0 (zob. polish-law).
