// Leaflet xarita: belgilar, marshrut chizig'i va foydalanuvchi nuqtasi.
import { html } from "./api.js";

const L = window.L;
const UZBEKISTAN = [40.2, 63.9]; // ma'lumot kelguncha ko'rinadigan joy
export const ICONS = { monument: "🕌", cafe: "☕", restaurant: "🍽", hotel: "🛏", artisan: "🏺" };

const VECTOR_STYLE = "https://tiles.openfreemap.org/styles/liberty"; // OSM ma'lumoti, yozuvlari alohida qatlam

let map, markers, routeLayer, me, raster, vector, walker, frame;

export function initMap() {
  map = L.map("map", { zoomControl: false, attributionControl: true }).setView(UZBEKISTAN, 6);
  map.attributionControl.setPrefix(false).setPosition("topright");
  raster = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);
  markers = L.layerGroup().addTo(map);
  routeLayer = L.layerGroup().addTo(map);
}

// --- Xarita yozuvlari tilda ---
// Oddiy OSM rasmlarida yozuv tarjima qilinmaydi. Shuning uchun vektor xarita ustiga yuklanadi;
// u ochilmasa (WebGL yo'q, server javob bermadi) oddiy xarita qolaveradi.
const label = (lang) => ["coalesce", ["get", `name:${lang}`], ...(lang === "ru" ? [] : [["get", "name:latin"]]), ["get", "name"]];
const hasName = (layer) => JSON.stringify(layer.layout?.["text-field"] ?? "").includes("name");
const script = (src) => new Promise((resolve, reject) => {
  document.head.append(Object.assign(document.createElement("script"), { src, onload: resolve, onerror: reject }));
});
let wanted = "uz", loading = null;

export function setLang(lang) {
  wanted = lang;
  if (vector) relabel();
  else loading ??= loadVector().catch((e) => console.info("Vektor xarita ochilmadi:", e?.message || e));
}
function relabel() {
  const gl = vector.getMaplibreMap();
  for (const layer of gl.getStyle().layers) if (hasName(layer)) gl.setLayoutProperty(layer.id, "text-field", label(wanted));
}
async function loadVector() {
  const response = await fetch(VECTOR_STYLE);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const style = await response.json();
  document.head.append(Object.assign(document.createElement("link"), { rel: "stylesheet", href: "vendor/maplibre-gl.css" }));
  await script("vendor/maplibre-gl.js");
  await script("vendor/leaflet-maplibre-gl.js");
  for (const layer of style.layers) if (hasName(layer)) layer.layout["text-field"] = label(wanted);
  const layer = L.maplibreGL({ style, attributionControl: false }).addTo(map);
  layer.getMaplibreMap().once("load", () => {
    vector = layer;
    relabel();  // yuklanayotganda til almashgan bo'lishi mumkin
    map.removeLayer(raster);
    map.attributionControl.addAttribution('<a href="https://openfreemap.org">OpenFreeMap</a> © <a href="https://www.openmaptiles.org/">OpenMapTiles</a> © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>');
    document.getElementById("map").dataset.labels = "translated";
  });
}

function pin(className, label) {
  return L.divIcon({ className: "", html: String(html`<span class="pin ${className}">${label}</span>`),
    iconSize: [38, 38], iconAnchor: [19, 19] });
}

// Pastki varaq xaritaning bir qismini yopadi, markazlashda shu hisobga olinadi
const sheetHeight = () => document.getElementById("sheet").offsetHeight;

export function showMarkers(items, onClick) {
  routeLayer.clearLayers();
  markers.clearLayers();
  for (const item of items) {
    L.marker([item.lat, item.lon], {
      icon: pin(`${item.kind}${item.is_top ? " top" : ""}`, item.icon || ICONS[item.kind]),
      title: item.name, alt: item.name, zIndexOffset: item.is_top ? 500 : item.kind === "monument" ? 300 : 0,
    }).on("click", () => onClick(item)).addTo(markers);
  }
}

export function showRoute(points, onClick) {
  markers.clearLayers();
  routeLayer.clearLayers();
  const line = points.map((p) => [p.lat, p.lon]);
  L.polyline(line, { color: "#0f7f87", weight: 4, dashArray: "2 9", lineCap: "round" }).addTo(routeLayer);
  points.forEach((p) => L.marker([p.lat, p.lon], { icon: pin("stop", p.seq), title: p.name, alt: p.name })
    .on("click", () => onClick(p)).addTo(routeLayer));
  fit(points);
}

export function fit(points) {
  if (!points.length) return;
  map.invalidateSize();
  map.fitBounds(points.map((p) => [p.lat, p.lon]),
    { paddingTopLeft: [30, 80], paddingBottomRight: [30, sheetHeight() + 20], maxZoom: 16 });
}

export function focus(point, zoom = 17) {
  map.invalidateSize();
  const target = map.project([point.lat, point.lon], zoom).add([0, sheetHeight() / 2 - 20]);
  map.setView(map.unproject(target, zoom), zoom);
}

export function setMe(position) {
  if (me) me.setLatLng([position.lat, position.lon]);
  else {
    me = L.marker([position.lat, position.lon], { interactive: false, zIndexOffset: 1000,
      icon: L.divIcon({ className: "", html: '<span class="me"></span>', iconSize: [18, 18], iconAnchor: [9, 9] }) }).addTo(map);
  }
}

// --- Virtual sayr: odamcha ko'cha chizig'i bo'ylab yuradi ---
export function walk(path, duration, done) {
  endWalk();
  markers.clearLayers();
  routeLayer.clearLayers();
  map.invalidateSize();
  const points = path.map(([lat, lon]) => L.latLng(lat, lon));
  L.polyline(points, { color: "#0f7f87", weight: 5, opacity: 0.35 }).addTo(routeLayer);
  const trail = L.polyline([points[0]], { color: "#0f7f87", weight: 6 }).addTo(routeLayer);
  for (const p of [points[0], points[points.length - 1]]) L.marker(p, { icon: pin("monument", ICONS.monument), interactive: false }).addTo(routeLayer);
  walker = L.marker(points[0], { zIndexOffset: 2000, interactive: false,
    icon: L.divIcon({ className: "", html: '<span class="walker">🚶</span>', iconSize: [44, 44], iconAnchor: [22, 38] }) }).addTo(map);
  const panel = document.querySelector(".walk-panel")?.offsetHeight || 0;
  map.fitBounds(L.latLngBounds(points), { paddingTopLeft: [40, 80], paddingBottomRight: [40, panel + 50], maxZoom: 18, animate: false });

  const length = [0];
  points.slice(1).forEach((p, i) => length.push(length[i] + points[i].distanceTo(p)));
  const total = length[length.length - 1];
  let began = null;
  const step = (time) => {
    began ??= time;
    const at = total * Math.min(1, duration ? (time - began) / duration : 1);
    let i = 1;
    while (i < length.length - 1 && length[i] < at) i++;
    const part = (at - length[i - 1]) / (length[i] - length[i - 1] || 1), a = points[i - 1], b = points[i];
    const here = L.latLng(a.lat + (b.lat - a.lat) * part, a.lng + (b.lng - a.lng) * part);
    walker.setLatLng(here);
    trail.setLatLngs([...points.slice(0, i), here]);
    if (at < total) frame = requestAnimationFrame(step);
    else done();
  };
  frame = requestAnimationFrame(step);
}
export function endWalk() {
  cancelAnimationFrame(frame);
  walker?.remove();
  walker = null;
}

export const refresh = () => map.invalidateSize();
