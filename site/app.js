"use strict";
const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
const units = DATA.units;
const byName = new Map(units.map((u) => [u.name, u]));
const SHORT = { "Dera Ghazi Khan": "D.G. Khan", "Mandi Bahauddin": "M.B. Din", "Toba Tek Singh": "T.T. Singh", "Rahim Yar Khan": "R.Y. Khan" };
const TESTS = { mask50: "the 50% wheat mask", mask70: "the 70% wheat mask", mask60_short: "the shorter season" };
const ORDER = { top: 3, middle: 2, bottom: 1 };
const LOW = 0.6, HIGH = 1.5; // strip scale, kg/m³
const state = { season: "2023-24", method: "group", name: "Okara", sort: "value", dir: -1 };
const now = (u) => u.seasons[state.season];
const cap = (s) => s[0].toUpperCase() + s.slice(1);

// Small DOM helper: el("p", {class: "x"}, "text", child)
function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  e.append(...kids);
  return e;
}
function svg(tag, attrs, parent) {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  parent.append(e);
  return e;
}

/* Map */
const map = $("map");
const paths = new Map(), labels = new Map();
let rings;
function buildMap() {
  map.setAttribute("viewBox", `-6 -6 ${DATA.width + 12} ${DATA.height + 12}`);
  const pat = svg("pattern", { id: "hatch", width: 13, height: 13, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, svg("defs", {}, map));
  svg("rect", { width: 3.5, height: 13, fill: "#fff" }, pat);
  for (const u of units) {
    const p = svg("path", { d: u.path }, map);
    p.dataset.name = u.name;
    paths.set(u.name, p);
    if (u.kind === "rainfed") svg("path", { d: u.path, fill: "url(#hatch)", class: "hatch" }, map);
  }
  rings = [svg("path", { class: "ring", stroke: "#0b2a4a", "stroke-width": 11 }, map), svg("path", { class: "ring", stroke: "#f3c94b", "stroke-width": 6 }, map)];
  for (const u of units) labels.set(u.name, svg("text", { x: u.label[0], y: u.label[1] + 5 }, map));

  map.addEventListener("click", (e) => { if (e.target.dataset.name) select(e.target.dataset.name); });
  const tip = $("tip");
  map.addEventListener("pointermove", (e) => {
    const u = byName.get(e.target.dataset.name);
    tip.hidden = !u || e.pointerType === "touch";
    if (tip.hidden) return;
    const s = now(u), main = state.method === "group";
    tip.textContent = `${u.name}: ${(main ? s.value : s.check).toFixed(2)} kg/m³, ${s[state.method]} third`;
    const box = map.parentElement.getBoundingClientRect();
    const x = e.clientX - box.left;
    tip.style.left = `${Math.max(0, Math.min(x + 14, box.width - tip.offsetWidth))}px`;
    tip.style.top = `${e.clientY - box.top + 18}px`;
  });
  map.addEventListener("pointerleave", () => { tip.hidden = true; });
}
function drawMap() {
  const main = state.method === "group";
  for (const u of units) {
    paths.get(u.name).setAttribute("class", `d ${now(u)[state.method]}`);
    labels.get(u.name).textContent = (SHORT[u.name] || u.name) + (main && now(u).changedBy.length ? "*" : "");
  }
  const d = byName.get(state.name).path;
  rings.forEach((r) => r.setAttribute("d", d));
  $("star-key").hidden = !main;
}

/* Detail panel */
function drawDetail() {
  const u = byName.get(state.name), s = now(u);
  const peers = units.filter((x) => x.kind === u.kind);
  const other = Object.keys(u.seasons).find((k) => k !== state.season);
  const at = (v) => `${(100 * (v - LOW)) / (HIGH - LOW)}%`;
  const place = (cls, v) => { const i = el("i", { class: cls }); i.style.left = at(v); return i; };

  const strip = el("div", { class: "strip", "aria-hidden": "true" }, ...peers.map((p) => place("", now(p).value)));
  const range = place("range", s.min);
  range.style.width = `calc(${at(s.max)} - ${at(s.min)})`;
  strip.append(range, place("dot", s.value));

  const facts = [
    ["Wheat yield", `${s.yield.toLocaleString("en")} kg/ha`],
    ["Water consumed", `${s.consumed} mm`],
  ];
  if ("applied" in s) facts.push(["Irrigation applied", `${s.applied} mm${s.appliedUnclear ? " (unclear)" : ""}`]);
  facts.push(["Stress-test range", `${s.min.toFixed(2)} to ${s.max.toFixed(2)} kg/m³`]);
  facts.push(["Cross-check", `${s.check.toFixed(2)} kg/m³, ${s.checkGroup} third`]);
  facts.push([`Main result in ${other}`, `${u.seasons[other].value.toFixed(2)} kg/m³, ${u.seasons[other].group} third`]);

  const warn = [];
  if (s.changedBy.length) warn.push(`Uncertain: its group changes with ${s.changedBy.map((t) => TESTS[t]).join(" and ")}.`);
  if (s.group !== s.checkGroup) warn.push("The two methods put this district in different thirds.");
  if (s.mask < 40) warn.push(`The wheat map covers only ${s.mask}% of this district’s official wheat area, so its water figure is weaker.`);
  if (s.appliedUnclear) warn.push("The irrigation entry is unclear in the source document.");

  $("detail").replaceChildren(
    el("p", { class: "answer" }, `${s.value.toFixed(2)} kg of wheat per cubic metre of water consumed`),
    el("p", { class: "group" }, el("i", { class: `chip ${s.group}` }), `${cap(s.group)} third of ${peers.length} ${u.kind} districts in ${state.season}`),
    strip,
    el("div", { class: "scale", "aria-hidden": "true" }, el("span", {}, `${LOW}`), el("span", {}, `${HIGH} kg/m³`)),
    el("p", { class: "key" }, `Dot: ${u.name}. Bar: its stress-test range. Ticks: all ${u.kind} districts.`),
    el("dl", {}, ...facts.map(([k, v]) => el("div", {}, el("dt", {}, k), el("dd", {}, v)))),
    ...warn.map((w) => el("p", { class: "warn" }, w)),
  );
  $("district").value = state.name;
}

/* Table */
const COLS = [
  { key: "name", label: "District", left: true, get: (u) => u.name },
  { key: "value", label: "Wheat per m³ of water (kg)", get: (u) => now(u).value, show: (u) => now(u).value.toFixed(2) },
  { key: "group", label: "Third", left: true, get: (u) => ORDER[now(u).group], show: (u) => cap(now(u).group) + (now(u).changedBy.length ? "*" : "") },
  { key: "kind", label: "Type", left: true, get: (u) => u.kind, show: (u) => cap(u.kind) },
  { key: "yield", label: "Yield (kg/ha)", get: (u) => now(u).yield, show: (u) => now(u).yield.toLocaleString("en") },
  { key: "consumed", label: "Water consumed (mm)", get: (u) => now(u).consumed },
  { key: "applied", label: "Irrigation applied (mm)", get: (u) => now(u).applied, show: (u) => now(u).applied + (now(u).appliedUnclear ? "†" : ""), only: "2023-24" },
  { key: "check", label: "Cross-check (kg)", get: (u) => now(u).check, show: (u) => now(u).check.toFixed(2) },
  { key: "checkGroup", label: "Cross-check third", left: true, get: (u) => ORDER[now(u).checkGroup], show: (u) => cap(now(u).checkGroup) },
];
function drawTable() {
  const cols = COLS.filter((c) => !c.only || c.only === state.season);
  if (!cols.some((c) => c.key === state.sort)) Object.assign(state, { sort: "value", dir: -1 });
  const by = cols.find((c) => c.key === state.sort);
  const cmp = (a, b) => (typeof a === "string" ? a.localeCompare(b) : a - b);
  const rows = [...units].sort((a, b) => state.dir * cmp(by.get(a), by.get(b)) || now(b).value - now(a).value);
  $("head").replaceChildren(...cols.map((c) => {
    const th = el("th", { scope: "col", class: c.left ? "l" : "" }, el("button", { type: "button", "data-sort": c.key }, c.label));
    if (c.key === state.sort) th.setAttribute("aria-sort", state.dir > 0 ? "ascending" : "descending");
    return th;
  }));
  $("rows").replaceChildren(...rows.map((u) => el("tr", u.name === state.name ? { class: "on" } : {}, ...cols.map((c, i) => (i === 0
    ? el("th", { scope: "row" }, el("button", { type: "button", "data-name": u.name }, u.name))
    : el("td", { class: c.left ? "l" : "" }, String((c.show || c.get)(u))))))));
  $("table-title").textContent = `All districts, ${state.season}`;
  $("applied-note").textContent = state.season === "2023-24" ? "† Unclear in the source document." : "Irrigation figures are available for 2023-24 only.";
}

function select(name) {
  state.name = name;
  drawMap();
  drawDetail();
  document.querySelectorAll("#rows tr").forEach((tr) => tr.classList.toggle("on", tr.querySelector("button").dataset.name === name));
}

buildMap();
$("district").append(...units.map((u) => el("option", { value: u.name }, u.name)));
$("district").addEventListener("change", (e) => select(e.target.value));
$("controls").addEventListener("change", (e) => {
  state[e.target.name] = e.target.value;
  drawMap();
  if (e.target.name === "season") { drawDetail(); drawTable(); }
});
$("head").addEventListener("click", (e) => {
  const key = e.target.dataset.sort;
  if (!key) return;
  const col = COLS.find((c) => c.key === key);
  state.dir = key === state.sort ? -state.dir : typeof col.get(units[0]) === "string" ? 1 : -1;
  state.sort = key;
  drawTable();
  document.querySelector(`[data-sort="${key}"]`).focus();
});
$("rows").addEventListener("click", (e) => {
  if (!e.target.dataset.name) return;
  select(e.target.dataset.name);
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  (innerWidth > 860 ? $("controls") : document.querySelector(".panel")).scrollIntoView({ behavior: calm ? "auto" : "smooth" });
});
// Browsers can restore an earlier radio choice on reload
const picked = new FormData($("controls"));
state.season = picked.get("season");
state.method = picked.get("method");
drawMap();
drawDetail();
drawTable();
