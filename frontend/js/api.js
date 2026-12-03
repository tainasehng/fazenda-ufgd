// Cliente da API REST (token Bearer guardado em sessionStorage).
const BASE = (window.APP_CONFIG && window.APP_CONFIG.API_URL) || "";

export class ApiError extends Error {
  constructor(status, message, fields) {
    super(message);
    this.status = status;
    this.fields = fields || {};
  }
}

export const session = {
  get token() { try { return sessionStorage.getItem("token"); } catch { return null; } },
  set token(v) { try { v ? sessionStorage.setItem("token", v) : sessionStorage.removeItem("token"); } catch { /* ignore */ } },
};

let onUnauthorized = () => {};
export function setUnauthorizedHandler(fn) { onUnauthorized = fn; }

export async function api(path, { method = "GET", body, params } = {}) {
  let url = BASE + "/api" + path;
  if (params) {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => { if (v !== "" && v != null) q.set(k, v); });
    const s = q.toString();
    if (s) url += "?" + s;
  }
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (session.token) headers["Authorization"] = "Bearer " + session.token;
  let res;
  try {
    res = await fetch(url, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
  } catch {
    throw new ApiError(0, "Não foi possível conectar ao servidor.");
  }
  if (res.status === 204) return null;
  let data = null;
  try { data = await res.json(); } catch { /* corpo vazio */ }
  if (!res.ok) {
    if (res.status === 401 && path !== "/auth/login") onUnauthorized();
    throw new ApiError(res.status, (data && data.error) || "Erro na requisição.", data && data.fields);
  }
  return data;
}
