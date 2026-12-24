"""Janela móvel de itens em data/items.json e estatísticas do dia."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .classify import classify

WINDOW_DAYS = 60
BRASILIA = timezone(timedelta(hours=-3))  # o PNCP publica horários de Brasília


def now_brasilia() -> datetime:
    return datetime.now(BRASILIA)


def load(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    return {i["id"]: i for i in json.loads(path.read_text("utf-8"))["items"]}


def is_open(item: dict, now: datetime) -> bool:
    enc = item.get("encerramento")
    if not enc:
        return False
    return datetime.fromisoformat(enc).replace(tzinfo=BRASILIA) > now


def merge(store: dict[str, dict], fresh: list[dict]) -> dict[str, dict]:
    """Insere/atualiza itens e (re)classifica."""
    for item in fresh:
        item["categoria"], item["palavras"] = classify(item["objeto"])
        store[item["id"]] = item
    return store


def prune(store: dict[str, dict], today: date, now: datetime) -> dict[str, dict]:
    """Mantém publicados nos últimos WINDOW_DAYS dias, mais os que ainda estão abertos."""
    cutoff = (today - timedelta(days=WINDOW_DAYS)).isoformat()
    return {
        k: v for k, v in store.items() if v["publicacao"][:10] >= cutoff or is_open(v, now)
    }


def stats(items: list[dict], today: date, now: datetime) -> dict:
    """Números do dia: publicadas hoje e ontem (o job roda de madrugada) e abertas agora."""
    since = (today - timedelta(days=1)).isoformat()
    novos = [i for i in items if i["publicacao"][:10] >= since]
    abertas = [i for i in items if is_open(i, now)]

    def total(rows):
        return round(sum(r["valor"] or 0 for r in rows), 2)

    return {
        "novos": len(novos),
        "novos_valor": total(novos),
        "abertas": len(abertas),
        "abertas_valor": total(abertas),
        "total": len(items),
        "total_valor": total(items),
    }


def save(path: Path, store: dict[str, dict], meta: dict) -> list[dict]:
    items = sorted(store.values(), key=lambda i: i["publicacao"], reverse=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"meta": meta, "items": items}, ensure_ascii=False, separators=(",", ":")),
        "utf-8",
    )
    return items
