"""Cliente mínimo da API de consulta do PNCP e normalização dos registros."""

from __future__ import annotations

import time
from datetime import date, timedelta

import requests

BASE = "https://pncp.gov.br/api/consulta/v1/contratacoes"
USER_AGENT = "radar-licitacoes-ro (+https://github.com/gabcrrstt/radar-licitacoes-ro)"
PAGE_SIZE = 50
DELAY = 1.5  # segundos entre requisições
MAX_DESCRIPTION = 500

# Códigos de modalidade do manual da API de consulta do PNCP.
MODALIDADES = {
    4: "Concorrência - Eletrônica",
    5: "Concorrência - Presencial",
    6: "Pregão - Eletrônico",
    7: "Pregão - Presencial",
    8: "Dispensa",
    9: "Inexigibilidade",
}


class PncpError(RuntimeError):
    pass


def _get(session: requests.Session, url: str, params: dict, retries: int = 6) -> dict:
    """GET com tentativas e espera crescente. 204/corpo vazio = sem resultados."""
    last: Exception | None = None
    for attempt in range(retries):
        try:
            r = session.get(url, params=params, timeout=90)
            if r.status_code == 204 or (r.status_code == 200 and not r.content.strip()):
                if attempt == retries - 1:
                    return {"data": [], "paginasRestantes": 0}
                last = PncpError("resposta vazia")
            elif r.status_code == 200:
                return r.json()
            elif r.status_code == 429:  # limite de taxa: espera bem mais antes de tentar de novo
                last = PncpError("HTTP 429")
                time.sleep(min(float(r.headers.get("Retry-After", 0)), 120) or 20 * (attempt + 1))
            else:
                last = PncpError(f"HTTP {r.status_code}")
        except (requests.RequestException, ValueError) as exc:
            last = exc
        time.sleep(DELAY * 3 * (attempt + 1))
    raise PncpError(f"falha em {url} {params}: {last}")


def _paginate(session: requests.Session, url: str, params: dict):
    page = 1
    while True:
        body = _get(session, url, {**params, "pagina": page, "tamanhoPagina": PAGE_SIZE})
        yield from body.get("data") or []
        if not body.get("paginasRestantes"):
            return
        page += 1
        time.sleep(DELAY)


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    s.headers["Accept"] = "application/json"
    return s


def fetch_published(session, start: date, end: date, modalidade: int, uf: str = "RO"):
    params = {
        "dataInicial": start.strftime("%Y%m%d"),
        "dataFinal": end.strftime("%Y%m%d"),
        "codigoModalidadeContratacao": modalidade,
        "uf": uf,
    }
    return _paginate(session, f"{BASE}/publicacao", params)


def fetch_open(session, until: date, uf: str = "RO"):
    """Contratações com proposta aberta cujo prazo termina até `until`."""
    return _paginate(
        session, f"{BASE}/proposta", {"dataFinal": until.strftime("%Y%m%d"), "uf": uf}
    )


def chunks(start: date, end: date, days: int):
    cur = start
    while cur <= end:
        stop = min(cur + timedelta(days=days - 1), end)
        yield cur, stop
        cur = stop + timedelta(days=1)


def pncp_url(cnpj: str, ano: int, sequencial: int) -> str:
    return f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{sequencial}"


def normalize(raw: dict) -> dict | None:
    """Reduz um registro do PNCP aos campos usados pelo site. None se faltar o essencial."""
    try:
        orgao = raw["orgaoEntidade"]
        unidade = raw.get("unidadeOrgao") or {}
        cnpj = orgao["cnpj"]
        objeto = " ".join((raw.get("objetoCompra") or "").split())
        item = {
            "id": raw["numeroControlePNCP"],
            "orgao": orgao["razaoSocial"].strip(),
            "cnpj": cnpj,
            "cidade": (unidade.get("municipioNome") or "").strip(),
            "modalidade": raw.get("modalidadeNome") or "",
            "modalidade_id": raw.get("modalidadeId"),
            "objeto": objeto[:MAX_DESCRIPTION],
            "valor": raw.get("valorTotalEstimado"),
            "publicacao": (raw.get("dataPublicacaoPncp") or "")[:19],
            "abertura": (raw.get("dataAberturaProposta") or "")[:19] or None,
            "encerramento": (raw.get("dataEncerramentoProposta") or "")[:19] or None,
            "situacao": raw.get("situacaoCompraNome") or "",
            "url": pncp_url(cnpj, raw["anoCompra"], raw["sequencialCompra"]),
            "origem": raw.get("linkSistemaOrigem") or None,
        }
    except (KeyError, TypeError):
        return None
    if not item["publicacao"]:
        return None
    return item
