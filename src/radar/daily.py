"""Job diário: busca no PNCP, atualiza a janela móvel, gera JSON do site e feeds.

Uso: python -m radar.daily [--days 60] [--no-fetch]
Se a fonte falhar, os dados anteriores são mantidos e `meta.erros` registra o problema.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import timedelta
from pathlib import Path

from . import feeds, pncp, store

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "items.json"
DOCS = ROOT / "docs"
CHUNK_DAYS = 10
RECENT_DAYS = 10  # janela re-consultada nas execuções incrementais


def collect(days: int, incremental: bool) -> tuple[list[dict], list[str]]:
    now = store.now_brasilia()
    today = now.date()
    start = today - timedelta(days=RECENT_DAYS if incremental else days)
    session = pncp.make_session()
    fresh, errors = [], []
    for modalidade, nome in pncp.MODALIDADES.items():
        for a, b in pncp.chunks(start, today, CHUNK_DAYS):
            try:
                for raw in pncp.fetch_published(session, a, b, modalidade):
                    if item := pncp.normalize(raw):
                        fresh.append(item)
            except pncp.PncpError as exc:
                errors.append(f"{nome} {a}..{b}: {exc}")
            time.sleep(pncp.DELAY)
    try:  # propostas abertas, mesmo as publicadas antes da janela
        for raw in pncp.fetch_open(session, today + timedelta(days=366)):
            if item := pncp.normalize(raw):
                fresh.append(item)
    except pncp.PncpError as exc:
        errors.append(f"propostas abertas: {exc}")
    return fresh, errors


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=store.WINDOW_DAYS)
    ap.add_argument("--no-fetch", action="store_true", help="só reconstrói site e feeds")
    args = ap.parse_args()

    now = store.now_brasilia()
    current = store.load(DATA)
    meta_old = json.loads(DATA.read_text("utf-8"))["meta"] if DATA.exists() else {}
    errors: list[str] = []
    if not args.no_fetch:
        fresh, errors = collect(args.days, incremental=bool(current))
        if not fresh and not current:
            raise SystemExit("PNCP sem resposta e sem dados anteriores: " + "; ".join(errors))
        current = store.merge(current, fresh)
    current = store.merge(current, list(current.values()))  # reclassifica com as regras atuais
    current = store.prune(current, now.date(), now)

    ok_at = meta_old.get("atualizado_em")
    if not args.no_fetch and not errors or not ok_at:
        ok_at = now.isoformat(timespec="seconds")
    meta = {
        "atualizado_em": ok_at,
        "gerado_em": now.isoformat(timespec="seconds"),
        "janela_dias": args.days,
        "erros": errors[:10],
        "fonte": "https://pncp.gov.br/api/consulta/",
    }
    items = sorted(current.values(), key=lambda i: i["publicacao"], reverse=True)
    meta["numeros"] = store.stats(items, now.date(), now)
    store.save(DATA, current, meta)
    DOCS.mkdir(exist_ok=True)
    (DOCS / "items.json").write_text(DATA.read_text("utf-8"), "utf-8")
    feeds.write_all(items, DOCS / "feeds", now)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    if errors and not items:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
