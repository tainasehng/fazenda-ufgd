// Utilitários de interface: criação de elementos, toasts, modais, formatação.

export function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "dataset") Object.assign(el.dataset, v);
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  kids.flat(Infinity).forEach((c) => {
    if (c == null || c === false) return;
    el.append(c.nodeType ? c : document.createTextNode(String(c)));
  });
  return el;
}

export const $ = (sel, root = document) => root.querySelector(sel);

export function toast(msg, kind = "ok") {
  const t = h("div", { class: "toast " + kind, role: "status" }, msg);
  $("#toasts").append(t);
  setTimeout(() => t.classList.add("hide"), 3800);
  setTimeout(() => t.remove(), 4300);
}

// ---------------------------------------------------------------- modal
export function modal(title, body, { wide = false, onClose } = {}) {
  const close = () => { overlay.remove(); document.removeEventListener("keydown", esc); onClose && onClose(); };
  const esc = (e) => { if (e.key === "Escape") close(); };
  // Clique no fundo NÃO fecha (a barra de rolagem fica no fundo e o formulário perderia os dados); use ×, Cancelar ou Esc.
  const overlay = h("div", { class: "overlay" },
    h("div", { class: "modal" + (wide ? " wide" : ""), role: "dialog", "aria-modal": "true", "aria-label": title },
      h("div", { class: "modal-head" }, h("h2", null, title),
        h("button", { class: "icon-btn", type: "button", "aria-label": "Fechar", onclick: close }, "×")),
      h("div", { class: "modal-body" }, body)));
  document.body.append(overlay);
  document.addEventListener("keydown", esc);
  const first = overlay.querySelector("input:not([type=hidden]):not([disabled]),select,textarea");
  if (first) first.focus();
  return { close, overlay };
}

export function confirmDialog(message, okLabel = "Excluir") {
  return new Promise((resolve) => {
    let done = false;
    const finish = (v) => { if (!done) { done = true; m.close(); resolve(v); } };
    const m = modal("Confirmação",
      h("div", null,
        h("p", null, message),
        h("div", { class: "form-actions" },
          h("button", { class: "btn", type: "button", onclick: () => finish(false) }, "Cancelar"),
          h("button", { class: "btn danger", type: "button", onclick: () => finish(true) }, okLabel))),
      { onClose: () => finish(false) });
  });
}

// ------------------------------------------------------------ formatação
const nf2 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 });
const nf6 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 6 });

export function fmtDate(v) {
  if (!v) return "";
  const m = String(v).match(/^(\d{4})-(\d{2})-(\d{2})/);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : String(v);
}
export const fmtTime = (v) => (v ? String(v).slice(0, 5) : "");
export function fmtNum(v, col) {
  if (v == null || v === "") return "";
  const n = Number(v);
  if (Number.isNaN(n)) return String(v);
  return (col && (col.name === "latitude" || col.name === "longitude") ? nf6 : nf2).format(n);
}
export function fmtDateTime(v) {
  if (!v) return "";
  const s = String(v).replace("T", " ");
  return fmtDate(s) + " " + s.slice(11, 16);
}

const GOOD = ["Ativo", "Ativa", "Concluído", "Concluída", "Operacional", "Entrada", "Normal", "Ok", "Em uso"];
const WARN = ["Em andamento", "Em análise", "Agendada", "Média", "Descanso", "Planejado", "Aprovada", "Em execução",
  "Em manutenção", "Aberta", "Vence em 60 dias", "Disponível"];
const BAD = ["Inativo", "Inativa", "Cancelado", "Cancelada", "Urgente", "Alta", "Interditada", "Crítico", "Vencido", "Suspenso", "Saída"];

export function badge(v) {
  if (!v) return "";
  const kind = GOOD.includes(v) ? "good" : WARN.includes(v) ? "warn" : BAD.includes(v) ? "bad" : "neutral";
  return h("span", { class: "badge " + kind }, v);
}

export function cellValue(col, row) {
  const v = row[col.name];
  if (col.type === "fk") return (row._fk && row._fk[col.name]) || (v == null ? "" : v);
  if (v == null || v === "") return "";
  if (col.type === "date") return fmtDate(v);
  if (col.type === "time") return fmtTime(v);
  if (col.type === "decimal") return fmtNum(v, col);
  if (col.type === "select") return badge(v);
  if (col.name === "data_hora") return fmtDateTime(v);
  return String(v);
}

export function icon(name) {
  const paths = {
    plus: "M12 5v14M5 12h14", edit: "M4 20h4l10-10-4-4L4 16v4zM14 6l4 4", trash: "M5 7h14M10 11v6M14 11v6M6 7l1 12h10l1-12M9 7V4h6v3",
    eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 100 6 3 3 0 000-6z",
    back: "M15 6l-6 6 6 6", download: "M12 4v12M7 11l5 5 5-5M5 20h14", print: "M7 9V4h10v5M7 17H5v-6h14v6h-2M7 14h10v6H7z",
    search: "M11 4a7 7 0 100 14 7 7 0 000-14zM21 21l-5-5",
  };
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "ico");
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", paths[name] || "");
  svg.append(p);
  return svg;
}
