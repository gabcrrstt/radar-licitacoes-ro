# 📡 Radar de Licitações RO

Compras públicas de Rondônia, separadas por ramo de negócio, atualizadas todo dia de madrugada, para pequenas empresas e MEIs.

[![CI](https://github.com/gabcrrstt/radar-licitacoes-ro/actions/workflows/ci.yml/badge.svg)](https://github.com/gabcrrstt/radar-licitacoes-ro/actions/workflows/ci.yml)
[![Daily](https://github.com/gabcrrstt/radar-licitacoes-ro/actions/workflows/daily.yml/badge.svg)](https://github.com/gabcrrstt/radar-licitacoes-ro/actions/workflows/daily.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-2dd4bf)
![JS puro](https://img.shields.io/badge/site-HTML%20%2B%20JS%20puro-a78bfa)
![MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-f5c069)

**🔗 Demo: https://gabcrrstt.github.io/radar-licitacoes-ro/**

<p>
<img src="docs/screenshot-desktop.png" alt="Site no desktop" width="62%">
<img src="docs/screenshot-mobile.png" alt="Site no celular" width="26%">
</p>

> ⚠ Resumo automático de dados abertos, sem valor oficial. **Confirme sempre no edital oficial** (cada item tem link para a página do PNCP).

## 📌 Sobre

Quem tem uma pequena empresa ou é MEI pode vender ao governo, mas as oportunidades ficam espalhadas em centenas de órgãos e o prazo de proposta costuma ser curto. O radar lê a API pública do PNCP (Portal Nacional de Contratações Públicas), guarda uma janela móvel de 60 dias das contratações de Rondônia, classifica cada uma em um ramo de negócio e publica um site estático com busca, filtros e feeds RSS. Não há servidor: um workflow agendado do GitHub Actions atualiza os dados e o site.

## ✨ Funcionalidades

- Números do dia: publicadas ontem e hoje, abertas para proposta e total da janela, cada uma com o valor estimado somado.
- Busca por texto (objeto, órgão, cidade) e filtros por categoria, cidade, órgão e modalidade.
- Opção "só abertas para proposta" (ligada por padrão), com o prazo destacado (em coral quando faltam menos de 72 h) e ordenação por prazo, data ou valor.
- Valor estimado e link para a página oficial de cada item no PNCP.
- Um feed RSS por categoria em `docs/feeds/<categoria>.xml` (mais `todas.xml`), com as 50 publicações mais recentes.
- Se a fonte falhar, os dados anteriores são mantidos e o site avisa que a atualização está atrasada ou teve falhas.
- Categorias: alimentação, limpeza, obras e reformas, TI e informática, saúde, veículos e combustível, material de escritório, eventos, serviços gerais e outros.

## 🏗 Arquitetura

```mermaid
flowchart LR
  A[PNCP API<br/>publicacao + proposta] --> B[radar.pncp<br/>fetch + normalize]
  B --> C[radar.classify<br/>regras de palavras-chave]
  C --> D[data/items.json<br/>janela de 60 dias]
  D --> E[docs/items.json + feeds/*.xml]
  E --> F[GitHub Pages]
  G[Actions diário 04:30 Porto Velho] --> B
```

Modalidades consultadas (códigos do manual da API): 4 concorrência eletrônica, 5 concorrência presencial, 6 pregão eletrônico, 7 pregão presencial, 8 dispensa, 9 inexigibilidade. Além delas, o endpoint `contratacoes/proposta` traz tudo o que está com proposta aberta (inclusive credenciamentos e itens publicados antes da janela). Na primeira execução baixa 60 dias; nas seguintes, os últimos 10 dias, que também atualizam itens alterados.

**Classificação.** As regras estão em [`src/radar/classify.py`](src/radar/classify.py). O objeto é normalizado (minúsculas, sem acento) e comparado com prefixos de palavras por categoria. Vence a categoria com mais palavras distintas encontradas; empate é decidido por uma ordem de prioridade fixa; sem nenhuma palavra, é "outros". Cada item guarda as palavras que casaram, então a decisão é auditável. É heurística e erra: na primeira carga local (2.536 itens), 512 ficaram em "outros".

**Boas maneiras com a fonte.** User-Agent identificando o repositório, 1,5 s entre requisições, janelas de 10 dias, tentativas com espera crescente.

## 🛠 Tecnologias

Python 3.12 (`requests`), pytest, ruff, HTML/CSS/JS sem framework, GitHub Actions e GitHub Pages. Fontes Sora, IBM Plex Sans e JetBrains Mono.

## ▶ Como rodar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m radar.daily            # busca no PNCP (a primeira vez leva alguns minutos) e gera data/ e docs/
python -m radar.daily --no-fetch # só reclassifica e reconstrói site e feeds
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Abra http://127.0.0.1:8000. Não é preciso nenhuma credencial (veja `.env.example`).

## 🧪 Testes

```bash
ruff check . && pytest -q
```

25 testes cobrem a classificação (casos por categoria, palavras devolvidas, casamento só no início da palavra), a normalização de registros reais do PNCP (fixture em `tests/fixtures/`), prazo em horário de Brasília, poda da janela, somas do dia, divisão em janelas de datas e validade dos feeds RSS. Nenhum teste chama a rede.

## 📂 Estrutura

```
src/radar/pncp.py      cliente da API e normalização
src/radar/classify.py  categorias e regras
src/radar/store.py     janela móvel, abertas, números do dia
src/radar/feeds.py     RSS por categoria
src/radar/daily.py     job diário
data/items.json        janela de 60 dias (commitada pelo workflow)
docs/                  site estático, items.json e feeds/
.github/workflows/     ci.yml, daily.yml, pages.yml
```

## 🗺 Próximos passos

- Melhorar as regras para reduzir "outros" e medir a taxa de acerto com uma amostra rotulada à mão.
- Buscar os itens de cada contratação (`/itens`) para classificar por produto, não só pelo objeto.
- Filtro por faixa de valor e destaque para licitações exclusivas de ME/EPP.
- Aviso por e-mail ou Telegram para uma categoria.

## 📚 Fonte e licença dos dados

[PNCP, API de consulta](https://pncp.gov.br/api/consulta/swagger-ui/index.html): dados abertos do governo federal, de acesso público. Este projeto não é afiliado ao PNCP. Código sob licença MIT.

## 👩‍💻 Autora

Gabrielly Cristine · [portfólio](https://gabcrrstt.github.io/) · [GitHub](https://github.com/gabcrrstt)

<details>
<summary>🇬🇧 English summary</summary>

A daily radar of public procurement in Rondônia (Brazil) for small businesses. A scheduled GitHub Actions job pulls the public PNCP API, keeps a rolling 60-day window, classifies each notice with transparent keyword rules, and publishes a static site (search, filters, open-for-proposal view with deadlines, estimated values, links to the official page) plus one RSS feed per category. Python 3.12, plain JS, 25 pytest tests. Always confirm on the official notice.

</details>
