"use strict";
const CATS = {
  "alimentacao": "Alimentação", "limpeza": "Limpeza", "obras-e-reformas": "Obras e reformas",
  "ti-e-informatica": "TI e informática", "saude": "Saúde",
  "veiculos-e-combustivel": "Veículos e combustível", "material-de-escritorio": "Material de escritório",
  "eventos": "Eventos", "servicos-gerais": "Serviços gerais", "outros": "Outros",
};
const PAGE = 30;
const $ = (id) => document.getElementById(id);
const brl = (v) => v == null ? "valor não informado"
  : v.toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
const norm = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
// O PNCP informa horários de Brasília (UTC-3) sem fuso.
const when = (s) => s ? new Date(s + "-03:00") : null;
const fmt = (d) => d.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "America/Sao_Paulo" });

let items = [], shown = PAGE;

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

function fill(select, label, values) {
  select.replaceChildren(new Option(label, ""));
  for (const [v, t] of values) select.add(new Option(t, v));
}

function uniq(key) {
  return [...new Set(items.map((i) => i[key]).filter(Boolean))].sort((a, b) => a.localeCompare(b, "pt-BR")).map((v) => [v, v]);
}

function filtered() {
  const q = norm($("q").value.trim()), now = new Date();
  const f = { cat: $("cat").value, city: $("city").value, org: $("org").value, mod: $("mod").value };
  const onlyOpen = $("open").checked;
  const rows = items.filter((i) =>
    (!onlyOpen || (i.end && i.end > now)) &&
    (!f.cat || i.categoria === f.cat) && (!f.city || i.cidade === f.city) &&
    (!f.org || i.orgao === f.org) && (!f.mod || i.modalidade === f.mod) &&
    (!q || i.hay.includes(q)));
  const s = $("sort").value;
  if (s === "valor") rows.sort((a, b) => (b.valor || 0) - (a.valor || 0));
  else if (s === "pub") rows.sort((a, b) => b.publicacao.localeCompare(a.publicacao));
  else rows.sort((a, b) => (a.end && a.end > now ? a.end : 8.64e15) - (b.end && b.end > now ? b.end : 8.64e15) || b.publicacao.localeCompare(a.publicacao));
  return rows;
}

function card(i) {
  const li = el("li", "card"), tags = el("div", "tags");
  tags.append(el("span", "tag cat", CATS[i.categoria]), el("span", "tag", i.modalidade), el("span", "tag", i.cidade));
  const h = el("h3", null, i.objeto);
  const meta = el("p", "meta", i.orgao + " · publicado em " + new Date(i.publicacao + "-03:00").toLocaleDateString("pt-BR", { timeZone: "America/Sao_Paulo" }));
  const row = el("div", "row");
  row.append(el("span", "valor", brl(i.valor)));
  const now = new Date();
  if (i.end && i.end > now) {
    const hours = (i.end - now) / 36e5;
    row.append(el("span", "prazo" + (hours < 72 ? " soon" : ""), "Propostas até " + fmt(i.end)));
  } else if (i.end) {
    row.append(el("span", "prazo closed", "Propostas encerradas em " + fmt(i.end)));
  } else {
    row.append(el("span", "prazo closed", "Sem prazo de propostas informado"));
  }
  const a = el("a", "go", "Ver no PNCP ↗");
  a.href = i.url; a.target = "_blank"; a.rel = "noopener noreferrer";
  li.append(tags, h, meta, row, a);
  return li;
}

function render() {
  const rows = filtered();
  $("count").textContent = rows.length + (rows.length === 1 ? " resultado" : " resultados");
  const list = $("list");
  list.replaceChildren(...rows.slice(0, shown).map(card));
  if (!rows.length) list.append(el("li", "empty", "Nada encontrado com esses filtros."));
  $("more").hidden = rows.length <= shown;
}

function stamp(meta) {
  const d = new Date(meta.atualizado_em), age = (Date.now() - d) / 36e5;
  const s = $("stamp");
  s.textContent = "atualizado em " + d.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short", timeZone: "America/Porto_Velho" }) + " (Porto Velho)";
  if (age > 36 || (meta.erros && meta.erros.length)) {
    s.classList.add("stale");
    s.textContent += " · a última atualização teve falhas ou está atrasada; os dados podem estar defasados";
  }
}

async function init() {
  const res = await fetch("items.json", { cache: "no-cache" });
  const data = await res.json();
  items = data.items.map((i) => ({ ...i, end: when(i.encerramento), hay: norm([i.objeto, i.orgao, i.cidade].join(" ")) }));
  const n = data.meta.numeros;
  $("n-novos").textContent = n.novos; $("v-novos").textContent = brl(n.novos_valor);
  $("n-abertas").textContent = n.abertas; $("v-abertas").textContent = brl(n.abertas_valor);
  $("n-total").textContent = n.total; $("v-total").textContent = brl(n.total_valor);
  stamp(data.meta);
  fill($("cat"), "Todas as categorias", Object.entries(CATS));
  fill($("city"), "Todas as cidades", uniq("cidade"));
  fill($("org"), "Todos os órgãos", uniq("orgao"));
  fill($("mod"), "Todas as modalidades", uniq("modalidade"));
  const ul = $("feeds");
  for (const [slug, name] of [["todas", "Todas"], ...Object.entries(CATS)]) {
    const li = el("li"), a = el("a", null, "📡 " + name);
    a.href = "feeds/" + slug + ".xml"; li.append(a); ul.append(li);
  }
  for (const id of ["q", "open", "cat", "city", "org", "mod", "sort"]) {
    $(id).addEventListener("input", () => { shown = PAGE; render(); });
  }
  $("more").addEventListener("click", () => { shown += PAGE; render(); });
  render();
}

init().catch(() => { $("stamp").textContent = "não foi possível carregar os dados"; $("stamp").classList.add("stale"); });
