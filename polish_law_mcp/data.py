"""Access to the polish-law data repository, either from a local clone or over HTTP.

The data repository keeps every kind of text in its own top-level folder
(today `unified/`; original and consolidated-by-notice texts will follow) and
every folder has the same layout: `indeks/akty.json` lists the acts and gives
the paths of their files. This module knows only that layout, never a kind by
name, so a new folder with the same layout works without a code change.

Two sources exist because the two ways of using the server differ in cost.
A local clone (POLISH_LAW_DATA_DIR) lets the server search provisions across
every act by scanning files; over HTTP we only fetch what a call needs, which
makes whole-corpus text search impossible, and the tools say so.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Any

import httpx

DEFAULT_REPO = "MikolajKondej/polish-law"
DEFAULT_REF = "main"
DEFAULT_KINDS = ("unified",)

DISCLAIMER = (
    "Tekst ujednolicony (consolidated text): current but unofficial, prepared by the "
    "Chancellery of the Sejm and read automatically from PDF files by polish-law-toolkit; "
    "errors are expected. It has no official force: always check the text published in "
    "Dziennik Ustaw (Journal of Laws). / Tekst ujednolicony jest aktualny, ale nieurzędowy; "
    "odczytano go automatycznie z PDF-ów, więc mogą w nim być błędy. Zawsze sprawdź Dziennik Ustaw."
)


class DataError(Exception):
    """A readable problem (unknown act, unreachable data) to show the model."""


def fold(text: str) -> str:
    """Lower-case and strip Polish diacritics so 'zolc' finds 'żółć'."""
    text = text.replace("ł", "l").replace("Ł", "l")
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def normalize_citation(citation: str) -> str:
    """'Art. 1, ust. 2 pkt 3' -> 'art. 1 ust. 2 pkt 3' (the form used in `cytat`)."""
    c = citation.strip().lower().replace(",", " ")
    c = re.sub(r"\bart\b\.?", "art.", c)
    c = re.sub(r"\bust\b\.?", "ust.", c)
    c = re.sub(r"\bpkt\b\.?", "pkt", c)
    c = re.sub(r"\blit\b\.?", "lit.", c)
    return re.sub(r"\s+", " ", c).strip()


class Source:
    def read_text(self, relpath: str) -> str:  # pragma: no cover - interface
        raise NotImplementedError

    def local_root(self) -> Path | None:
        return None

    def discover_kinds(self) -> list[str]:
        return list(DEFAULT_KINDS)


class LocalSource(Source):
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise DataError(f"POLISH_LAW_DATA_DIR is not a directory: {self.root}")

    def local_root(self) -> Path:
        return self.root

    def read_text(self, relpath: str) -> str:
        path = (self.root / relpath).resolve()
        if self.root not in path.parents:
            raise DataError("Path outside the data directory.")
        try:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise DataError(f"No such file in the data: {relpath}") from None

    def discover_kinds(self) -> list[str]:
        kinds = sorted(p.name for p in self.root.iterdir() if (p / "indeks" / "akty.json").is_file())
        return kinds or list(DEFAULT_KINDS)


class HttpSource(Source):
    def __init__(self, repo: str = DEFAULT_REPO, ref: str = DEFAULT_REF, client: httpx.Client | None = None,
                 kinds: tuple[str, ...] = DEFAULT_KINDS):
        self.base = f"https://raw.githubusercontent.com/{repo}/{ref}/"
        self.client = client or httpx.Client(timeout=30, follow_redirects=True,
                                             headers={"User-Agent": "polish-law-mcp"})
        self.kinds = kinds
        self._cache: dict[str, str] = {}

    def read_text(self, relpath: str) -> str:
        if relpath in self._cache:
            return self._cache[relpath]
        try:
            response = self.client.get(self.base + relpath)
        except httpx.HTTPError as error:
            raise DataError(f"Cannot reach the data repository: {error}") from error
        if response.status_code == 404:
            raise DataError(f"No such file in the data: {relpath}")
        if response.status_code != 200:
            raise DataError(f"Data repository answered HTTP {response.status_code} for {relpath}")
        text = response.text
        if len(self._cache) > 64:  # keep memory bounded: drop the oldest entry
            self._cache.pop(next(iter(self._cache)))
        self._cache[relpath] = text
        return text

    def discover_kinds(self) -> list[str]:
        return list(self.kinds)


def source_from_env(env: dict[str, str] | None = None) -> Source:
    env = os.environ if env is None else env
    if env.get("POLISH_LAW_DATA_DIR"):
        return LocalSource(env["POLISH_LAW_DATA_DIR"])
    kinds = tuple(k.strip() for k in env.get("POLISH_LAW_KINDS", "").split(",") if k.strip()) or DEFAULT_KINDS
    return HttpSource(env.get("POLISH_LAW_REPO", DEFAULT_REPO), env.get("POLISH_LAW_REF", DEFAULT_REF), kinds=kinds)


class Corpus:
    """All kinds of text, each with its index of acts."""

    def __init__(self, source: Source):
        self.source = source
        self._index: dict[str, dict[str, dict[str, Any]]] = {}

    def kinds(self) -> list[str]:
        return self.source.discover_kinds()

    def _kind(self, kind: str) -> str:
        if kind not in self.kinds():
            raise DataError(f"Unknown kind of text '{kind}'. Available: {', '.join(self.kinds())}")
        return kind

    def acts(self, kind: str) -> dict[str, dict[str, Any]]:
        kind = self._kind(kind)
        if kind not in self._index:
            raw = json.loads(self.source.read_text(f"{kind}/indeks/akty.json"))
            self._index[kind] = {a["id"]: a for a in raw["akty"]}
        return self._index[kind]

    def act(self, kind: str, act_id: str) -> dict[str, Any]:
        entry = self.acts(kind).get(act_id.strip().upper())
        if entry is None:
            # also accept 'Dz.U. 1992 poz. 86' style addresses
            wanted = fold(act_id)
            for candidate in self.acts(kind).values():
                if fold(candidate.get("adres", "")) == wanted:
                    return candidate
            raise DataError(f"No act '{act_id}' in '{kind}'. Use search_acts to find its id (e.g. DU/1992/86).")
        return entry

    def search_acts(self, kind: str, query: str, year: int | None, only_in_force: bool, limit: int) -> list[dict[str, Any]]:
        words = fold(query).split()
        scored = []
        for entry in self.acts(kind).values():
            if year is not None and entry.get("rok") != year:
                continue
            if only_in_force and entry.get("w_mocy") != "IN_FORCE":
                continue
            haystack = fold(f"{entry.get('tytul', '')} {entry.get('adres', '')} {entry['id']}")
            if all(w in haystack for w in words):
                # shorter titles first: the exact statute beats ones that merely mention it
                scored.append((len(haystack), -(entry.get("rok") or 0), entry))
        scored.sort(key=lambda t: (t[0], t[1]))
        return [e for _, _, e in scored[:limit]]

    def path(self, kind: str, relative: str) -> str:
        """Paths in the index are relative to the kind's folder (`akty/DU/1992/86/akt.md`)."""
        return f"{kind}/{relative}"

    def units(self, kind: str, act_id: str) -> list[dict[str, Any]]:
        entry = self.act(kind, act_id)
        text = self.source.read_text(self.path(kind, entry["jednostki"]))
        return [json.loads(line) for line in text.split("\n") if line.strip()]
