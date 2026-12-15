// Leaflet xarita: belgilar, marshrut chizig'i va foydalanuvchi nuqtasi.
import { html } from "./api.js";

const L = window.L;
const BUKHARA = [39.7747, 64.4286]; // ma'lumot yuklanmasa ko'rinadigan markaz
export const ICONS = { monument: "🕌", cafe: "☕", restaurant: "🍽", hotel: "🛏", artisan: "🏺" };

let map, markers, routeLayer, me;

export function initMap() {
  map = L.map("map", { zoomControl: false, attributionControl: true }).setView(BUKHARA, 15);
  map.attributionControl.setPrefix(false).setPosition("topright");
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);
  markers = L.layerGroup().addTo(map);
  routeLayer = L.layerGroup().addTo(map);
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

export const refresh = () => map.invalidateSize();
