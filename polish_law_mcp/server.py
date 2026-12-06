"""The MCP server: tools that search and read acts from the polish-law data."""

from __future__ import annotations

import functools
import json
from typing import Any

from .data import DISCLAIMER, Corpus, DataError, fold, normalize_citation, source_from_env

try:  # mcp 2.x renamed FastMCP
    from mcp.server.mcpserver import MCPServer as _Server
    _MCP_V2 = True
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server
    _MCP_V2 = False

INSTRUCTIONS = (
    "Search and read Polish statutes (teksty ujednolicone) from the public polish-law data repository. "
    "Start with search_acts to find an act id such as DU/1992/86, then get_provision for a citation like "
    "'art. 1 ust. 2', or get_act_text to read a whole act in pages. "
    + DISCLAIMER
    + " Always tell the user that the text is unofficial and may contain reading errors."
)

mcp = _Server("polish-law", instructions=INSTRUCTIONS)
_corpus: Corpus | None = None

MAX_CHARS_DEFAULT = 20000


def corpus() -> Corpus:
    global _corpus
    if _corpus is None:
        _corpus = Corpus(source_from_env())
    return _corpus


def set_corpus(value: Corpus | None) -> None:
    global _corpus
    _corpus = value


def _wrap(payload: dict[str, Any]) -> str:
    payload["uwaga"] = DISCLAIMER
    return json.dumps(payload, ensure_ascii=False, indent=1)


def _brief(entry: dict[str, Any], kind: str) -> dict[str, Any]:
    keys = ("id", "adres", "tytul", "rok", "w_mocy", "stan_na", "jednostek", "wersji")
    return {"rodzaj_tekstu": kind, **{k: entry.get(k) for k in keys}}


def _safe(function):
    """Turn a DataError into an answer the model can read instead of a protocol error."""
    @functools.wraps(function)
    def inner(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except DataError as error:
            return _wrap({"blad": str(error)})
    return inner


@mcp.tool()
@_safe
def list_kinds() -> str:
    """List the kinds of text available (e.g. 'unified' = consolidated texts) and how many acts each holds."""
    c = corpus()
    return _wrap({"rodzaje_tekstow": [{"rodzaj": k, "aktow": len(c.acts(k))} for k in c.kinds()]})


@mcp.tool()
@_safe
def search_acts(query: str, kind: str = "unified", year: int | None = None,
                only_in_force: bool = False, limit: int = 10) -> str:
    """Find acts by words in their title or address (diacritics ignored), e.g. 'podatek dochodowy osob prawnych'
    or 'Dz.U. 1992'. Returns ids to pass to the other tools. Titles only: to search inside provisions use
    search_provisions."""
    c = corpus()
    found = c.search_acts(kind, query, year, only_in_force, max(1, min(limit, 50)))
    return _wrap({"znaleziono": len(found), "akty": [_brief(e, kind) for e in found]})


@mcp.tool()
@_safe
def get_act(act_id: str, kind: str = "unified") -> str:
    """Metadata of one act: title, dates, what the consolidated text is based on, source PDF, versions seen.
    act_id is an ELI id such as DU/1992/86 (or an address such as 'Dz.U. 1992 nr 21 poz. 86')."""
    c = corpus()
    entry = c.act(kind, act_id)
    meta = json.loads(c.source.read_text(c.path(kind, entry["json"])))
    versions = []
    try:
        index = json.loads(c.source.read_text(f"{kind}/indeks/wersje.json"))
        versions = [{k: v.get(k) for k in ("wersja", "aktualna", "stan_na", "data_zmiany_w_zrodle")}
                    for v in index.get("akty", {}).get(entry["id"], [])]
    except DataError:
        pass
    return _wrap({"rodzaj_tekstu": kind, "akt": meta, "wersje": versions})


@mcp.tool()
@_safe
def get_act_text(act_id: str, kind: str = "unified", offset: int = 0, max_chars: int = MAX_CHARS_DEFAULT) -> str:
    """Read an act as Markdown, in pages. Statutes are long: use next_offset from the answer to continue,
    or prefer get_provision when you know the citation."""
    c = corpus()
    entry = c.act(kind, act_id)
    text = c.source.read_text(c.path(kind, entry["md"]))
    offset = max(0, offset)
    max_chars = max(1000, min(max_chars, 100000))
    chunk = text[offset:offset + max_chars]
    end = offset + len(chunk)
    return _wrap({"id": entry["id"], "adres": entry.get("adres"), "znakow_razem": len(text), "od": offset,
                  "next_offset": end if end < len(text) else None, "tekst": chunk})


@mcp.tool()
@_safe
def get_provision(act_id: str, citation: str, kind: str = "unified", include_children: bool = True) -> str:
    """One provision of an act by citation, e.g. 'art. 15', 'art. 1 ust. 3 pkt 1' or 'art. 24aa ust. 2'.
    With include_children (default) the sub-units (ustępy, punkty, litery) come too, in reading order."""
    c = corpus()
    entry = c.act(kind, act_id)
    units = c.units(kind, act_id)
    wanted = normalize_citation(citation)
    target = next((u for u in units if u.get("cytat") == wanted), None)
    if target is None:
        close = [u["cytat"] for u in units if u.get("cytat", "").startswith(wanted)][:10]
        raise DataError(f"No provision '{wanted}' in {entry['id']}." + (f" Similar: {close}" if close else ""))
    chosen = [target]
    if include_children:
        ids = {target["id"]}
        for u in units:  # units are in reading order, so parents come before children
            if u.get("rodzic") in ids:
                ids.add(u["id"])
                chosen.append(u)
    return _wrap({"id": entry["id"], "adres": entry.get("adres"), "stan_na": entry.get("stan_na"),
                  "jednostki": [_unit(u) for u in chosen]})


def _unit(u: dict[str, Any]) -> dict[str, Any]:
    out = {"cytat": u.get("cytat"), "tekst": u.get("tekst") or ""}
    for key in ("naglowek", "wprowadzenie", "czesc_wspolna", "zmiana"):
        if u.get(key):
            out[key] = u[key]
    if u.get("brzmienie") and u["brzmienie"] != "obowiazujace":
        out["brzmienie"] = u["brzmienie"]
    return out


@mcp.tool()
@_safe
def search_provisions(query: str, act_id: str | None = None, kind: str = "unified", limit: int = 15) -> str:
    """Find provisions containing ALL the given words (diacritics ignored). With act_id it searches that act.
    Without it, it searches every act of the kind, which works only when the server reads a local clone of the
    data (POLISH_LAW_DATA_DIR); otherwise give an act_id (find it with search_acts)."""
    c = corpus()
    words = fold(query).split()
    if not words:
        raise DataError("Give at least one word to search for.")
    limit = max(1, min(limit, 50))
    if act_id:
        ids = [c.act(kind, act_id)["id"]]
    elif c.source.local_root() is not None:
        ids = list(c.acts(kind))
    else:
        raise DataError("Searching all acts needs a local clone of the data (set POLISH_LAW_DATA_DIR). "
                        "Pass act_id, or find candidate acts with search_acts first.")
    hits: list[dict[str, Any]] = []
    for one in ids:
        for u in c.units(kind, one):
            haystack = fold(" ".join(filter(None, (u.get("naglowek"), u.get("wprowadzenie"), u.get("tekst")))))
            if haystack and all(w in haystack for w in words):
                hits.append({"akt": one, "cytat": u.get("cytat"), "tekst": (u.get("tekst") or u.get("naglowek") or "")[:600]})
                if len(hits) >= limit:
                    return _wrap({"obciete": True, "trafienia": hits})
    return _wrap({"obciete": False, "trafienia": hits})


def main(argv: list[str] | None = None) -> None:
    """Default is stdio (the client starts the process). --http serves Streamable HTTP for remote clients."""
    import argparse

    parser = argparse.ArgumentParser(prog="polish-law-mcp", description="MCP server for the polish-law texts.")
    parser.add_argument("--http", action="store_true", help="serve Streamable HTTP at /mcp instead of stdio")
    parser.add_argument("--host", default="127.0.0.1", help="address for --http (default 127.0.0.1: local only)")
    parser.add_argument("--port", type=int, default=8000, help="port for --http (default 8000)")
    args = parser.parse_args(argv)
    if not args.http:
        mcp.run()
    elif _MCP_V2:  # mcp 2.x passes host and port to the transport
        mcp.run("streamable-http", host=args.host, port=args.port)
    else:  # mcp 1.x keeps them in settings
        mcp.settings.host, mcp.settings.port = args.host, args.port
        mcp.run("streamable-http")


if __name__ == "__main__":
    main()
