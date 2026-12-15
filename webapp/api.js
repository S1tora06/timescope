// Backend bilan aloqa, tarjimalar va umumiy yordamchilar.
export const tg = window.Telegram?.WebApp;
export const API = (window.TIMESCOPE_API || "").replace(/\/+$/, "");

// Lokal sinov: botdagi havola imzoli kalit olib keladi, u manzil satridan olib tashlanadi
const url = new URL(location.href);
let localKey = url.searchParams.get("key");
try {
  if (localKey) localStorage.setItem("timescope_key", localKey);
  else localKey = localStorage.getItem("timescope_key");
} catch { /* brauzer saqlashni taqiqlagan */ }
if (url.searchParams.has("key")) {
  url.searchParams.delete("key");
  history.replaceState(null, "", url);
}

export class ApiError extends Error {
  constructor(status, code) { super(code); this.status = status; this.code = code; }
}

async function request(method, path, body) {
  const headers = {};
  // Brauzerda (Telegram'siz) initData bo'sh: faqat lokal DEV rejimida ishlaydi
  if (tg?.initData) headers["X-Telegram-Init-Data"] = tg.initData;
  else if (localKey && !API) headers["X-Local-Key"] = localKey;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(API + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError(0, "network");
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new ApiError(response.status, data.error || "server_error");
  }
  return response;
}

export const api = {
  get: async (path) => (await request("GET", path)).json(),
  post: async (path, body) => (await request("POST", path, body)).json(),
  patch: async (path, body) => (await request("PATCH", path, body)).json(),
  del: async (path, body) => (await request("DELETE", path, body)).json(),
  // Audio va video imzoli sarlavha talab qiladi, shuning uchun <audio src> emas, blob
  blobUrl: async (path) => URL.createObjectURL(await (await request("GET", path)).blob()),
};

// --- Tarjima ---
let texts = {};
export let lang = "uz";
export async function loadLang(code) {
  texts = await (await fetch(`locales/${code}.json`)).json();
  lang = code;
  document.documentElement.lang = code;
}
export function t(key, vars = {}) {
  return (texts[key] ?? key).replace(/\{(\w+)\}/g, (_, name) => vars[name] ?? "");
}

// --- Xavfsiz HTML: html`...${qiymat}` ichidagi har bir qiymat ekranlanadi ---
class Safe { constructor(s) { this.s = s; } toString() { return this.s; } }
const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
function render(value) {
  if (value === null || value === undefined || value === false) return "";
  if (Array.isArray(value)) return value.map(render).join("");
  return value instanceof Safe ? value.s : String(value).replace(/[&<>"']/g, (c) => ESC[c]);
}
export function html(strings, ...values) {
  return new Safe(strings.reduce((out, s, i) => out + s + (i < values.length ? render(values[i]) : ""), ""));
}

// --- Formatlash ---
export const money = (n) => `${String(n).replace(/\B(?=(\d{3})+$)/g, " ")} ${t("uzs")}`;
export function distance(m) {
  if (m === null || m === undefined) return "";
  return m < 1000 ? `${Math.round(m / 10) * 10} ${t("m")}` : `${(m / 1000).toFixed(m < 10000 ? 1 : 0)} ${t("km")}`;
}
export function date(iso) {
  return new Intl.DateTimeFormat("ru-RU", {
    timeZone: "Asia/Tashkent", day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit",
  }).format(new Date(iso));
}
export function haversine(a, b) {
  const rad = Math.PI / 180;
  const x = Math.sin((b.lat - a.lat) * rad / 2) ** 2
    + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin((b.lon - a.lon) * rad / 2) ** 2;
  return 2 * 6371000 * Math.asin(Math.sqrt(x));
}
