// Virtual sayr: obida suratlari orasida qadam tashlash, obidalar orasida esa xarita bo'ylab yurish.
import { API, distance, html, t } from "./api.js";
import * as map from "./map.js";

const root = document.getElementById("walk");
const PHOTO_MS = 6000;
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

let stops = [], steps = [], now = 0, playing = false, timer = null, onMove = null;

// stops: /api/walk javobi. onChange(qadam) sayr holatini eslab qolish uchun chaqiriladi.
export function start(data, step, onChange) {
  stops = data;
  steps = stops.flatMap((stop, s) => [
    ...stop.photos.map((photo, p) => ({ s, photo, p })), ...(stop.leg ? [{ s, leg: stop.leg }] : [])]);
  onMove = onChange;
  playing = false;
  document.body.classList.add("walking");
  root.hidden = false;
  root.innerHTML = html`<div class="walk-view" id="walk-view"></div>
    <div class="walk-bar"><div class="walk-progress">${stops.map((x, s) => html`<button type="button" data-walk-stop="${s}" aria-label="${x.name}" title="${x.name}"><i></i></button>`)}</div></div>
    <div class="walk-panel"><div id="walk-text" aria-live="polite"></div><div id="walk-audio"></div>
      <div class="walk-buttons"><button class="btn" type="button" data-walk="prev" aria-label="${t("walk_prev")}">←</button>
        <button class="btn" type="button" data-walk="play"></button>
        <button class="btn primary grow" type="button" data-walk="next"></button></div></div>`;
  map.refresh();
  show(Math.min(Math.max(step || 0, 0), steps.length - 1), 1);
}

export function stop() {
  clearTimeout(timer);
  map.endWalk();
  document.body.classList.remove("walking");
  root.hidden = true;
  root.innerHTML = "";
}

export const firstStepOf = (data, monumentId) => {
  let n = 0;
  for (const x of data) {
    if (x.id === monumentId) return n;
    n += x.photos.length + (x.leg ? 1 : 0);
  }
  return 0;
};

function show(n, direction) {
  clearTimeout(timer);
  const stopChanged = steps[now]?.s !== steps[n].s || !root.querySelector("#walk-text").firstChild;
  now = n;
  onMove(n);
  const { s, photo, p, leg } = steps[n], place = stops[s], next = stops[s + 1], last = n === steps.length - 1;
  root.classList.toggle("on-street", Boolean(leg));
  root.querySelectorAll("[data-walk-stop]").forEach((el, i) => {
    const done = i < s ? 1 : i > s ? 0 : leg ? 1 : (p + 1) / place.photos.length;
    el.firstChild.style.width = `${done * 100}%`;
  });
  root.querySelector("#walk-text").innerHTML = leg
    ? html`<h2>🚶 ${place.name} → ${next.name}</h2><p class="muted">${distance(leg.distance_m)} · ${Math.max(1, Math.round(leg.distance_m / 75))} ${t("min")}</p>`
    : html`<h2>${s + 1}. ${place.name}</h2><p>${photo.caption}</p>
      <p class="credit">📷 <a href="${photo.source}" target="_blank" rel="noopener">${photo.author}, ${photo.license}</a></p>`;
  if (leg) root.querySelector("#walk-audio").innerHTML = "";
  else if (stopChanged || !root.querySelector("#walk-audio").firstChild) {
    root.querySelector("#walk-audio").innerHTML = html`<div class="actions">${place.locked
      ? html`<button class="btn" type="button" data-act="pass">🔒 ${t("listen_short")}</button>`
      : html`<button class="btn" type="button" data-act="audio" data-id="${place.id}">🎧 ${t("listen_short")}</button>`}
      <button class="btn" type="button" data-act="open" data-kind="monument" data-id="${place.id}">📖 ${t("read_more")}</button></div>`;
  }
  root.querySelector('[data-walk="prev"]').disabled = n === 0;
  root.querySelector('[data-walk="next"]').textContent = last ? t("walk_again")
    : leg ? t("walk_skip") : steps[n + 1].leg ? t("walk_to", { name: next.name }) : t("walk_next");
  updatePlay();
  if (leg) {
    map.walk(leg.path, calm ? 0 : Math.min(9000, 3500 + leg.distance_m * 5), () => {
      if (!calm || playing) timer = setTimeout(() => show(n + 1, 1), 500);
    });
  } else {
    map.endWalk();
    view(photo, direction);
    preload(steps[n + 1]);
    if (playing) timer = setTimeout(advance, PHOTO_MS);
  }
}

function preload(step) {
  if (step?.photo) new Image().src = API + step.photo.url;
}

// Oldinga yurganda eski surat kattalashib yo'qoladi, go'yo ichiga kirib borilgandek
function view(photo, direction) {
  const box = root.querySelector("#walk-view");
  const img = document.createElement("img");
  Object.assign(img, { alt: photo.caption, draggable: false, src: API + photo.url });
  img.className = calm ? "" : "look";
  const old = [...box.children];
  box.prepend(img);
  const swap = () => old.forEach((el) => {
    el.classList.add(direction > 0 ? "leave-forward" : "leave-back");
    setTimeout(() => el.remove(), 750);
  });
  img.decode().then(swap, swap);
}

function advance() {
  if (now < steps.length - 1) show(now + 1, 1);
  else { playing = false; updatePlay(); }
}
function updatePlay() {
  const button = root.querySelector('[data-walk="play"]');
  button.textContent = playing ? "⏸" : "▶";
  button.setAttribute("aria-label", t(playing ? "walk_pause" : "walk_play"));
  button.setAttribute("aria-pressed", playing);
}
const control = {
  next: () => show(now < steps.length - 1 ? now + 1 : 0, 1),
  prev: () => { if (now) show(steps[now - 1].leg ? now - 2 : now - 1, -1); },  // orqaga qaytganda ko'cha qayta yurilmaydi
  play: () => {
    playing = !playing;
    updatePlay();
    if (!steps[now].leg) { clearTimeout(timer); if (playing) timer = setTimeout(advance, 1500); }
  },
};
root.addEventListener("click", (e) => {
  const to = e.target.closest("[data-walk-stop]"), button = e.target.closest("[data-walk]");
  if (to) show(firstStepOf(stops, stops[Number(to.dataset.walkStop)].id), 1);
  else if (button) control[button.dataset.walk]();
});
document.addEventListener("keydown", (e) => {
  if (root.hidden || e.target.closest?.("input, textarea, audio")) return;
  if (e.key === "ArrowRight") control.next();
  if (e.key === "ArrowLeft") control.prev();
});

// Suratni barmoq yoki sichqoncha bilan surib atrofga qarash. Qisqa bosish oldinga/orqaga yuradi.
let drag = null;
root.addEventListener("pointerdown", (e) => {
  const img = e.target.closest("#walk-view img");
  if (!img) return;
  const [x, y] = getComputedStyle(img).objectPosition.split(" ").map(parseFloat);
  drag = { img, x, y, fromX: e.clientX, fromY: e.clientY, moved: false };
  root.setPointerCapture?.(e.pointerId);
});
root.addEventListener("pointermove", (e) => {
  if (!drag) return;
  const dx = e.clientX - drag.fromX, dy = e.clientY - drag.fromY;
  if (!drag.moved && Math.hypot(dx, dy) < 8) return;
  drag.moved = true;
  const { img } = drag, box = img.getBoundingClientRect();
  const scale = Math.max(box.width / img.naturalWidth, box.height / img.naturalHeight);
  const shift = (start, delta, hidden) => (hidden > 1 ? Math.min(100, Math.max(0, start - (delta / hidden) * 100)) : start);
  img.classList.remove("look");
  img.style.objectPosition = `${shift(drag.x, dx, img.naturalWidth * scale - box.width)}% ${shift(drag.y, dy, img.naturalHeight * scale - box.height)}%`;
});
root.addEventListener("pointerup", (e) => {
  if (drag && !drag.moved) e.clientX < root.clientWidth * 0.3 ? control.prev() : control.next();
  drag = null;
});
root.addEventListener("pointercancel", () => { drag = null; });
