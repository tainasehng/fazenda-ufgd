// Ponto de entrada: login, layout (menu lateral) e roteamento por hash.
import { api, session, setUnauthorizedHandler, ApiError } from "./api.js";
import { h, $, modal, toast } from "./ui.js";
import { state, listPage, detailPage, dashboardPage, reportsPage, setRouter } from "./pages.js";

const app = $("#app");

setUnauthorizedHandler(() => { session.token = null; state.user = null; location.hash = "#/login"; route(); });

// ------------------------------------------------------------------- login
function loginView() {
  const err = h("div", { class: "form-error", role: "alert", hidden: true });
  const login = h("input", { id: "login", name: "login", autocomplete: "username", required: true, autofocus: true });
  const senha = h("input", { id: "senha", name: "senha", type: "password", autocomplete: "current-password", required: true });
  const btn = h("button", { class: "btn primary block", type: "submit" }, "Entrar");
  const form = h("form", { class: "login-card", onsubmit: async (e) => {
    e.preventDefault(); err.hidden = true; btn.disabled = true;
    try {
      const r = await api("/auth/login", { method: "POST", body: { login: login.value.trim(), senha: senha.value } });
      session.token = r.token;
      location.hash = "#/";
      route();
    } catch (ex) {
      err.textContent = ex.message; err.hidden = false; btn.disabled = false; senha.value = ""; senha.focus();
    }
  } },
  h("div", { class: "brand big" }, h("span", { class: "logo" }, "🌱"), h("div", null, h("strong", null, "FAECA"), h("small", null, "Fazenda Experimental · UFGD"))),
  h("h1", null, "Acessar o sistema"),
  err,
  h("div", { class: "field" }, h("label", { for: "login" }, "Login"), login),
  h("div", { class: "field" }, h("label", { for: "senha" }, "Senha"), senha),
  btn,
  h("p", { class: "muted small" }, "Sistema de gestão de dados agropecuários — Projeto de Banco de Dados (N2)."));
  app.replaceChildren(h("div", { class: "login-wrap" }, form));
}

// ------------------------------------------------------------------ layout
function changePassword() {
  const atual = h("input", { type: "password", id: "pw_atual", autocomplete: "current-password" });
  const nova = h("input", { type: "password", id: "pw_nova", autocomplete: "new-password" });
  const err = h("div", { class: "form-error", hidden: true });
  const f = h("form", { onsubmit: async (e) => {
    e.preventDefault(); err.hidden = true;
    try {
      await api("/auth/trocar-senha", { method: "POST", body: { atual: atual.value, nova: nova.value } });
      m.close(); toast("Senha alterada com sucesso.");
    } catch (ex) { err.textContent = ex.message; err.hidden = false; }
  } }, err,
  h("div", { class: "field" }, h("label", { for: "pw_atual" }, "Senha atual"), atual),
  h("div", { class: "field" }, h("label", { for: "pw_nova" }, "Nova senha (mín. 6 caracteres)"), nova),
  h("div", { class: "form-actions" }, h("button", { class: "btn", type: "button", onclick: () => m.close() }, "Cancelar"),
    h("button", { class: "btn primary", type: "submit" }, "Alterar senha")));
  const m = modal("Alterar senha", f);
}

function layout() {
  const groups = {};
  Object.values(state.meta).forEach((m) => {
    if (!m.nav) return;
    (groups[m.nav[0]] = groups[m.nav[0]] || []).push(m);
  });
  const order = ["Cadastros", "Pesquisa", "Operação agrícola", "Estoque", "Máquinas", "Monitoramento", "Administração"];
  const nav = h("nav", { class: "nav", "aria-label": "Menu principal" },
    h("a", { href: "#/", dataset: { r: "/" } }, "Painel"));
  order.forEach((g) => {
    if (!groups[g]) return;
    nav.append(h("div", { class: "nav-group" }, g));
    groups[g].sort((a, b) => a.nav[1] - b.nav[1]).forEach((m) =>
      nav.append(h("a", { href: `#/e/${m.key}`, dataset: { r: `/e/${m.key}` } }, m.plural)));
  });
  nav.insertBefore(h("a", { href: "#/relatorios", dataset: { r: "/relatorios" } }, "Relatórios"), nav.children[1]);

  const sidebar = h("aside", { class: "sidebar", id: "sidebar" },
    h("div", { class: "brand" }, h("span", { class: "logo" }, "🌱"), h("div", null, h("strong", null, "FAECA"), h("small", null, "Fazenda Experimental UFGD"))),
    nav,
    h("div", { class: "user-box" },
      h("div", { class: "user-name" }, state.user.nome_completo),
      h("div", { class: "muted small" }, state.user.perfil_acesso),
      h("div", { class: "user-actions" },
        h("button", { class: "link-btn", onclick: changePassword }, "Alterar senha"),
        h("button", { class: "link-btn", onclick: logout }, "Sair"))));
  const main = h("main", { id: "main", class: "main", tabindex: "-1" });
  const top = h("header", { class: "topbar" },
    h("button", { class: "icon-btn menu-btn", "aria-label": "Abrir menu", onclick: () => sidebar.classList.toggle("open") }, "☰"),
    h("strong", null, "FAECA · UFGD"));
  app.replaceChildren(h("div", { class: "shell" }, sidebar, h("div", { class: "content" }, top, main)));
  nav.addEventListener("click", () => sidebar.classList.remove("open"));
  return main;
}

function logout() { session.token = null; state.user = null; location.hash = "#/login"; route(); }

// ------------------------------------------------------------------ roteador
let booted = false;
async function boot() {
  const [me, meta] = await Promise.all([api("/auth/me"), api("/meta")]);
  state.user = me.user;
  state.meta = meta.entities;
  booted = true;
}

let routeId = 0;
async function route() {
  const my = ++routeId;
  const hash = location.hash.replace(/^#/, "") || "/";
  if (!session.token) { booted = false; if (hash !== "/login") location.hash = "#/login"; loginView(); return; }
  if (hash === "/login") { location.hash = "#/"; return; }
  try {
    if (!booted) await boot();
  } catch (e) { session.token = null; loginView(); return; }

  let main = $("#main");
  if (!main) main = layout();
  document.querySelectorAll(".nav a").forEach((a) => a.classList.toggle("active", hash === a.dataset.r));
  const parts = hash.split("/").filter(Boolean);
  const page = h("div", null);               // a página é montada fora da tela...
  try {
    if (parts.length === 0) await dashboardPage(page);
    else if (parts[0] === "e" && parts[1]) await listPage(page, parts[1]);
    else if (parts[0] === "d" && parts[1] && parts[2]) await detailPage(page, parts[1], parts.slice(2).join("/"));
    else if (parts[0] === "relatorios") await reportsPage(page);
    else page.append(h("p", { class: "empty" }, "Página não encontrada."));
  } catch (e) {
    if (e instanceof ApiError && e.status === 401) return;
    page.append(h("p", { class: "empty" }, "Erro ao carregar a página: " + e.message));
  }
  if (my !== routeId) return;                // ...e só a navegação mais recente é exibida
  main.replaceChildren(page);
  window.scrollTo(0, 0);
}

setRouter(route);
window.addEventListener("hashchange", route);
route();
