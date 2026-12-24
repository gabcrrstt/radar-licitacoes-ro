import itertools
import json
from datetime import datetime, timedelta
from pathlib import Path

from radar import feeds, pncp, store

FIX = json.loads((Path(__file__).parent / "fixtures" / "publicacao.json").read_text("utf-8"))
NOW = datetime(2026, 12, 24, 5, 30, tzinfo=store.BRASILIA)


def items():
    return store.merge({}, [i for r in FIX["data"] if (i := pncp.normalize(r))])


def test_normalize_campos():
    raw = FIX["data"][0]
    i = pncp.normalize(raw)
    cnpj, ano, seq = raw["orgaoEntidade"]["cnpj"], raw["anoCompra"], raw["sequencialCompra"]
    assert i["id"] == raw["numeroControlePNCP"]
    assert i["url"] == f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{seq}"
    assert i["cidade"] == raw["unidadeOrgao"]["municipioNome"]
    assert i["valor"] == raw["valorTotalEstimado"]
    assert i["encerramento"] == raw["dataEncerramentoProposta"][:19]


def test_normalize_descarta_registro_incompleto():
    assert pncp.normalize({"numeroControlePNCP": "x"}) is None


def test_is_open_usa_horario_de_brasilia():
    item = {"encerramento": "2026-12-24T06:00:00"}
    assert store.is_open(item, NOW)
    assert not store.is_open({"encerramento": "2026-12-24T05:00:00"}, NOW)
    assert not store.is_open({"encerramento": None}, NOW)


def test_prune_mantem_abertas_e_remove_antigas():
    velho = {"publicacao": "2026-09-01T10:00:00", "encerramento": "2026-09-10T10:00:00"}
    velho_aberto = {"publicacao": "2026-09-01T10:00:00", "encerramento": "2027-01-10T10:00:00"}
    recente = {"publicacao": "2026-12-01T10:00:00", "encerramento": None}
    out = store.prune({"a": velho, "b": velho_aberto, "c": recente}, NOW.date(), NOW)
    assert set(out) == {"b", "c"}


def test_stats_soma_valores():
    base = {"valor": 100.0, "encerramento": None}
    rows = [
        {**base, "publicacao": "2026-12-24T01:00:00"},
        {**base, "publicacao": "2026-12-23T01:00:00", "encerramento": "2027-01-01T00:00:00"},
        {**base, "publicacao": "2026-12-01T01:00:00", "valor": None},
    ]
    s = store.stats(rows, NOW.date(), NOW)
    assert (s["novos"], s["novos_valor"], s["abertas"], s["total"]) == (2, 200.0, 1, 3)


def test_chunks_cobre_intervalo_sem_buracos():
    from datetime import date

    parts = list(pncp.chunks(date(2026, 1, 1), date(2026, 1, 25), 10))
    assert parts[0][0] == date(2026, 1, 1) and parts[-1][1] == date(2026, 1, 25)
    for (_, end), (start, _) in itertools.pairwise(parts):
        assert start == end + timedelta(days=1)


def test_feed_rss_valido(tmp_path):
    import xml.etree.ElementTree as ET

    rows = list(items().values())
    feeds.write_all(rows, tmp_path, NOW)
    assert len(list(tmp_path.glob("*.xml"))) == 11
    root = ET.parse(tmp_path / "todas.xml").getroot()
    entries = root.findall("./channel/item")
    assert len(entries) == len(rows)
    assert entries[0].find("link").text.startswith("https://pncp.gov.br/app/editais/")


def test_brl():
    assert feeds.brl(1234567.5) == "R$ 1.234.567,50"
    assert feeds.brl(None) == "não informado"
