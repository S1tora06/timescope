// TimeScope Mini App: ekranlar va navigatsiya (TZ 8-bo'lim, 1-7 ekranlar).
import { API, api, date, distance, haversine, html, lang, loadLang, money, t, tg } from "./api.js";
import * as map from "./map.js";

const $ = (id) => document.getElementById(id);
const page = $("page"), sheet = $("sheet"), sheetBody = $("sheet-body");
const LANG_NAMES = { uz: "O'zbekcha", ru: "Русский", en: "English" };
const FILTERS = ["all", "monument", "cafe", "restaurant", "hotel", "artisan"];

const state = {
  me: null, items: [], routes: [], favorites: new Set(), position: null, filter: "all",
  cart: { artisan: null, products: [], qty: {} }, form: { delivery: "pickup", address: "", comment: "" },
};
let stack = [];        // [{name, params}], oxirgisi joriy ekran
let renderToken = 0;   // kech kelgan javob boshqa ekran ustiga yozilmasin
let blobs = [];        // audio va video havolalari, ekran almashganda bo'shatiladi

// --- Umumiy ---
let toastTimer;
function toast(text) {
  $("toast").textContent = text;
  $("toast").classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("toast").classList.remove("show"), 3200);
}
function errorText(e) {
  if (e.status === 401) return t("err_auth");
  if (e.code === "network") return t("err_network");
  if (e.code === "address_required") return t("address_required");
  return t("err_other");
}
const haptic = () => tg?.initData && tg.HapticFeedback.impactOccurred("light");
const hapticOk = () => tg?.initData && tg.HapticFeedback.notificationOccurred("success");
function openLink(url) { tg?.initData ? tg.openLink(url) : window.open(url, "_blank", "noopener"); }
const favKey = (kind, id) => `${["monument", "artisan"].includes(kind) ? kind : "place"}:${id}`;
const image = (url) => html`${API}${url}`;

// Telegram ichida MainButton, brauzerda sahifadagi tugma
let mainHandler = null;
function setMainButton(text, handler) {
  if (mainHandler && tg?.initData) tg.MainButton.offClick(mainHandler);
  mainHandler = handler || null;
  const native = Boolean(tg?.initData);
  $("main-btn-wrap").hidden = !handler || native;
  page.classList.toggle("with-btn", Boolean(handler) && !native);
  if (native) {
    if (handler) tg.MainButton.setParams({ text, color: "#0f7f87", text_color: "#ffffff" }).onClick(handler).show();
    else tg.MainButton.hide();
  } else if (handler) {
    $("main-btn").textContent = text;
    $("main-btn").onclick = handler;
  }
}
async function busy(action) {
  const button = $("main-btn");
  if (button.disabled) return;
  button.disabled = true;
  if (tg?.initData) tg.MainButton.showProgress(false);
  try { await action(); } catch (e) { toast(errorText(e)); } finally {
    button.disabled = false;
    if (tg?.initData) tg.MainButton.hideProgress();
  }
}

// --- Navigatsiya ---
const NAV = {
  map: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14"/>',
  routes: '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3.5 3.5 0 0 0 0-7H9a3.5 3.5 0 0 1 0-7h7"/>',
  artisans: '<path d="M9 3h6M10 3v3c-3 1.500-5 4-5 7.500C5 18 8 21 12 21s7-3 7-7.500C19 10 17 7.500 14 6V3M5.500 12h13"/>',
  cabinet: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.500-6 8-6s8 2 8 6"/>',
};
function renderNav(active) {
  $("nav").innerHTML = Object.entries(NAV).map(([name, path]) =>
    `<button type="button" data-tab="${name}" ${name === active ? 'aria-current="page"' : ""}><svg viewBox="0 0 24 24" aria-hidden="true">${path}</svg>${html`${t(`nav_${name}`)}`}</button>`).join("");
}
$("nav").addEventListener("click", (e) => {
  const tab = e.target.closest("[data-tab]");
  if (tab) { haptic(); stack = []; go(tab.dataset.tab); }
});

function go(name, params = {}) { stack.push({ name, params }); show(); }
function back() { if (stack.length > 1) { stack.pop(); show(); } }
if (tg?.initData) tg.BackButton.onClick(back);

const TAB_OF = { map: "map", place: "map", monument: "map", routes: "routes", route: "routes", artisans: "artisans", artisan: "artisans", cart: "artisans", cabinet: "cabinet", pass: "cabinet" };
async function show() {
  const { name, params } = stack[stack.length - 1];
  const token = ++renderToken;
  blobs.forEach(URL.revokeObjectURL);
  blobs = [];
  setMainButton(null);
  renderNav(TAB_OF[name]);
  if (tg?.initData) stack.length > 1 ? tg.BackButton.show() : tg.BackButton.hide();
  const onMap = ["map", "place", "route"].includes(name);
  page.hidden = onMap;
  $("chips").hidden = name === "route";
  if (!onMap) { page.scrollTop = 0; page.innerHTML = ""; }
  else { sheet.classList.remove("tall"); sheetBody.scrollTop = 0; map.refresh(); }
  try {
    await SCREENS[name](params, () => token === renderToken);
  } catch (e) {
    if (token !== renderToken) return;
    if (e.code === "pass_required") { stack.pop(); go("pass"); return; }
    if (!e.status && e.code !== "network") console.error(e);
    showError(onMap ? sheetBody : page, e, show);
  }
}
function showError(root, e, retry) {
  root.innerHTML = html`<div class="card"><h2>${t("err_title")}</h2><p class="muted">${errorText(e)}</p><br>
    <button class="btn primary" type="button" id="retry">${t("retry")}</button></div>`;
  $("retry").onclick = retry;
}
// Brauzerda Telegram orqaga tugmasi yo'q, o'zimiznikini chizamiz
const backLink = () => !tg?.initData && stack.length > 1 && html`<button class="btn" type="button" data-act="back">← ${t("back")}</button>`;

// --- Bo'laklar ---
const sampleTag = (x) => x.is_sample && html` <span class="tag">${t("sample")}</span>`;
function subtitle(x) {
  if (x.kind === "monument") return x.period;
  if (x.kind === "artisan") return x.craft;
  return html`${t(x.kind)} · ${"$".repeat(x.price_level)} · <span class="tag ${x.open_now ? "open" : ""}">${t(x.open_now ? "open" : "closed")}</span>`;
}
function thumb(x) {
  return x.kind === "monument"
    ? html`<span class="thumb" style="background-image:url('${image(x.image_url)}')"></span>`
    : html`<span class="thumb">${x.icon || map.ICONS[x.kind]}</span>`;
}
function itemRow(x) {
  return html`<button class="item" type="button" data-act="open" data-kind="${x.kind}" data-id="${x.id}">
    ${thumb(x)}<span class="grow"><span class="name">${x.name}</span>
      ${x.is_top && html` <span class="tag top">TOP</span>`}${x.is_hidden && html` <span class="tag hidden">${t("hidden_gem")}</span>`}${sampleTag(x)}
      <br><span class="muted">${subtitle(x)}</span></span>
    <span class="side">${distance(x.distance_m)}${x.rating && html`<br>★ ${x.rating.toFixed(1)}`}</span></button>`;
}
function saveButton(kind, id) {
  const saved = state.favorites.has(favKey(kind, id));
  return html`<button class="btn" type="button" data-act="fav" data-kind="${kind}" data-id="${id}" aria-pressed="${saved}">${saved ? "★" : "☆"} ${t(saved ? "saved" : "save")}</button>`;
}
const find = (kind, id) => state.items.find((x) => x.kind === kind && x.id === Number(id));
const openItem = (kind, id) => go({ monument: "monument", artisan: "artisan" }[kind] || "place", { id: Number(id) });

// --- 1-ekran: xarita ---
function visibleItems() {
  const items = state.items.filter((x) => state.filter === "all" || x.kind === state.filter);
  const near = (x) => x.distance_m ?? 0;
  return items.sort((a, b) => Boolean(b.is_top) - Boolean(a.is_top) || near(a) - near(b));
}
function renderChips() {
  const label = { all: "all", monument: "monuments" };
  $("chips").innerHTML = html`${FILTERS.map((f) => html`<button class="chip" type="button" data-filter="${f}" aria-pressed="${f === state.filter}">${t(label[f] || f)}</button>`)}`;
}
$("chips").addEventListener("click", (e) => {
  const chip = e.target.closest("[data-filter]");
  if (!chip) return;
  state.filter = chip.dataset.filter;
  stack = [];
  go("map");
  map.fit(visibleItems());
});

// --- Ekranlar ---
const SCREENS = {
  map() {
    renderChips();
    const items = visibleItems();
    map.showMarkers(items, (x) => openItem(x.kind, x.id));
    sheetBody.innerHTML = html`<div class="sheet-title"><h2>${t(state.position ? "nearby" : "places_list")}</h2>
      <span class="muted">${items.length}</span></div><div class="list">${items.map(itemRow)}</div>`;
  },

  // 2-ekran: joy kartochkasi
  async place({ id }, current) {
    renderChips();
    const data = await api.get(`/api/places/${id}`);
    if (!current()) return;
    const x = { ...find(data.type, id), ...data, distance_m: find(data.type, id)?.distance_m };
    const hours = x.open_time === "00:00" && x.close_time === "24:00" ? t("round_clock") : `${x.open_time}–${x.close_time}`;
    sheetBody.innerHTML = html`${backLink()}
      <div class="row"><span class="thumb">${map.ICONS[x.type]}</span><div class="grow"><h2>${x.name}</h2>
        <span class="muted">${t(x.type)} · ${"$".repeat(x.price_level)} · ★ ${x.rating.toFixed(1)}</span></div>
        ${x.is_top && html`<span class="tag top">TOP</span>`}<span class="tag ${x.open_now ? "open" : ""}">${t(x.open_now ? "open" : "closed")}</span></div>
      <dl class="facts"><dt>${t("hours")}</dt><dd>${hours}</dd>
        <dt>${t("address")}</dt><dd>${x.address}${x.distance_m != null && html` · ${distance(x.distance_m)}`}</dd>
        <dt>${t("phone")}</dt><dd>${x.phone}</dd></dl>
      <div class="actions"><button class="btn primary" type="button" data-act="route-to" data-lat="${x.lat}" data-lon="${x.lon}" data-place="${x.id}">${t("directions")}</button>${saveButton(x.type, x.id)}</div>
      ${x.is_sample && html`<p class="muted" style="margin-top:10px">${t("sample_note")}</p>`}`;
    map.showMarkers(visibleItems(), (i) => openItem(i.kind, i.id));
    map.focus(x);
  },

  // 3-ekran: obida sahifasi
  async monument({ id }, current) {
    const m = await api.get(`/api/monuments/${id}`);
    if (!current()) return;
    page.innerHTML = html`<img class="hero" src="${image(m.image_url)}" alt="${m.name}">
      ${backLink()}
      <div><h1>${m.name}</h1><p class="muted">${m.period}${m.is_hidden && html` · <span class="tag hidden">${t("hidden_gem")}</span>`}</p></div>
      ${m.locked
        ? html`<div class="card story">${m.short_text}</div>
          <div class="card lock"><h2>🔒 ${t("locked_title")}</h2><p>${t("locked_text")}</p>
            <button class="btn primary" type="button" data-act="pass">${t("get_pass")}</button></div>`
        : html`<div class="card" id="media"><div class="actions">
            <button class="btn primary wide" type="button" data-act="audio" data-id="${m.id}">🎧 ${t("listen")}</button>
            ${m.has_video ? html`<button class="btn wide" type="button" data-act="video" data-id="${m.id}">🎬 ${t("watch")}</button>`
              : html`<p class="muted wide">🎬 ${t("video_soon")}</p>`}</div></div>
          <div class="card story">${m.full_text}</div>`}
      <div class="actions"><button class="btn" type="button" data-act="on-map" data-kind="monument" data-id="${m.id}">${t("on_map")}</button>
        ${saveButton("monument", m.id)}
        <button class="btn wide" type="button" data-act="route-to" data-lat="${m.lat}" data-lon="${m.lon}">${t("directions")}</button></div>`;
  },

  // 4-ekran: yashirin marshrutlar
  async routes(_, current) {
    state.routes = await api.get("/api/routes");
    if (!current()) return;
    page.innerHTML = html`<div><h1>${t("routes_title")}</h1><p class="muted">${t("routes_text")}</p></div>
      ${state.routes.map((r) => html`<button class="card" type="button" data-act="route" data-id="${r.id}"><span class="row">
        <span class="thumb">${r.locked ? "🔒" : "🥾"}</span><span class="grow"><h2>${r.name}</h2>
        <span class="muted">${t("stops", { n: r.points_count })} · ${distance(r.distance_m)} · ${r.duration_min} ${t("min")}</span></span></span></button>`)}
      ${state.routes.some((r) => r.locked) && html`<div class="card lock"><h2>${t("locked_title")}</h2><p>${t("no_pass_text")}</p>
        <button class="btn primary" type="button" data-act="pass">${t("get_pass")}</button></div>`}`;
  },

  async route({ id }, current) {
    const r = await api.get(`/api/routes/${id}`);
    if (!current()) return;
    sheetBody.innerHTML = html`${backLink()}<div class="sheet-title"><h2>${r.name}</h2></div>
      <p class="muted">${distance(r.distance_m)} · ${r.duration_min} ${t("min")}. ${t("line_note")}</p>
      <div class="list">${r.points.map((p) => html`<button class="item" type="button" data-act="open" data-kind="monument" data-id="${p.monument_id}">
        <span class="pin stop">${p.seq}</span><span class="grow"><span class="name">${p.name}</span><br><span class="muted">${p.note}</span></span><span class="side">🎧</span></button>`)}</div>
      <button class="btn primary wide" type="button" data-act="walk">${t("directions")}</button>`;
    sheetBody.querySelector('[data-act="walk"]').onclick = () => {
      const at = (p) => `${p.lat},${p.lon}`, last = r.points.length - 1;
      openLink(`https://www.google.com/maps/dir/?api=1&travelmode=walking&origin=${at(r.points[0])}&destination=${at(r.points[last])}&waypoints=${encodeURIComponent(r.points.slice(1, last).map(at).join("|"))}`);
    };
    map.showRoute(r.points, (p) => openItem("monument", p.monument_id));
  },

  // 5-ekran: hunarmandlar, mahsulotlar, savat
  artisans() {
    const items = state.items.filter((x) => x.kind === "artisan").sort((a, b) => b.rating - a.rating);
    page.innerHTML = html`<div><h1>${t("artisans_title")}</h1><p class="muted">${t("artisans_text")}</p></div>
      <div class="card"><div class="list">${items.map(itemRow)}</div></div>`;
  },

  async artisan({ id }, current) {
    const a = find("artisan", id);
    const products = await api.get(`/api/artisans/${id}/products`);
    if (!current()) return;
    if (state.cart.artisan?.id !== id) state.cart = { artisan: a, products, qty: {} };  // savat bitta ustaga
    else Object.assign(state.cart, { artisan: a, products });
    page.innerHTML = html`${backLink()}<div class="row"><span class="thumb">${a.icon}</span><div class="grow"><h1>${a.name}</h1>
        <p class="muted">${a.craft} · ★ ${a.rating.toFixed(1)}${sampleTag(a)}</p></div></div>
      <div class="card"><p class="muted">${t("workshop")}</p><p>${a.address}</p><br>
        <div class="actions"><button class="btn" type="button" data-act="on-map" data-kind="artisan" data-id="${a.id}">${t("on_map")}</button>${saveButton("artisan", a.id)}</div></div>
      <div class="card"><h2>${t("products")}</h2><div class="list">${products.map((p) => html`<div class="item">
        <span class="grow"><span class="name">${p.name}</span><br><span class="muted">${p.description}</span><br><span class="price">${money(p.price_uzs)}</span></span>
        ${p.in_stock ? html`<span class="stepper" data-product="${p.id}"><button type="button" data-step="-1" aria-label="−1">−</button><b></b><button type="button" data-step="1" aria-label="+1">+</button></span>`
          : html`<span class="tag">${t("out_of_stock")}</span>`}</div>`)}</div></div>`;
    updateCart();
  },

  cart() {
    const { artisan, products, qty } = state.cart, f = state.form;
    const lines = products.filter((p) => qty[p.id]);
    if (!lines.length) { stack = []; go("artisans"); return; }
    page.innerHTML = html`${backLink()}<h1>${t("cart")}</h1>
      <div class="card"><p class="muted">${artisan.name}</p><div class="list">${lines.map((p) => html`<div class="item"><span class="grow">${p.name} × ${qty[p.id]}</span><span class="price">${money(p.price_uzs * qty[p.id])}</span></div>`)}
        <div class="item"><h2 class="grow">${t("total")}</h2><span class="price">${money(cartTotal())}</span></div></div></div>
      <form class="card" id="order-form"><div class="segment">${["pickup", "delivery"].map((d) => html`<button type="button" data-delivery="${d}">${t(d)}</button>`)}</div>
        <label class="field" id="address-field"><span>${t("delivery_address")}</span><input name="address" maxlength="300" value="${f.address}" placeholder="${t("address_ph")}"></label>
        <label class="field"><span>${t("comment")}</span><textarea name="comment" maxlength="500" placeholder="${t("comment_ph")}">${f.comment}</textarea></label></form>
      <p class="muted">${t("pay_note")}</p>`;
    const form = $("order-form");
    const sync = () => {
      form.querySelectorAll("[data-delivery]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.delivery === f.delivery));
      $("address-field").hidden = f.delivery !== "delivery";
    };
    form.onclick = (e) => { const b = e.target.closest("[data-delivery]"); if (b) { f.delivery = b.dataset.delivery; sync(); } };
    form.oninput = (e) => { f[e.target.name] = e.target.value; };
    form.onsubmit = (e) => e.preventDefault();
    sync();
    setMainButton(`${t("checkout")} · ${money(cartTotal())}`, submitOrder);
  },

  // 6-ekran: City Pass
  async pass(_, current) {
    state.me = await api.get("/api/me");
    if (!current()) return;
    const { pass, plan } = state.me, yes = "✓", no = "–";
    const rows = [["f_scan", yes, yes], ["f_text", t("four"), t("eight")], ["f_video", t("four"), t("eight")], ["f_map", yes, yes], ["f_orders", yes, yes], ["f_routes", no, yes]];
    page.innerHTML = html`${backLink()}${pass ? passTicket(pass)
      : html`<div class="ticket"><p>${t("pass_title")}</p><div class="big">$${(plan.price_cents / 100).toFixed(2)}</div><p>${t("pass_sub", { days: plan.days })}</p></div>`}
      <div class="card"><table><thead><tr><th>${t("feature")}</th><th>${t("free")}</th><th>City Pass</th></tr></thead>
        <tbody>${rows.map(([k, a, b]) => html`<tr><td>${t(k)}</td><td>${a}</td><td>${b}</td></tr>`)}</tbody></table></div>
      ${!pass && html`<p class="muted">${t("demo_note")}</p>`}`;
    if (!pass) setMainButton(t("activate"), () => busy(async () => {
      await api.post("/api/pass/activate");
      await loadData();
      hapticOk();
      toast(t("activated"));
      stack.length > 1 ? back() : show();  // foydalanuvchi qulfga duch kelgan joyiga qaytadi
    }));
  },

  // 7-ekran: kabinet
  async cabinet(_, current) {
    const [me, favorites, orders] = await Promise.all([api.get("/api/me"), api.get("/api/favorites"), api.get("/api/orders")]);
    if (!current()) return;
    state.me = me;
    state.favorites = new Set(favorites.map((f) => `${f.target_type}:${f.target_id}`));
    const empty = (key) => html`<p class="muted">${t(key)}</p>`;
    page.innerHTML = html`<h1>${me.name || t("cabinet")}</h1>
      ${me.pass ? passTicket(me.pass) : html`<button class="ticket" type="button" data-act="pass"><h2>${t("no_pass")}</h2><p>${t("no_pass_text")}</p><br><b>${t("get_pass")} →</b></button>`}
      <div class="card"><h2>${t("orders")}</h2>${orders.length ? html`<div class="list">${orders.map((o) => html`<div class="item"><span class="grow"><span class="name">${t("order_no", { id: o.id })}</span> <span class="tag ${["done", "cancelled"].includes(o.status) ? "" : "open"}">${t(`st_${o.status}`)}</span><br>
        <span class="muted">${o.artisan_name}: ${o.items.map((i) => `${i.name} × ${i.qty}`).join(", ")}</span></span><span class="price">${money(o.total_uzs)}</span></div>`)}</div>` : empty("no_orders")}</div>
      <div class="card"><h2>${t("scans")}</h2>${me.scans.length ? html`<div class="list">${me.scans.map((s) => html`<button class="item" type="button" data-act="open" data-kind="monument" data-id="${s.monument_id}">
        <span class="thumb" style="background-image:url('${image(s.image_url)}')"></span><span class="grow"><span class="name">${s.name}</span><br><span class="muted">${date(s.created_at)}</span></span></button>`)}</div>` : empty("no_scans")}</div>
      <div class="card"><h2>${t("favorites")}</h2>${favorites.length ? html`<div class="list">${favorites.map((f) => {
        const x = state.items.find((i) => favKey(i.kind, i.id) === `${f.target_type}:${f.target_id}`);
        return x && html`<div class="row"><span class="grow">${itemRow(x)}</span><button class="btn" type="button" data-act="unfav" data-kind="${x.kind}" data-id="${x.id}" aria-label="${t("remove")}">✕</button></div>`;
      })}</div>` : empty("no_favorites")}</div>
      <div class="card"><h2>${t("language")}</h2><br><div class="segment">${Object.entries(LANG_NAMES).map(([code, name]) => html`<button type="button" data-act="lang" data-lang="${code}" aria-pressed="${code === lang}">${name}</button>`)}</div></div>`;
  },
};

function passTicket(pass) {
  return html`<div class="ticket"><p>${t("pass_active")}</p><div class="big">${t("days_left", { n: pass.days_left })}</div><p>${t("until", { date: date(pass.expires_at) })}</p></div>`;
}

// --- Savat ---
const cartTotal = () => state.cart.products.reduce((sum, p) => sum + p.price_uzs * (state.cart.qty[p.id] || 0), 0);
function updateCart() {
  page.querySelectorAll("[data-product]").forEach((el) => {
    const n = state.cart.qty[el.dataset.product] || 0;
    el.querySelector("b").textContent = n;
    el.querySelector('[data-step="-1"]').disabled = n === 0;
    el.querySelector('[data-step="1"]').disabled = n >= 50;
  });
  const total = cartTotal();
  setMainButton(`${t("go_cart")} · ${money(total)}`, total ? () => go("cart") : null);
}
function submitOrder() {
  const f = state.form;
  if (f.delivery === "delivery" && !f.address.trim()) {
    toast(t("address_required"));
    page.querySelector('[name="address"]').focus();
    return;
  }
  busy(async () => {
    await api.post("/api/orders", {
      items: Object.entries(state.cart.qty).filter(([, n]) => n).map(([id, n]) => ({ product_id: Number(id), qty: n })),
      delivery: f.delivery, address: f.delivery === "delivery" ? f.address : null, comment: f.comment || null,
    });
    state.cart = { artisan: null, products: [], qty: {} };
    f.comment = "";
    hapticOk();
    toast(t("order_sent"));
    stack = [];
    go("cabinet");
  });
}

// --- Bosishlar: bitta umumiy tinglovchi ---
async function loadMedia(button, kind) {
  const label = button.textContent, token = renderToken;
  button.disabled = true;
  button.textContent = t("loading_audio");
  try {
    const url = await api.blobUrl(`/api/monuments/${button.dataset.id}/${kind}`);
    if (token !== renderToken) { URL.revokeObjectURL(url); return; }
    blobs.push(url);
    const player = document.createElement(kind);
    Object.assign(player, { controls: true, src: url, className: "wide" });
    if (kind === "video") player.playsInline = true;
    button.replaceWith(player);
    player.play().catch(() => {});  // brauzer avtomatik ijroni bloklasa, tugma baribir bor
  } catch (e) {
    button.disabled = false;
    button.textContent = label;
    toast(e.code === "audio_unavailable" ? t("err_audio") : errorText(e));
  }
}
async function setFavorite(kind, id, on) {
  const [target_type, target_id] = favKey(kind, id).split(":");
  await (on ? api.post : api.del)("/api/favorites", { target_type, target_id: Number(target_id) });
  state.favorites[on ? "add" : "delete"](`${target_type}:${target_id}`);
}
const ACTIONS = {
  back,
  open: (d) => openItem(d.kind, d.id),
  pass: () => go("pass"),
  route: (d) => (state.routes.find((r) => r.id === Number(d.id))?.locked ? go("pass") : go("route", { id: Number(d.id) })),
  audio: (_, el) => loadMedia(el, "audio"),
  video: (_, el) => loadMedia(el, "video"),
  "on-map": (d) => {
    const x = find(d.kind, d.id);
    state.filter = "all";
    stack = [];
    go("map");
    map.focus(x);
  },
  "route-to": (d) => {
    if (d.place) api.post(`/api/places/${d.place}/route-click`).catch(() => {});  // statistika, xatosi muhim emas
    openLink(`https://www.google.com/maps/dir/?api=1&travelmode=walking&destination=${d.lat},${d.lon}`);
  },
  fav: async (d, el) => {
    haptic();
    await setFavorite(d.kind, d.id, !state.favorites.has(favKey(d.kind, d.id)));
    if (el.isConnected) el.outerHTML = saveButton(d.kind, d.id);
  },
  unfav: async (d) => { await setFavorite(d.kind, d.id, false); show(); },
  lang: async (d) => {
    await api.patch("/api/me", { lang: d.lang });
    await Promise.all([loadLang(d.lang), loadData()]);
    state.cart = { artisan: null, products: [], qty: {} };  // mahsulot nomlari eski tilda qolmasin
    show();
  },
};
document.addEventListener("click", async (e) => {
  const step = e.target.closest("[data-step]");
  if (step) {
    const id = step.closest("[data-product]").dataset.product;
    state.cart.qty[id] = Math.min(50, Math.max(0, (state.cart.qty[id] || 0) + Number(step.dataset.step)));
    haptic();
    updateCart();
    return;
  }
  const el = e.target.closest("[data-act]");
  if (!el || !ACTIONS[el.dataset.act]) return;
  try { await ACTIONS[el.dataset.act](el.dataset, el); } catch (err) { toast(errorText(err)); }
});
$("sheet-handle").onclick = () => sheet.classList.toggle("tall");

// --- Lokatsiya ---
function applyDistance() {
  for (const x of state.items) x.distance_m = state.position ? haversine(state.position, x) : null;
}
function locate(manual) {
  if (!navigator.geolocation) { if (manual) toast(t("no_location")); return; }
  navigator.geolocation.getCurrentPosition(({ coords }) => {
    state.position = { lat: coords.latitude, lon: coords.longitude };
    applyDistance();
    map.setMe(state.position);
    const nearBukhara = haversine(state.position, { lat: 39.7747, lon: 64.4286 }) < 15000;
    const onMapList = stack[stack.length - 1]?.name === "map";
    if (onMapList) show();
    if (manual || (nearBukhara && onMapList)) map.focus(state.position, 16);
  }, () => { if (manual) toast(t("no_location")); }, { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 });
}
$("locate").onclick = () => locate(true);

// --- Ishga tushirish ---
async function loadData() {
  const [monuments, places, artisans, favorites] = await Promise.all([
    api.get("/api/monuments"), api.get("/api/places"), api.get("/api/artisans"), api.get("/api/favorites")]);
  state.items = [
    ...monuments.map((x) => ({ ...x, kind: "monument" })), ...places.map((x) => ({ ...x, kind: x.type })),
    ...artisans.map((x) => ({ ...x, kind: "artisan" }))];
  state.favorites = new Set(favorites.map((f) => `${f.target_type}:${f.target_id}`));
  applyDistance();
}
function applyTheme() {
  const dark = tg?.initData ? tg.colorScheme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}
async function start() {
  try {
    state.me = await api.get("/api/me");
    await Promise.all([loadLang(state.me.lang), loadData()]);
  } catch (e) {
    page.hidden = false;
    showError(page, e, start);
    return;
  }
  const query = new URLSearchParams(location.search), id = (key) => Number(query.get(key));
  const screen = query.get("screen");
  stack = [];
  go(["routes", "artisans", "cabinet", "pass"].includes(screen) ? screen : "map");
  if (screen === "routes" && id("route")) go("route", { id: id("route") });
  const target = screen === "map" && find("monument", id("monument"));
  target ? map.focus(target) : map.fit(state.items.filter((x) => x.kind === "monument"));
  locate(false);
}

applyTheme();
tg?.onEvent?.("themeChanged", applyTheme);
tg?.ready?.();
tg?.expand?.();
await loadLang("uz");
map.initMap();
start();
