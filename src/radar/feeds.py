"""Feeds RSS 2.0, um por categoria (feeds/<categoria>.xml) mais um geral."""

from __future__ import annotations

from datetime import datetime
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

from .classify import CATEGORIAS
from .store import BRASILIA

SITE = "https://gabcrrstt.github.io/radar-licitacoes-ro/"
MAX_ITEMS = 50


def brl(value) -> str:
    if value is None:
        return "não informado"
    s = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def _date(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=BRASILIA)


def _entry(item: dict) -> str:
    prazo = ""
    if item.get("encerramento"):
        prazo = f" Propostas até {_date(item['encerramento']).strftime('%d/%m/%Y %H:%M')} (Brasília)."
    desc = (
        f"{item['orgao']} ({item['cidade']}). {item['modalidade']}. "
        f"Valor estimado: {brl(item['valor'])}.{prazo} {item['objeto']} "
        "Confirme sempre no edital oficial."
    )
    title = f"{item['cidade']}: {item['objeto'][:110]}"
    return (
        "<item>"
        f"<title>{escape(title)}</title>"
        f"<link>{escape(item['url'])}</link>"
        f"<guid isPermaLink=\"false\">{escape(item['id'])}</guid>"
        f"<pubDate>{format_datetime(_date(item['publicacao']))}</pubDate>"
        f"<category>{escape(CATEGORIAS[item['categoria']])}</category>"
        f"<description>{escape(desc)}</description>"
        "</item>"
    )


def render(slug: str, title: str, items: list[dict], built: datetime) -> str:
    rows = items[:MAX_ITEMS]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
        f"<title>Radar de Licitações RO: {escape(title)}</title>"
        f"<link>{SITE}</link>"
        "<description>Licitações públicas de Rondônia publicadas no PNCP. "
        "Confirme sempre no edital oficial.</description>"
        "<language>pt-BR</language>"
        f"<lastBuildDate>{format_datetime(built)}</lastBuildDate>"
        f'<atom:link href="{SITE}feeds/{slug}.xml" rel="self" type="application/rss+xml"/>'
        + "".join(_entry(i) for i in rows)
        + "</channel></rss>\n"
    )


def write_all(items: list[dict], out: Path, built: datetime) -> None:
    out.mkdir(parents=True, exist_ok=True)
    ordered = sorted(items, key=lambda i: i["publicacao"], reverse=True)
    (out / "todas.xml").write_text(render("todas", "todas as categorias", ordered, built), "utf-8")
    for slug, name in CATEGORIAS.items():
        subset = [i for i in ordered if i["categoria"] == slug]
        (out / f"{slug}.xml").write_text(render(slug, name, subset, built), "utf-8")
