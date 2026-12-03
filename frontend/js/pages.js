// Páginas: listagem/CRUD genérico, detalhe mestre-detalhe, painel e relatórios.
import { api, ApiError } from "./api.js";
import { h, modal, confirmDialog, toast, icon, cellValue, fmtDate, fmtNum, fmtTime, badge } from "./ui.js";

export const state = { meta: {}, user: null };
const lookupCache = {};

export async function getLookup(key) {
  if (!lookupCache[key]) lookupCache[key] = (await api("/lookup/" + key)).items;
  return lookupCache[key];
}
const invalidate = (key) => { delete lookupCache[key]; };

const isAssociation = (m) => m.columns.every((c) => c.readonly || m.pk.includes(c.name));
const listCols = (m, hide = []) => m.columns.filter((c) => c.list && !hide.includes(c.name));

// ===================================================================== formulário
export async function openForm(m, { row = null, presets = {}, onSaved }) {
  const editing = !!row;
  const fields = m.columns.filter((c) => !c.readonly && !(c.name in presets));
  const lookups = {};
  await Promise.all(fields.filter((c) => c.type === "fk").map(async (c) => { lookups[c.ref] = await getLookup(c.ref); }));

  const inputs = {};
  const errBox = h("div", { class: "form-error", role: "alert", hidden: true });
  const grid = h("div", { class: "form-grid" });

  fields.forEach((c) => {
    let input;
    const id = "f_" + c.name;
    const attrs = { id, name: c.name };
    if (c.type === "textarea") input = h("textarea", { ...attrs, rows: 3, maxlength: c.maxlength });
    else if (c.type === "select") {
      input = h("select", attrs, h("option", { value: "" }, "— selecione —"),
        c.options.map((o) => h("option", { value: o }, o)));
    } else if (c.type === "fk") {
      input = h("select", attrs, h("option", { value: "" }, "— selecione —"),
        (lookups[c.ref] || []).map((o) => h("option", { value: o.id }, o.label)));
    } else if (c.type === "int" || c.type === "decimal") {
      input = h("input", { ...attrs, type: "number", inputmode: "decimal",
        step: c.type === "int" ? 1 : (c.step || 0.01), min: c.min, max: c.max });
    } else if (c.type === "date") input = h("input", { ...attrs, type: "date" });
    else if (c.type === "time") input = h("input", { ...attrs, type: "time" });
    else if (c.type === "password") input = h("input", { ...attrs, type: "password", autocomplete: "new-password",
      placeholder: editing ? "(manter atual)" : "" });
    else input = h("input", { ...attrs, type: "text", maxlength: c.maxlength });

    // valor inicial
    if (editing && c.type !== "password") {
      const v = row[c.name];
      if (v != null) input.value = c.type === "time" ? String(v).slice(0, 5) : String(v);
    } else if (!editing && c.default != null && c.type !== "password") input.value = String(c.default);
    if (editing && m.pk.includes(c.name)) input.disabled = true;   // chave composta não muda

    inputs[c.name] = input;
    const err = h("div", { class: "field-error", id: "e_" + c.name });
    const wide = c.type === "textarea";
    grid.append(h("div", { class: "field" + (wide ? " full" : "") },
      h("label", { for: id }, c.label, c.required ? h("span", { class: "req", title: "obrigatório" }, " *") : ""),
      input, c.help ? h("div", { class: "help" }, c.help) : "", err));
  });

  const submit = h("button", { class: "btn primary", type: "submit" }, editing ? "Salvar alterações" : "Cadastrar");
  const form = h("form", { novalidate: true }, errBox, grid,
    h("div", { class: "form-actions" },
      h("button", { class: "btn", type: "button", onclick: () => mdl.close() }, "Cancelar"), submit));
  const mdl = modal((editing ? "Editar " : "Novo(a) ") + m.label.toLowerCase(), form, { wide: fields.length > 6 });

  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    errBox.hidden = true;
    form.querySelectorAll(".field-error").forEach((e) => { e.textContent = ""; });
    form.querySelectorAll(".invalid").forEach((e) => e.classList.remove("invalid"));
    const body = { ...presets };
    fields.forEach((c) => {
      if (editing && m.pk.includes(c.name)) return;
      body[c.name] = inputs[c.name].value;
    });
    submit.disabled = true;
    try {
      const saved = editing
        ? await api(`/${m.key}/${row._key}`, { method: "PUT", body })
        : await api(`/${m.key}`, { method: "POST", body });
      invalidate(m.key);
      mdl.close();
      toast(editing ? "Registro atualizado." : "Registro cadastrado.");
      onSaved && onSaved(saved);
    } catch (e) {
      submit.disabled = false;
      if (!(e instanceof ApiError)) throw e;
      Object.entries(e.fields || {}).forEach(([k, msg]) => {
        const box = form.querySelector("#e_" + k);
        if (box) { box.textContent = msg; inputs[k] && inputs[k].classList.add("invalid"); }
      });
      errBox.textContent = e.message;
      errBox.hidden = false;
      errBox.scrollIntoView({ block: "nearest" });
    }
  });
}

export async function removeRow(m, row, onDone) {
  const ok = await confirmDialog(`Excluir ${m.label.toLowerCase()} "${row._label}"? Esta ação não pode ser desfeita.`);
  if (!ok) return;
  try {
    await api(`/${m.key}/${row._key}`, { method: "DELETE" });
    invalidate(m.key);
    toast("Registro excluído.");
    onDone && onDone();
  } catch (e) {
    if (!(e instanceof ApiError)) throw e;
    toast(e.message, "err");
  }
}

// ===================================================================== tabela
function rowActions(m, row, reload, { detailLink = true } = {}) {
  const acts = [];
  if (m.detail && detailLink) {
    acts.push(h("a", { class: "icon-btn", href: `#/d/${m.key}/${row._key}`, title: "Detalhes", "aria-label": "Detalhes" }, icon("eye")));
  }
  if (m.can_write) {
    if (m.ops.includes("update") && !isAssociation(m)) {
      acts.push(h("button", { class: "icon-btn", title: "Editar", "aria-label": "Editar",
        onclick: () => openForm(m, { row, onSaved: reload }) }, icon("edit")));
    }
    if (m.ops.includes("delete")) {
      acts.push(h("button", { class: "icon-btn danger", title: "Excluir", "aria-label": "Excluir",
        onclick: () => removeRow(m, row, reload) }, icon("trash")));
    }
  }
  return h("div", { class: "row-actions" }, acts);
}

function buildTable(m, rows, { hide = [], reload, sort, onSort, detailLink = true }) {
  const cols = listCols(m, hide);
  const head = h("tr", null, cols.map((c) => {
    const active = sort && sort.col === c.name;
    return h("th", { class: c.type === "decimal" || c.type === "int" ? "num" : "", "aria-sort": active ? (sort.dir === "asc" ? "ascending" : "descending") : null },
      onSort && c.type !== "textarea"
        ? h("button", { class: "th-btn", onclick: () => onSort(c.name) }, c.label, active ? (sort.dir === "asc" ? " ▲" : " ▼") : "")
        : c.label);
  }), h("th", { class: "actions-col" }, ""));
  const linkIdx = Math.max(0, cols.findIndex((c) => !m.pk.includes(c.name)));   // 1ª coluna que não é a chave
  const body = rows.map((r) => h("tr", null,
    cols.map((c, i) => {
      let v = cellValue(c, r);
      if (i === linkIdx && m.detail && detailLink && v !== "") v = h("a", { href: `#/d/${m.key}/${r._key}` }, v);
      return h("td", { class: c.type === "decimal" || c.type === "int" ? "num" : "", "data-label": c.label }, v);
    }),
    h("td", { class: "actions-col" }, rowActions(m, r, reload, { detailLink }))));
  return h("div", { class: "table-wrap" }, h("table", { class: "data" }, h("thead", null, head), h("tbody", null, body)));
}

// ===================================================================== listagem
export async function listPage(root, key) {
  const m = state.meta[key];
  if (!m) { root.append(h("p", { class: "empty" }, "Recurso não disponível para o seu perfil.")); return; }
  const st = { q: "", page: 1, per_page: 15, sort: null, filters: {}, de: "", ate: "" };

  const title = h("div", { class: "page-head" },
    h("div", null, h("h1", null, m.plural), m.note ? h("p", { class: "muted" }, m.note) : ""),
    m.can_write && m.ops.includes("create")
      ? h("button", { class: "btn primary", onclick: () => openForm(m, { onSaved: load }) }, icon("plus"), " Novo(a)") : "");

  // filtros
  const filterCols = m.columns.filter((c) => (c.type === "select" || c.type === "fk") && c.list).slice(0, 3);
  const filterEls = [];
  for (const c of filterCols) {
    const opts = c.type === "select" ? c.options.map((o) => ({ id: o, label: o })) : await getLookup(c.ref);
    const sel = h("select", { "aria-label": "Filtrar por " + c.label, onchange: () => { st.filters[c.name] = sel.value; st.page = 1; load(); } },
      h("option", { value: "" }, c.label + ": todos"), opts.map((o) => h("option", { value: o.id }, o.label)));
    filterEls.push(sel);
  }
  const search = m.searchable ? h("div", { class: "search" }, icon("search"),
    h("input", { type: "search", placeholder: "Buscar…", "aria-label": "Buscar",
      oninput: debounce((e) => { st.q = e.target.value; st.page = 1; load(); }, 300) })) : "";
  const dates = m.date_col ? [
    h("label", { class: "inline" }, "De ", h("input", { type: "date", onchange: (e) => { st.de = e.target.value; st.page = 1; load(); } })),
    h("label", { class: "inline" }, "Até ", h("input", { type: "date", onchange: (e) => { st.ate = e.target.value; st.page = 1; load(); } })),
  ] : "";
  const toolbar = h("div", { class: "toolbar" }, search, filterEls, dates);

  const holder = h("div", null);
  const pager = h("div", { class: "pager" });
  root.append(title, toolbar, h("div", { class: "card flush" }, holder), pager);

  async function load() {
    const params = { q: st.q, page: st.page, per_page: st.per_page, de: st.de, ate: st.ate,
      sort: st.sort && st.sort.col, dir: st.sort && st.sort.dir };
    Object.entries(st.filters).forEach(([k, v]) => { params["f_" + k] = v; });
    let data;
    try { data = await api("/" + key, { params }); } catch (e) { holder.replaceChildren(h("p", { class: "empty" }, e.message)); return; }
    holder.replaceChildren(data.items.length
      ? buildTable(m, data.items, { reload: load, sort: st.sort,
        onSort: (c) => { st.sort = st.sort && st.sort.col === c ? { col: c, dir: st.sort.dir === "asc" ? "desc" : "asc" } : { col: c, dir: "asc" }; load(); } })
      : h("p", { class: "empty" }, "Nenhum registro encontrado."));
    pager.replaceChildren(
      h("span", { class: "muted" }, `${data.total} registro(s)`),
      h("div", { class: "pager-btns" },
        h("button", { class: "btn small", disabled: data.page <= 1, onclick: () => { st.page--; load(); } }, "‹ Anterior"),
        h("span", null, `Página ${data.page} de ${data.pages}`),
        h("button", { class: "btn small", disabled: data.page >= data.pages, onclick: () => { st.page++; load(); } }, "Próxima ›")));
  }
  await load();
}

function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

// ===================================================================== detalhe
export async function detailPage(root, key, id) {
  const m = state.meta[key];
  if (!m) { root.append(h("p", { class: "empty" }, "Recurso não disponível.")); return; }
  let row;
  try { row = await api(`/${key}/${id}`); } catch (e) { root.append(h("p", { class: "empty" }, e.message)); return; }

  const head = h("div", { class: "page-head" },
    h("div", null, h("a", { class: "back", href: `#/e/${key}` }, icon("back"), ` ${m.plural}`), h("h1", null, row._label)),
    m.can_write ? h("div", { class: "head-actions" },
      h("button", { class: "btn", onclick: () => openForm(m, { row, onSaved: () => route() }) }, icon("edit"), " Editar"),
      h("button", { class: "btn danger-outline", onclick: () => removeRow(m, row, () => { location.hash = `#/e/${key}`; }) }, icon("trash"), " Excluir")) : "");

  const dl = h("dl", { class: "facts" });
  m.columns.filter((c) => c.type !== "textarea" || row[c.name]).forEach((c) => {
    const v = cellValue(c, row);
    if (c.name === m.pk[0] && c.readonly) return;
    dl.append(h("div", { class: c.type === "textarea" ? "fact full" : "fact" }, h("dt", null, c.label), h("dd", null, v === "" ? "—" : v)));
  });
  root.append(head, h("div", { class: "card" }, dl));

  for (const ch of m.children) {
    const cm = state.meta[ch.entity];
    if (!cm) continue;
    const holder = h("div", null);
    const section = h("section", { class: "card flush child" },
      h("div", { class: "child-head" }, h("h2", null, ch.title),
        cm.can_write && cm.ops.includes("create")
          ? h("button", { class: "btn small primary", onclick: () => openForm(cm, { presets: { [ch.fk]: Number(row[m.pk[0]]) }, onSaved: loadChild }) }, icon("plus"), " Adicionar") : ""),
      holder);
    root.append(section);
    async function loadChild() {
      const data = await api("/" + ch.entity, { params: { ["f_" + ch.fk]: row[m.pk[0]], per_page: 100 } });
      holder.replaceChildren(data.items.length
        ? buildTable(cm, data.items, { hide: [ch.fk], reload: async () => { await loadChild(); }, detailLink: false })
        : h("p", { class: "empty small" }, "Nenhum registro vinculado."));
    }
    await loadChild();
  }
}

// ===================================================================== painel
export async function dashboardPage(root) {
  const d = await api("/dashboard");
  const c = d.cards;
  const card = (label, value, sub, href) => h(href ? "a" : "div", { class: "stat", href }, h("span", { class: "stat-label" }, label),
    h("span", { class: "stat-value" }, value), sub ? h("span", { class: "stat-sub" }, sub) : "");
  const panel = (title, content, cls = "") => h("section", { class: "card panel " + cls }, h("h2", null, title), content);
  const none = (t) => h("p", { class: "empty small" }, t);
  const list = (items) => h("ul", { class: "plain" }, items);

  root.append(
    h("div", { class: "page-head" }, h("div", null, h("h1", null, `Olá, ${state.user.nome_completo.split(" ")[0]}`),
      h("p", { class: "muted" }, "Visão geral da Fazenda Experimental da UFGD"))),
    h("div", { class: "stats" },
      card("Projetos em andamento", c.projetos_andamento, null, "#/e/projeto"),
      card("Áreas cadastradas", c.areas, `${fmtNum(c.area_total_ha)} ha no total`, "#/e/area"),
      card("Culturas em ciclo", c.culturas_ativas, null, "#/e/cultura"),
      card("Atividades no mês", c.atividades_mes, null, "#/e/atividade"),
      card("Máquinas operacionais", `${c.maquinas_operacionais}/${c.maquinas_total}`, null, "#/e/maquina"),
      card("Solicitações em aberto", c.solicitacoes_abertas, null, "#/e/solicitacao")),
    h("div", { class: "grid-2" },
      panel("Estoque crítico", d.estoque_critico.length ? list(d.estoque_critico.map((i) =>
        h("li", null, h("a", { href: `#/d/insumo/${i.id_insumo}` }, i.nome), h("span", { class: "right bad-text" },
          `${fmtNum(i.qtde_disponivel)} / mín. ${fmtNum(i.estoque_minimo)} ${i.unidade_medida}`)))) : none("Nenhum insumo abaixo do estoque mínimo.")),
      panel("Validade de insumos (próximos 60 dias)", d.insumos_vencendo.length ? list(d.insumos_vencendo.map((i) =>
        h("li", null, h("a", { href: `#/d/insumo/${i.id_insumo}` }, i.nome),
          h("span", { class: "right" }, i.vencido ? badge("Vencido") : "", " ", fmtDate(i.data_validade))))) : none("Nenhum insumo vencendo.")),
      panel("Manutenções próximas ou atrasadas", d.manutencoes_proximas.length ? list(d.manutencoes_proximas.map((i) =>
        h("li", null, h("a", { href: `#/d/maquina/${i.id_maquina}` }, i.nome),
          h("span", { class: "right" }, i.atrasada ? badge("Vencido") : "", " ", fmtDate(i.proxima_manutencao))))) : none("Nenhuma manutenção prevista em 30 dias.")),
      panel("Solicitações pendentes", d.solicitacoes.length ? list(d.solicitacoes.map((i) =>
        h("li", null, h("span", null, `#${i.id_solicitacao} ${i.tipo_servico}`, h("small", { class: "muted" }, ` · ${i.area}`)),
          h("span", { class: "right" }, badge(i.prioridade), " ", badge(i.situacao))))) : none("Sem solicitações pendentes.")),
      panel("Últimas atividades", list(d.ultimas_atividades.map((i) =>
        h("li", null, h("a", { href: `#/d/atividade/${i.id_atividade}` }, `${i.tipo_atividade}`),
          h("span", { class: "right muted" }, `${fmtDate(i.data_atividade)} · ${i.area}`)))), "span-2"),
      panel("Clima — última leitura por estação", d.clima.length ? h("div", { class: "table-wrap" }, h("table", { class: "data" },
        h("thead", null, h("tr", null, ["Estação", "Data", "Hora", "Temp. (°C)", "Umidade (%)", "Chuva (mm)", "Vento (m/s)"].map((t) => h("th", null, t)))),
        h("tbody", null, d.clima.map((i) => h("tr", null, h("td", null, i.estacao), h("td", null, fmtDate(i.data_medicao)),
          h("td", null, fmtTime(i.horario)), h("td", { class: "num" }, fmtNum(i.temperatura)), h("td", { class: "num" }, fmtNum(i.umidade_relativa)),
          h("td", { class: "num" }, fmtNum(i.precipitacao)), h("td", { class: "num" }, fmtNum(i.vel_vento))))))) : none("Sem leituras."), "span-2")));
}

// ===================================================================== relatórios
export async function reportsPage(root) {
  const list = (await api("/relatorios")).items;
  const sel = h("select", { id: "rep", "aria-label": "Relatório" }, list.map((r) => h("option", { value: r.key }, r.title)));
  const de = h("input", { type: "date", id: "rde" });
  const ate = h("input", { type: "date", id: "rate" });
  const periodBox = h("div", { class: "inline-group" }, h("label", { class: "inline" }, "De ", de), h("label", { class: "inline" }, "Até ", ate));
  const out = h("div", { class: "card flush" }, h("p", { class: "empty" }, "Selecione um relatório e clique em Gerar."));
  let current = null;

  const syncPeriod = () => { periodBox.style.display = list.find((r) => r.key === sel.value).periodo ? "" : "none"; };
  sel.addEventListener("change", syncPeriod);
  syncPeriod();

  async function gerar() {
    try {
      current = await api("/relatorios/" + sel.value, { params: { de: de.value, ate: ate.value } });
    } catch (e) { toast(e.message, "err"); return; }
    const fmtCell = (col, v) => {
      if (v == null || v === "") return "";
      if (/^data_|validade$/.test(col.key) && /^\d{4}-\d{2}-\d{2}/.test(v)) return fmtDate(v);
      if (typeof v === "number") return fmtNum(v);
      if (["Crítico", "Vencido", "Vence em 60 dias", "Normal", "Ok"].includes(v)) return badge(v);
      return String(v);
    };
    out.replaceChildren(
      h("div", { class: "report-head" }, h("h2", null, current.title), h("span", { class: "muted" }, `${current.rows.length} linha(s) · gerado em ${fmtDate(current.generated_at)}`)),
      current.rows.length ? h("div", { class: "table-wrap" }, h("table", { class: "data" },
        h("thead", null, h("tr", null, current.columns.map((c) => h("th", null, c.label)))),
        h("tbody", null, current.rows.map((r) => h("tr", null, current.columns.map((c) =>
          h("td", { class: typeof r[c.key] === "number" ? "num" : "", "data-label": c.label }, fmtCell(c, r[c.key])))))))) : h("p", { class: "empty" }, "Sem dados para o filtro informado."));
  }

  function exportCsv() {
    if (!current) { toast("Gere um relatório primeiro.", "err"); return; }
    const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const lines = [current.columns.map((c) => esc(c.label)).join(";")];
    current.rows.forEach((r) => lines.push(current.columns.map((c) => esc(r[c.key])).join(";")));
    const blob = new Blob(["﻿" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
    const a = h("a", { href: URL.createObjectURL(blob), download: `relatorio_${current.key}.csv` });
    document.body.append(a); a.click(); a.remove();
  }

  root.append(
    h("div", { class: "page-head" }, h("div", null, h("h1", null, "Relatórios"), h("p", { class: "muted" }, "Consultas gerenciais com junção e agrupamento de tabelas"))),
    h("div", { class: "toolbar" }, sel, periodBox,
      h("button", { class: "btn primary", onclick: gerar }, "Gerar"),
      h("button", { class: "btn", onclick: exportCsv }, icon("download"), " CSV"),
      h("button", { class: "btn", onclick: () => window.print() }, icon("print"), " Imprimir")),
    out);
}

let route = () => {};
export function setRouter(fn) { route = fn; }
