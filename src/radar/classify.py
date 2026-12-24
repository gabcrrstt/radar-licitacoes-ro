"""Classificação por categorias de negócio, com regras de palavras-chave transparentes.

Como funciona: o objeto da contratação é normalizado (minúsculas, sem acentos). Cada regra é um
padrão de palavra (prefixo no início da palavra, p.ex. "medic" casa "medicamentos"). A categoria
com mais palavras-chave distintas encontradas vence; empates são decididos pela ordem de
PRIORIDADE. Sem nenhuma palavra encontrada, a categoria é "outros". As palavras que casaram são
devolvidas junto, para que qualquer pessoa possa auditar a decisão.
"""

from __future__ import annotations

import re
import unicodedata

CATEGORIAS = {
    "alimentacao": "Alimentação",
    "limpeza": "Limpeza",
    "obras-e-reformas": "Obras e reformas",
    "ti-e-informatica": "TI e informática",
    "saude": "Saúde",
    "veiculos-e-combustivel": "Veículos e combustível",
    "material-de-escritorio": "Material de escritório",
    "eventos": "Eventos",
    "servicos-gerais": "Serviços gerais",
    "outros": "Outros",
}

# Prefixos de palavra (já sem acento). Termos com espaço casam a sequência exata.
REGRAS: dict[str, list[str]] = {
    "alimentacao": [
        "alimenticio", "alimentacao", "genero alimenticio", "merenda", "refeic", "marmit",
        "lanche", "hortifruti", "carne", "frango", "arroz", "feijao", "cesta basica",
        "padaria", "panific", "bebida", "cafe ", "leite", "agua mineral", "pereciv", "buffet",
        "coffee break", "cozinha",
    ],
    "limpeza": [
        "limpeza", "higieniz", "saneante", "detergente", "desinfetante", "sabao", "vassoura",
        "dedetiza", "desinsetiz", "descartavel", "papel higienico", "lixo", "residuos",
        "conservacao e limpeza", "jardinagem",
    ],
    "obras-e-reformas": [
        "obra", "reforma", "construc", "pavimenta", "asfalt", "engenharia", "edifica",
        "alvenaria", "drenagem", "terraplan", "recapeamento", "calcada", "ponte", "cimento",
        "tijolo", "tinta", "pintura", "cobertura", "telhado", "saneamento basico",
        "manutencao predial", "ampliacao", "paviment", "bueiro", "ferramenta", "playground",
    ],
    "ti-e-informatica": [
        "informatica", "computador", "notebook", "software", "sistema de gestao", "licenca de uso",
        "impressora", "toner", "cartucho", "servidor", "rede de dados", "switch", "roteador",
        "nobreak", "monitor", "tecnologia da informacao", "hospedagem", "internet",
        "telefonia", "cabeamento", "tablet", "periferico", "cftv", "camera",
    ],
    "saude": [
        "medic", "farmac", "hospitalar", "saude", "odontolog", "laborator", "insumo",
        "cirurgic", "ambulanc", "enfermagem", "vacina", "curativo", "luva", "seringa", "exame",
        "ortopedic", "fisioterap", "oxigenio", "reagente", "clinic",
    ],
    "veiculos-e-combustivel": [
        "veicul", "combustivel", "gasolina", "diesel", "etanol", "lubrificante", "pneu",
        "automotiv", "caminhao", "onibus", "motocicleta", "locacao de veiculo", "oficina",
        "peca de reposicao", "abastecimento", "frota", "retroescavadeira", "trator",
        "maquinas pesadas", "carro", "viatura",
    ],
    "material-de-escritorio": [
        "material de escritorio", "papelaria", "papel a4", "resma", "caneta", "grampe",
        "pasta ", "envelope", "expediente", "mobiliario", "cadeira", "mesa ", "armario",
        "arquivo", "material de consumo", "carimbo", "lapis", "caderno", "estante",
    ],
    "eventos": [
        "evento", "festival", "show", "palco", "sonorizacao", "cerimonial", "trio eletrico",
        "decoracao", "tenda", "feira", "festividade", "carnaval", "natal", "aniversario",
        "apresentacao artistic", "banda", "iluminacao cenica", "artistic", "campeonato",
        "arbitragem", "esportiv",
    ],
    "servicos-gerais": [
        "servicos gerais", "vigilancia", "portaria", "seguranca patrimonial", "manutencao",
        "mao de obra", "terceirizad", "copeira", "recepcion", "motorista", "locacao",
        "lavanderia", "transporte", "ar condicionado", "elevador", "gerador", "reprograf",
        "dedicacao exclusiva", "consultoria", "assessoria", "treinamento", "capacitacao",
        "curso", "inscricoes", "agenciamento", "passagens",
    ],
}

# Ordem de desempate (mais específica antes da genérica).
PRIORIDADE = [
    "saude", "ti-e-informatica", "veiculos-e-combustivel", "alimentacao", "obras-e-reformas",
    "limpeza", "material-de-escritorio", "eventos", "servicos-gerais",
]


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " " + re.sub(r"[^a-z0-9]+", " ", text).strip() + " "


def _hits(text: str, patterns: list[str]) -> list[str]:
    found = []
    for p in patterns:
        needle = " " + p.strip() + (" " if p.endswith(" ") else "")
        if needle in text:
            found.append(p.strip())
    return found


def classify(objeto: str) -> tuple[str, list[str]]:
    """Devolve (slug da categoria, palavras-chave que casaram)."""
    text = normalize_text(objeto or "")
    best, best_hits = "outros", []
    for slug in PRIORIDADE:
        hits = _hits(text, REGRAS[slug])
        if len(hits) > len(best_hits):
            best, best_hits = slug, hits
    return best, best_hits
