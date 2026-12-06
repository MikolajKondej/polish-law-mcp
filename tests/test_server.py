import json

import httpx
import pytest

from polish_law_mcp import server
from polish_law_mcp.data import Corpus, HttpSource, LocalSource, normalize_citation

UNITS = [
    {"id": "DU/1992/86#art_1", "rodzic": None, "typ": "article", "cytat": "art. 1", "tekst": ""},
    {"id": "DU/1992/86#art_1/ust_1", "rodzic": "DU/1992/86#art_1", "cytat": "art. 1 ust. 1",
     "tekst": "Ustawa reguluje opodatkowanie dochodów osób prawnych."},
    {"id": "DU/1992/86#art_1/ust_2", "rodzic": "DU/1992/86#art_1", "cytat": "art. 1 ust. 2",
     "tekst": "Przepisy stosuje się też do spółek."},
    {"id": "DU/1992/86#art_2", "rodzic": None, "cytat": "art. 2", "tekst": "Ustawy nie stosuje się."},
]
ENTRY = {"id": "DU/1992/86", "adres": "Dz.U. 1992 nr 21 poz. 86", "tytul": "Ustawa o podatku dochodowym od osób prawnych",
         "rok": 1992, "w_mocy": "IN_FORCE", "jednostek": 4, "wersji": 1,
         "md": "akty/DU/1992/86/akt.md", "json": "akty/DU/1992/86/akt.json",
         "jednostki": "akty/DU/1992/86/jednostki.jsonl"}


def files():
    return {
        "unified/indeks/akty.json": json.dumps({"akty": [ENTRY]}),
        "unified/indeks/wersje.json": json.dumps({"akty": {"DU/1992/86": [{"wersja": 1, "aktualna": True}]}}),
        "unified/akty/DU/1992/86/akt.md": "# Ustawa\n" + "x" * 3000,
        "unified/akty/DU/1992/86/akt.json": json.dumps({"id": "DU/1992/86", "tytul": ENTRY["tytul"]}),
        "unified/akty/DU/1992/86/jednostki.jsonl": "\n".join(json.dumps(u) for u in UNITS),
    }


@pytest.fixture
def local(tmp_path):
    for rel, content in files().items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    server.set_corpus(Corpus(LocalSource(tmp_path)))
    yield
    server.set_corpus(None)


@pytest.fixture
def remote():
    def handler(request: httpx.Request):
        rel = request.url.path.split("/main/", 1)[1]
        data = files().get(rel)
        return httpx.Response(200, text=data) if data is not None else httpx.Response(404)
    client = httpx.Client(transport=httpx.MockTransport(handler))
    server.set_corpus(Corpus(HttpSource(client=client)))
    yield
    server.set_corpus(None)


def call(function, **kwargs):
    return json.loads(function(**kwargs))


def test_every_answer_carries_the_unofficial_text_disclaimer(local):
    answer = call(server.search_acts, query="podatek")
    assert "Dziennik Ustaw" in answer["uwaga"] and "errors" in answer["uwaga"]


def test_acts_are_found_by_words_ignoring_polish_diacritics(local):
    answer = call(server.search_acts, query="podatku dochodowym od osob prawnych")
    assert [a["id"] for a in answer["akty"]] == ["DU/1992/86"]


def test_an_act_is_found_by_its_publication_address_too(local):
    assert call(server.get_act, act_id="Dz.U. 1992 nr 21 poz. 86")["akt"]["id"] == "DU/1992/86"


def test_a_provision_comes_with_its_sub_units(local):
    answer = call(server.get_provision, act_id="DU/1992/86", citation="Art. 1")
    assert [u["cytat"] for u in answer["jednostki"]] == ["art. 1", "art. 1 ust. 1", "art. 1 ust. 2"]


def test_a_provision_can_be_read_without_its_children(local):
    answer = call(server.get_provision, act_id="DU/1992/86", citation="art. 1 ust. 2", include_children=False)
    assert len(answer["jednostki"]) == 1


def test_an_unknown_citation_is_reported_as_an_error_with_hints(local):
    answer = call(server.get_provision, act_id="DU/1992/86", citation="art. 1 ust.")
    assert "blad" in answer


def test_act_text_is_paged_with_a_continuation_offset(local):
    first = call(server.get_act_text, act_id="DU/1992/86", max_chars=1000)
    second = call(server.get_act_text, act_id="DU/1992/86", offset=first["next_offset"], max_chars=5000)
    assert first["next_offset"] == 1000 and second["next_offset"] is None


def test_provision_search_across_all_acts_works_on_a_local_clone(local):
    hits = call(server.search_provisions, query="spolek")["trafienia"]
    assert [h["cytat"] for h in hits] == ["art. 1 ust. 2"]


def test_provision_search_across_all_acts_is_refused_over_http_with_advice(remote):
    assert "POLISH_LAW_DATA_DIR" in call(server.search_provisions, query="spolek")["blad"]


def test_over_http_a_provision_search_inside_one_act_works(remote):
    hits = call(server.search_provisions, query="osob prawnych", act_id="DU/1992/86")["trafienia"]
    assert hits[0]["cytat"] == "art. 1 ust. 1"


def test_an_unknown_kind_lists_the_available_ones(local):
    assert "unified" in call(server.search_acts, query="x", kind="pierwotne")["blad"]


def test_citations_are_normalised_to_the_form_in_the_data():
    assert normalize_citation("Art 1, ust 3 pkt 1") == "art. 1 ust. 3 pkt 1"


def test_units_with_unicode_line_separators_inside_text_still_parse(tmp_path):
    # str.splitlines() also splits on U+2028/U+0085, which appear inside real act texts.
    (tmp_path / "unified" / "akty" / "X").mkdir(parents=True)
    (tmp_path / "unified" / "indeks").mkdir()
    (tmp_path / "unified" / "indeks" / "akty.json").write_text(json.dumps({"akty": [{**ENTRY, "jednostki": "akty/X/j.jsonl"}]}))
    (tmp_path / "unified" / "akty" / "X" / "j.jsonl").write_text(json.dumps({"id": "a", "cytat": "art. 1", "tekst": "a b"}, ensure_ascii=False) + "\n", encoding="utf-8")
    assert Corpus(LocalSource(tmp_path)).units("unified", "DU/1992/86")[0]["tekst"] == "a b"


def test_the_http_flag_is_accepted_by_the_command_line(monkeypatch):
    seen = {}
    monkeypatch.setattr(server.mcp, "run", lambda *a, **k: seen.update(args=a, kwargs=k))
    server.main(["--http", "--port", "9123"])
    assert seen["args"] == ("streamable-http",)
