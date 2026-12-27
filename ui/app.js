"use strict";
const TOKEN = new URLSearchParams(location.search).get("token") || "";
const $ = (s) => document.querySelector(s);
const state = {
  view: "floating", layout: "circle", sort: "date",
  path: "", parent: "", entries: [], summary: null, selected: null,
  panel2Path: "", panel2Provider: "local", provider: "local",
  drives: [], favorites: [], settings: {}, connections: null,
  dirSizes: {}, filter: "", typeFilter: "", rotation: 0, selectedSet: new Set(), lastIndex: -1, jobs: [],
};
const LIMIT = 40;

async function api(path, options = {}) {
  const res = await fetch(path, {
    ...options,
    headers: { "X-Token": TOKEN, "Content-Type": "application/json" },
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || res.status);
  return data;
}
const thumbUrl = (p) => `/api/thumb?token=${TOKEN}&provider=${encodeURIComponent(state.provider)}&path=${encodeURIComponent(p)}`;
const esc = (s) => String(s ?? "").replace(/[&<>"]/g,
  (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function fmtSize(n) {
  if (n == null) return "liczę…";
  const u = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return `${i ? n.toFixed(n < 10 ? 1 : 0).replace(".", ",") : n} ${u[i]}`;
}
const fmtDate = (t) => t ? new Date(t * 1000).toLocaleDateString("pl-PL") : "";
const fmtDateTime = (t) => t
  ? new Date(t * 1000).toLocaleString("pl-PL") : "—";
const fileUrl = (e) => `/api/file?token=${TOKEN}&provider=${
  encodeURIComponent(state.provider)}&path=${encodeURIComponent(e.path)}`;
function propsHtml(e) {
  const rows = [
    ["Rozmiar", e.is_dir ? fmtSize(sizeOf(e)) : fmtSize(e.size)],
    ["Rozszerzenie", e.is_dir ? "katalog" : (e.ext || "brak")],
    ["Typ", e.mime || e.preview_hint || "plik"],
    ["Utworzony", fmtDateTime(e.created || e.mtime)],
    ["Zmieniony", fmtDateTime(e.mtime)],
    ["Ścieżka", `${state.provider}: ${e.path}`],
  ];
  if (e.snippet && !e.snippet.startsWith("http"))
    rows.push(["Opis", e.snippet]);
  return rows.map(([k, v]) =>
    `<span class="hrow">${k}: <b>${esc(v)}</b></span>`).join("");
}
const baseName = (p) => p.replace(/[\\/]+$/, "").split(/[\\/]/).pop() || p;

function toast(msg) {
  const el = $("#toast");
  el.textContent = msg; el.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => el.hidden = true, 3200);
}

/* ---------- tło: mozaika kwadratów ---------- */
function mosaic() { /* białe tło bez kropek — życzenie użytkownika */ }
addEventListener("resize", () => { mosaic(); render(); });

/* ---------- ruch jak w wodzie + obrót kółkiem myszy ---------- */
const water = { x: -9999, y: -9999, t: 0 };
addEventListener("mousemove", (ev) => { water.x = ev.clientX; water.y = ev.clientY; });
function waterLoop(now) {
  water.t = now / 1000;
  document.querySelectorAll(".node, .tile").forEach((el, i) => {
    const r = el.getBoundingClientRect();
    const dx = r.left + r.width / 2 - water.x;
    const dy = r.top + r.height / 2 - water.y;
    const dist = Math.hypot(dx, dy) || 1;
    const push = Math.max(0, 1 - dist / 340) * 14;   // fala od kursora
    let hx = 0, hy = 0;
    const hov = document.querySelector(".node:hover");
    if (hov && hov !== el) {
      const hr = hov.getBoundingClientRect();
      const hdx = r.left + r.width / 2 - (hr.left + hr.width / 2);
      const hdy = r.top + r.height / 2 - (hr.top + hr.height / 2);
      const hd = Math.hypot(hdx, hdy) || 1;
      const hp = Math.max(0, 1 - hd / 460) * 34;  // odsuwanie od powiekszonego
      hx = (hdx / hd) * hp; hy = (hdy / hd) * hp;
    }
    const bobX = Math.sin(water.t * 0.9 + i * 1.7) * 3;
    const bobY = Math.cos(water.t * 0.7 + i * 2.3) * 3;
    const tx = bobX + (dx / dist) * push + hx;
    const ty = bobY + (dy / dist) * push + hy;
    const cx = parseFloat(el.dataset.wx || 0), cy = parseFloat(el.dataset.wy || 0);
    const nx = cx + (tx - cx) * 0.08, ny = cy + (ty - cy) * 0.08;
    el.dataset.wx = nx; el.dataset.wy = ny;
    el.style.setProperty("--wx", nx.toFixed(1) + "px");
    el.style.setProperty("--wy", ny.toFixed(1) + "px");
  });
  requestAnimationFrame(waterLoop);
}
requestAnimationFrame(waterLoop);
addEventListener("wheel", (ev) => {
  if (!$("#viewer").hidden || !$("#modal").hidden) return;
  if (ev.target.closest("#grid, #queue, .modal-box")) return;
  ev.preventDefault();
  state.rotation += (ev.deltaY > 0 ? 1 : -1) * 0.12;
  render();
}, { passive: false });

/* ---------- dane ---------- */
async function load(path, providerName = state.provider) {
  try {
    const data = await api(`/api/list?provider=${encodeURIComponent(providerName)}&path=${encodeURIComponent(path || "")}`);
    state.provider = providerName;
    state.path = data.path; state.parent = data.parent;
    state.selectedSet.clear(); state.lastIndex = -1;
    state.entries = data.entries; state.summary = data.summary;
    state.selected = state.entries.find((e) => !e.is_dir) || state.entries[0] || null;
    api("/api/settings", { method: "POST",
      body: JSON.stringify({ last_path: state.path }) }).catch(() => {});
    render();
    pollDirSizes();
  } catch (err) { toast("Błąd: " + err.message); }
}

function visibleEntries() {
  let list = state.entries.filter((e) =>
    e.name.toLowerCase().includes(state.filter.toLowerCase()) &&
    (!state.typeFilter || e.preview_hint === state.typeFilter));
  const by = {
    date: (a, b) => b.mtime - a.mtime,
    size: (a, b) => (sizeOf(b) || 0) - (sizeOf(a) || 0),
    name: (a, b) => a.name.localeCompare(b.name, "pl"),
    type: (a, b) => (a.ext || "").localeCompare(b.ext || "") ||
                    a.name.localeCompare(b.name, "pl"),
  }[state.sort];
  return list.sort((a, b) => (b.is_dir - a.is_dir) || by(a, b));
}
function sizeOf(e) {
  if (!e.is_dir) return e.size;
  const d = state.dirSizes[e.path];
  return d && d.ready ? d.size : null;
}
async function pollDirSizes() {
  for (const e of state.entries.filter((x) => x.is_dir)) {
    if (state.dirSizes[e.path]?.ready) continue;
    try {
      const d = await api(`/api/dirsize?provider=${encodeURIComponent(state.provider)}&path=${encodeURIComponent(e.path)}`);
      state.dirSizes[e.path] = d;
      if (!d.ready) setTimeout(pollDirSizes, 900);
      else render();
    } catch { /* katalog niedostępny — zostaje „liczę…” */ }
  }
}

/* ---------- paski nawigacji ---------- */
function renderBars() {
  $("#drives").innerHTML = state.drives.map((d) =>
    `<button class="${state.path.startsWith(d) ? "active" : ""}"
       data-drive="${esc(d)}">${esc(d.replace(/[\\/]$/, "") || "/")}</button>`).join("");
  document.querySelectorAll("[data-drive]").forEach((b) =>
    b.onclick = () => load(b.dataset.drive));

  if (state.provider !== "local") {
    $("#breadcrumbs").innerHTML =
      `<button class="active">${esc(state.provider)}: ${esc(state.path)}</button>` +
      (state.parent && state.parent !== state.path
        ? `<span class="sep">›</span><button data-crumb="${esc(state.parent)}">wyżej</button>` : "");
    document.querySelectorAll("[data-crumb]").forEach((b) =>
      b.onclick = () => load(b.dataset.crumb));
  } else {
  const parts = state.path.split(/[\\/]/).filter(Boolean);
  const root = state.path.startsWith("/") ? "/" :
    (state.path.match(/^[A-Za-z]:/) || [""])[0] + "\\";
  let acc = root;
  const crumbs = [`<button data-crumb="${esc(root)}">${esc(root)}</button>`];
  for (const part of parts.slice(root === "/" ? 0 : 1)) {
    acc = acc.replace(/[\\/]$/, "") + (root === "/" ? "/" : "\\") + part;
    crumbs.push(`<span class="sep">›</span>
      <button data-crumb="${esc(acc)}"
        class="${acc === state.path ? "active" : ""}">${esc(part)}</button>`);
  }
  $("#breadcrumbs").innerHTML = crumbs.join("");
  document.querySelectorAll("[data-crumb]").forEach((b) =>
    b.onclick = () => load(b.dataset.crumb));
  }

  $("#favorites").innerHTML = state.favorites.map((f) =>
    `<button data-fav="${esc(f.path)}" data-provider="${esc(f.provider || "local")}"
       title="${esc(f.provider || "local")}: ${esc(f.path)}"
       class="${f.path === state.path ? "active" : ""}">${esc(f.name)}</button>`).join("");
  document.querySelectorAll("[data-fav]").forEach((b, index) => {
    b.draggable = true;
    b.title += " · prawy klik: usuń · przeciągnij: kolejność";
    b.onclick = () => load(b.dataset.fav, b.dataset.provider);
    b.oncontextmenu = async (ev) => {
      ev.preventDefault();
      const d = await api("/api/favorite", { method: "POST",
        body: JSON.stringify({ path: b.dataset.fav,
          provider: b.dataset.provider, action: "remove" }) });
      state.favorites = d.favorites; renderBars();
      toast("Usunięto z ulubionych");
    };
    b.ondragstart = (ev) =>
      ev.dataTransfer.setData("text/fav-index", String(index));
    b.ondragover = (ev) => ev.preventDefault();
    b.ondrop = async (ev) => {
      ev.preventDefault();
      const from = Number(ev.dataTransfer.getData("text/fav-index"));
      if (Number.isNaN(from) || from === index) return;
      const favs = [...state.favorites];
      const [moved] = favs.splice(from, 1);
      favs.splice(index, 0, moved);
      state.favorites = favs;
      await api("/api/favorite", { method: "POST",
        body: JSON.stringify({ path: "", action: "reorder",
          favorites: favs }) });
      renderBars();
    };
  });
  $("#panel2-path").textContent = state.panel2Path
    ? `${state.panel2Provider === "local" ? "" : state.panel2Provider + ": "}${state.panel2Path}`
    : "— (ustaw: klik z Ctrl)";
}

/* ---------- widok tarczy ---------- */
function renderDial() {
  const dirs = visibleEntries().filter((e) => e.is_dir).slice(0, 10);
  const files = visibleEntries().filter((e) => !e.is_dir);
  const cx = 340, cy = 320, r = 215;
  let hubs = "", bars = "", dots = "";
  dirs.forEach((d, i) => {
    const a = -Math.PI / 2 + state.rotation + (i / Math.max(dirs.length, 1)) * Math.PI * 2;
    const x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
    const initials = d.name.split(/[-_ ]/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();
    const side = Math.cos(a) >= 0 ? 1 : -1;
    hubs += `<g class="hub" data-path="${esc(d.path)}" style="cursor:pointer">
      <circle cx="${x}" cy="${y}" r="24" fill="#1c1b15"/>
      <text x="${x}" y="${y + 5}" text-anchor="middle" font-size="14"
        font-weight="bold" fill="#ffffff">${esc(initials)}</text>
      <text x="${x + side * 34}" y="${y - 2}" font-size="14" fill="#1c1b15"
        text-anchor="${side > 0 ? "start" : "end"}">${esc(d.name)}</text>
      <text x="${x + side * 34}" y="${y + 15}" font-size="11" fill="#6b675a"
        text-anchor="${side > 0 ? "start" : "end"}">${fmtSize(sizeOf(d))}${
          state.dirSizes[d.path]?.ready ? ` · ${state.dirSizes[d.path].count} el.` : ""}</text>
      <circle cx="${x}" cy="${y}" r="3.5" fill="#e86a33"/></g>`;
    for (let k = 0; k < 14; k++) {
      const ba = a - 0.16 + k * 0.023, h = 14 + ((i * 37 + k * 53) % 46);
      const x1 = cx + Math.cos(ba) * (r + 34), y1 = cy + Math.sin(ba) * (r + 34);
      const x2 = cx + Math.cos(ba) * (r + 34 + h), y2 = cy + Math.sin(ba) * (r + 34 + h);
      bars += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"
        stroke="#6b675a" stroke-width="2" opacity=".65"/>`;
    }
  });
  let seed = 7;
  const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const colors = ["#e86a33", "#7fae5a", "#c9b458", "#6a8caf", "#b4586a", "#6b675a"];
  for (let i = 0; i < Math.min(files.length * 6, 420); i++) {
    const a = rnd() * Math.PI * 2, rr = 78 + rnd() * (r - 92);
    dots += `<circle cx="${cx + Math.cos(a) * rr}" cy="${cy + Math.sin(a) * rr}"
      r="${1.6 + rnd() * 2.2}" fill="${colors[i % colors.length]}" opacity=".8"/>`;
  }
  let ticks = "";
  for (let i = 0; i < 72; i++) {
    const a = (i / 72) * Math.PI * 2;
    ticks += `<line x1="${cx + Math.cos(a) * (r - 8)}" y1="${cy + Math.sin(a) * (r - 8)}"
      x2="${cx + Math.cos(a) * r}" y2="${cy + Math.sin(a) * r}"
      stroke="#b9b6a8" stroke-width="1"/>`;
  }
  $("#dial-wrap").innerHTML = `<svg viewBox="0 0 680 640" preserveAspectRatio="xMidYMid meet">
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="#b9b6a8"/>
    ${ticks}${bars}${dots}
    <circle cx="${cx}" cy="${cy}" r="72" fill="#ffffff" stroke="#c9c7bc"/>
    <text x="${cx}" y="${cy - 4}" text-anchor="middle" font-size="26"
      font-weight="bold" fill="#1c1b15">${state.summary?.files ?? 0} plików</text>
    <text x="${cx}" y="${cy + 20}" text-anchor="middle" font-size="12"
      fill="#6b675a">${esc(state.path)}</text>${hubs}</svg>`;
  document.querySelectorAll(".hub").forEach((h) => {
    const entry = dirs.find((d) => d.path === h.dataset.path);
    h.onclick = () => load(h.dataset.path);
    h.onmouseenter = (ev) => entry && showHover(entry, ev);
    h.onmousemove = moveHover;
    h.onmouseleave = hideHover;
  });

  $("#grid").innerHTML = visibleEntries().slice(0, 120).map((e) => `
    <button class="tile ${state.selectedSet.has(e.path) ? "sel" : ""}" draggable="true"
      data-path="${esc(e.path)}">
      <img loading="lazy" src="${thumbUrl(e.path)}" alt="">
      <span class="name">${esc(e.name)}</span>
      <span class="meta">${fmtSize(sizeOf(e))} · ${e.is_dir ? "katalog" : esc(e.ext.slice(1) || "plik")}</span>
    </button>`).join("");
  bindTiles("#grid .tile");
  renderPreview();
  const s = state.summary || {};
  $("#summary").textContent =
    `${s.dirs ?? 0} folderów · ${s.files ?? 0} plików · ${s.images ?? 0} obrazów · razem ${fmtSize(s.size ?? 0)}`;
}

function renderPreview() {
  const e = state.selected;
  $("#preview").innerHTML = e ? `
    <img src="${thumbUrl(e.path)}" alt="">
    <div><div class="pname">${esc(e.name)}</div>
    <div class="pmeta">${esc(e.path)}
${e.is_dir ? "katalog" : esc(e.mime || e.ext)} · ${fmtSize(sizeOf(e))} · ${fmtDate(e.mtime)}${e.snippet ? "\n" + esc(e.snippet) : ""}</div></div>
    <div class="pactions">
      <button id="pv-open">Otwórz</button>
      <button id="pv-folder">Pokaż folder</button>
    </div>` : "<span class='pmeta'>Nic nie wybrano</span>";
  if (e) {
    $("#pv-open").onclick = () => openEntry(e);
    $("#pv-folder").onclick = () => load(e.is_dir ? e.path : state.path);
  }
}

/* ---------- widok pływających plików ---------- */
function nodeHtml(e, x, y, i) {
  const show = state.settings;
  const meta = [show.show_size !== false ? fmtSize(sizeOf(e)) : "",
                show.show_date !== false ? fmtDate(e.mtime) : ""]
               .filter(Boolean).join(" · ");
  return `<button class="node ${x < 50 ? "left" : ""} ${
      state.selectedSet.has(e.path) ? "sel" : ""} ${
      show.float_motion === false ? "no-motion" : ""}"
    data-path="${esc(e.path)}" draggable="true"
    style="left:${x}%;top:${y}%;${show.float_motion ? `animation:floaty 7s ease-in-out ${(i % 7) * 0.7}s infinite alternate` : ""}">
    <img loading="lazy" src="${thumbUrl(e.path)}" alt="">
    <span><span class="nmeta">${esc(meta)}</span><br>
    <span class="nname">${esc(e.name)}</span><br>
    ${show.show_snippet !== false && e.snippet
      ? `<span class="nsnip">${esc(e.snippet)}</span>` : ""}</span></button>`;
}

function renderFloating() {
  const all = visibleEntries();
  const list = all.slice(0, LIMIT);
  const s = state.summary || {};
  $("#float-head").innerHTML = "";
  const stage = $("#floating-view");
  const W = stage.clientWidth || innerWidth, H = stage.clientHeight || 600;
  const cx = W / 2, cy = H / 2;
  const pts = list.map((e, i) => {
    if (state.layout === "circle") {
      const a = -Math.PI / 2 + state.rotation +
        (i / Math.max(list.length, 1)) * Math.PI * 2;
      return { e, x: cx + Math.cos(a) * W * 0.37, y: cy + Math.sin(a) * H * 0.35 };
    }
    const col = i % 2 === 0 ? W * 0.24 : W * 0.76;
    const row = Math.floor(i / 2), rows = Math.ceil(list.length / 2);
    return { e, x: col, y: H * (rows <= 1 ? 0.5 : 0.14 + row * (0.72 / (rows - 1))) };
  });
  // rozpychanie: pliki nie moga na siebie nachodzic ani na srodek
  const RX = 128, RY = 68;
  for (let iter = 0; iter < 90; iter++) {
    for (let i = 0; i < pts.length; i++) {
      for (let j = i + 1; j < pts.length; j++) {
        const a = pts[i], b = pts[j];
        let dx = b.x - a.x, dy = b.y - a.y;
        const d = Math.hypot(dx / RX, dy / RY);
        if (d < 1) {
          if (d < 0.001) { dx = (i - j) || 1; dy = 1; }
          const push = (1 - Math.max(d, 0.05)) * 0.55;
          const ux = dx / (Math.hypot(dx, dy) || 1), uy = dy / (Math.hypot(dx, dy) || 1);
          a.x -= ux * RX * push; a.y -= uy * RY * push;
          b.x += ux * RX * push; b.y += uy * RY * push;
        }
      }
      const p = pts[i];
      const dcx = p.x - cx, dcy = p.y - cy;
      const dc = Math.hypot(dcx / 150, dcy / 95);
      if (dc < 1 && dc > 0.001) { p.x = cx + dcx / dc; p.y = cy + dcy / dc; }
      p.x = Math.min(Math.max(p.x, 125), W - 125);
      p.y = Math.min(Math.max(p.y, 62), H - 62);
    }
  }
  let nodes = "", lines = "";
  pts.forEach((p, i) => {
    lines += `<line x1="${cx}" y1="${cy}" x2="${p.x}" y2="${p.y}"
      stroke="#d8d5c9" stroke-width="1" stroke-dasharray="2 5"/>`;
    nodes += nodeHtml(p.e, p.x / W * 100, p.y / H * 100, i);
  });
  $("#float-lines").setAttribute("viewBox", `0 0 ${W} ${H}`);
  $("#float-lines").innerHTML = lines;
  $("#float-nodes").innerHTML = nodes +
    `<div class="center-node" style="left:${cx / W * 100}%;top:${cy / H * 100}%">
       <div class="ckind">JESTEŚ TU</div>
       <div class="cname">${esc(baseName(state.path))}</div>
       <div class="cmeta">${(s.dirs ?? 0) + (s.files ?? 0)} elementów · ${fmtSize(s.size ?? 0)}</div>
       <div class="cpath">${esc(state.path)}</div></div>`;
  $("#float-note").textContent = all.length > LIMIT
    ? `pokazuję ${LIMIT} z ${all.length} — zawęź filtrem ( / ) albo sortowaniem` : "";
  bindTiles("#float-nodes .node");
}

function bindTiles(selector) {
  const visible = visibleEntries();
  document.querySelectorAll(selector).forEach((el) => {
    const entry = state.entries.find((e) => e.path === el.dataset.path);
    const index = visible.findIndex((e) => e.path === el.dataset.path);
    el.onclick = (ev) => {
      if (ev.ctrlKey || ev.metaKey) {
        state.selectedSet.has(entry.path)
          ? state.selectedSet.delete(entry.path)
          : state.selectedSet.add(entry.path);
      } else if (ev.shiftKey && state.lastIndex >= 0) {
        const [a, b] = [Math.min(state.lastIndex, index),
                        Math.max(state.lastIndex, index)];
        visible.slice(a, b + 1).forEach((e) => state.selectedSet.add(e.path));
      } else {
        state.selectedSet = new Set([entry.path]);
        state.lastIndex = index;
        state.selected = entry;
        hideHover();
        openEntry(entry);   // jeden klik: katalog wchodzi, plik się otwiera
        return;
      }
      state.lastIndex = index;
      state.selected = entry;
      render();
    };
    el.onmouseenter = (ev) => showHover(entry, ev);
    el.onmousemove = moveHover;
    el.onmouseleave = hideHover;
    el.ondblclick = () => openEntry(entry);
    el.ondragstart = (ev) => {
      if (!state.selectedSet.has(entry.path))
        state.selectedSet = new Set([entry.path]);
      ev.dataTransfer.setData("text/plain", JSON.stringify([...state.selectedSet]));
      ev.dataTransfer.effectAllowed = "copyMove";
    };
  });
}
function selectedEntries() {
  const list = state.entries.filter((e) => state.selectedSet.has(e.path));
  return list.length ? list : (state.selected ? [state.selected] : []);
}
async function openEntry(e) {
  if (!e) return;
  if (e.is_dir) return load(e.path, state.provider);
  openViewer(e);
}
async function openInSystem(e) {
  if (state.provider !== "local") {
    toast("Plik zdalny: skopiuj go do panelu 2, żeby otworzyć lokalnie");
    return;
  }
  try { await api("/api/open", { method: "POST",
    body: JSON.stringify({ path: e.path }) }); }
  catch (err) { toast("Nie udało się otworzyć: " + err.message); }
}
async function openViewer(e) {
  $("#viewer-name").textContent = e.name;
  $("#viewer-meta").textContent = `${state.provider}: ${e.path}`;
  $("#viewer-props").innerHTML = propsHtml(e);
  $("#viewer-system").onclick = () => openInSystem(e);
  const body = $("#viewer-body");
  body.innerHTML = "<span class='jmeta'>wczytuję…</span>";
  $("#viewer").hidden = false;
  try {
    if (e.preview_hint === "image") {
      body.innerHTML = `<img src="${fileUrl(e)}" alt="${esc(e.name)}">`;
    } else if (e.preview_hint === "video") {
      body.innerHTML = `<video src="${fileUrl(e)}" controls autoplay></video>`;
    } else if (e.preview_hint === "audio") {
      body.innerHTML = `<audio src="${fileUrl(e)}" controls autoplay></audio>`;
    } else if (e.preview_hint === "pdf") {
      body.innerHTML = `<iframe src="${fileUrl(e)}"></iframe>`;
    } else if (["text", "csv"].includes(e.preview_hint)) {
      const d = await api(`/api/text?provider=${
        encodeURIComponent(state.provider)}&path=${encodeURIComponent(e.path)}`);
      body.innerHTML = `<pre>${esc(d.text)}${
        d.truncated ? "\n… (pokazano pierwsze 256 KB)" : ""}</pre>`;
    } else {
      body.innerHTML = `<img src="${thumbUrl(e.path)}" alt=""
        style="width:min(420px,80%);aspect-ratio:1;object-fit:cover">`;
    }
  } catch (err) {
    body.innerHTML = `<span class="jerr">Nie udało się wczytać: ${esc(err.message)}</span>`;
  }
}
function closeViewer() {
  $("#viewer-body").innerHTML = "";   // zatrzymuje wideo/audio
  $("#viewer").hidden = true;
}
$("#viewer-close").onclick = closeViewer;
$("#viewer").onclick = (ev) => { if (ev.target.id === "viewer") closeViewer(); };

/* ---------- karta właściwości po najechaniu ---------- */
let hoverTimer = null;
const dirPreviewCache = new Map();
function showHover(e, ev) {
  clearTimeout(hoverTimer);
  hoverTimer = setTimeout(async () => {
    const card = $("#hover-card");
    card.innerHTML = `<div class="hname">${esc(e.name)}</div>` +
      propsHtml(e).replaceAll('<span class="hrow">', '<div class="hrow">')
                  .replaceAll("</span>", "</div>");
    card.hidden = false;
    moveHover(ev);
    if (!e.is_dir) return;
    try {
      const key = state.provider + ":" + e.path;
      if (!dirPreviewCache.has(key)) {
        const d = await api(`/api/list?provider=${encodeURIComponent(state.provider)}&path=${encodeURIComponent(e.path)}`);
        dirPreviewCache.set(key, d.entries || []);
      }
      const inside = dirPreviewCache.get(key);
      if (card.hidden) return;
      const squares = inside.slice(0, 36).map((f) =>
        `<span class="sq" title="${esc(f.name)}"><img loading="lazy" src="${thumbUrl(f.path)}" alt=""></span>`).join("");
      card.innerHTML += `<div class="hprev-label">w środku: ${inside.length} elementów</div>
        <div class="hprev">${squares}${inside.length > 36
          ? `<span class="sq more">+${inside.length - 36}</span>` : ""}</div>`;
      moveHover(ev);
    } catch (err) { /* podglad opcjonalny */ }
  }, 280);
}
function moveHover(ev) {
  const card = $("#hover-card");
  if (card.hidden) return;
  const x = Math.min(ev.clientX + 18, innerWidth - card.offsetWidth - 12);
  const y = Math.min(ev.clientY + 18, innerHeight - card.offsetHeight - 12);
  card.style.left = Math.max(x, 8) + "px";
  card.style.top = Math.max(y, 8) + "px";
}
function hideHover() {
  clearTimeout(hoverTimer);
  $("#hover-card").hidden = true;
}

function render() {
  renderBars();
  const dial = state.view === "dial";
  $("#dial-view").hidden = !dial;
  $("#floating-view").hidden = dial;
  const empty = state.entries.length === 0;
  $("#empty").hidden = !empty;
  if (empty) $("#empty").textContent = "Pusty katalog";
  if (!empty) dial ? renderDial() : renderFloating();
}

/* ---------- sterowanie ---------- */
function seg(id, attr, apply) {
  document.querySelectorAll(`#${id} button`).forEach((b) => b.onclick = () => {
    document.querySelectorAll(`#${id} button`).forEach((x) =>
      x.classList.toggle("active", x === b));
    apply(b.dataset[attr]);
  });
}
seg("view-seg", "view", (v) => { state.view = v; saveSettings({ view: v }); render(); });
seg("layout-seg", "layout", (v) => { state.layout = v; saveSettings({ layout: v }); render(); });
seg("sort-seg", "sort", (v) => { state.sort = v; saveSettings({ sort: v }); render(); });

function saveSettings(patch) {
  Object.assign(state.settings, patch);
  api("/api/settings", { method: "POST", body: JSON.stringify(patch) }).catch(() => {});
}
for (const [id, key] of [["show-size", "show_size"], ["show-date", "show_date"],
                         ["show-snippet", "show_snippet"]]) {
  $("#" + id).onchange = (ev) => { saveSettings({ [key]: ev.target.checked }); render(); };
}
$("#filter").oninput = (ev) => { state.filter = ev.target.value; render(); };
$("#type-filter").onchange = (ev) => { state.typeFilter = ev.target.value; render(); };
$("#settings-btn").onclick = async () => {
  const cache = await api("/api/cache", { method: "POST", body: "{}" });
  modal("Ustawienia", `
    <label><input type="checkbox" id="m-motion"
      ${state.settings.float_motion ? "checked" : ""}>
      delikatny ruch plików (domyślnie wyłączony — pliki stoją w miejscu)</label>
    <p>Pamięć podręczna miniaturek: <b>${fmtSize(cache.cache_bytes)}</b>
       (PLIKI-dane\thumbs + cache.sqlite)</p>
    <p>Widok, układ, sortowanie i pokazywanie rozmiaru/daty/treści
       zapisują się automatycznie w PLIKI-dane\config.json.</p>`,
    [["Wyczyść pamięć podręczną", async () => {
        await api("/api/cache", { method: "POST",
          body: JSON.stringify({ action: "clear" }) });
        toast("Pamięć podręczna wyczyszczona");
      }],
     ["Zamknij", () => {}],
     ["Zapisz", () => {
        saveSettings({ float_motion:
          document.getElementById("m-motion").checked });
        render();
      }, true]]);
};
$("#fav-add").onclick = async () => {
  const d = await api("/api/favorite", { method: "POST",
    body: JSON.stringify({ path: state.path, provider: state.provider,
      name: baseName(state.path), action: "add" }) });
  state.favorites = d.favorites; renderBars(); toast("Dodano do ulubionych: " + state.path);
};
$("#panel2").onclick = (ev) => {
  if (ev.ctrlKey || !state.panel2Path) {
    state.panel2Path = state.path;
    state.panel2Provider = state.provider;
    saveSettings({ panel2_path: state.path, panel2_provider: state.provider });
    renderBars(); toast("Panel 2 ustawiony na: " + state.path);
    return;
  }
  const current = { path: state.path, provider: state.provider };
  const target = { path: state.panel2Path, provider: state.panel2Provider };
  state.panel2Path = current.path;
  state.panel2Provider = current.provider;
  saveSettings({ panel2_path: current.path, panel2_provider: current.provider });
  $("#stage").classList.remove("swap"); void $("#stage").offsetWidth;
  $("#stage").classList.add("swap");
  load(target.path, target.provider);
};
$("#panel2").ondragover = (ev) => {
  ev.preventDefault();
  $("#panel2").classList.add("drop");
  ev.dataTransfer.dropEffect = ev.shiftKey ? "move" : "copy";
};
$("#panel2").ondragleave = () => $("#panel2").classList.remove("drop");
$("#panel2").ondrop = (ev) => {
  ev.preventDefault();
  $("#panel2").classList.remove("drop");
  if (!state.panel2Path) { toast("Najpierw ustaw panel 2: Ctrl + klik w skrót"); return; }
  queueOp(ev.shiftKey ? "move" : "copy", selectedEntries(),
          state.panel2Provider, state.panel2Path);
};
/* ---------- modal ---------- */
function modal(title, bodyHtml, actions) {
  $("#modal-title").textContent = title;
  $("#modal-body").innerHTML = bodyHtml;
  const box = $("#modal-actions");
  box.innerHTML = "";
  for (const [label, fn, primary] of actions) {
    const b = document.createElement("button");
    b.textContent = label;
    if (primary) b.className = "primary";
    b.onclick = async () => { if (await fn() !== false) $("#modal").hidden = true; };
    box.appendChild(b);
  }
  $("#modal").hidden = false;
  const first = $("#modal-body input");
  if (first) { first.focus(); first.select(); }
}
const modalValue = (id) => document.getElementById(id)?.value.trim() || "";

/* ---------- operacje i kolejka (etap 2) ---------- */
async function queueOp(op, entries, destProvider, destDir, trash = true) {
  if (!entries.length) { toast("Nic nie zaznaczono"); return; }
  const sources = entries.map((e) => ({
    provider: state.provider, path: e.path, name: e.name,
    is_dir: e.is_dir, size: sizeOf(e) || e.size || 0 }));
  try {
    await api("/api/jobs", { method: "POST", body: JSON.stringify({
      op, sources, dest_provider: destProvider, dest_dir: destDir, trash }) });
    $("#queue").hidden = false;
    pollJobs();
  } catch (err) { toast("Błąd kolejki: " + err.message); }
}
function needPanel2() {
  if (state.panel2Path) return true;
  toast("Najpierw ustaw panel 2: Ctrl + klik w skrót panelu 2 u góry");
  return false;
}
async function doOp(op) {
  const entries = selectedEntries();
  if (op === "copy" || op === "move") {
    if (needPanel2()) queueOp(op, entries, state.panel2Provider, state.panel2Path);
  } else if (op === "delete") {
    if (!entries.length) return toast("Nic nie zaznaczono");
    const ssh = state.provider.startsWith("sftp:");
    modal("Kasuj", `${ssh ? "SSH nie ma Kosza. " : "Pliki trafią najpierw do Kosza. "}
      Skasować ${entries.length} element(ów)?<br>
      ${entries.map((e) => esc(e.name)).join("<br>")}`,
      [["Anuluj", () => {}],
       [ssh ? "Kasuj trwale" : "Kasuj do Kosza",
        () => queueOp("delete", entries, "", "", !ssh), true]]);
  } else if (op === "rename") {
    const e = entries[0];
    if (!e) return toast("Nic nie zaznaczono");
    modal("Zmień nazwę",
      `<label>Nowa nazwa</label><input id="m-name" value="${esc(e.name)}">`,
      [["Anuluj", () => {}],
       ["Zmień", async () => {
          await api("/api/rename", { method: "POST", body: JSON.stringify({
            provider: state.provider, path: e.path, name: modalValue("m-name") }) });
          load(state.path);
        }, true]]);
  } else if (op === "mkdir") {
    modal("Nowy katalog",
      `<label>Nazwa katalogu w ${esc(state.path)}</label>
       <input id="m-name" value="nowy-katalog">`,
      [["Anuluj", () => {}],
       ["Utwórz", async () => {
          await api("/api/mkdir", { method: "POST", body: JSON.stringify({
            provider: state.provider, parent: state.path,
            name: modalValue("m-name") }) });
          load(state.path);
        }, true]]);
  } else if (op === "queue") {
    $("#queue").hidden = !$("#queue").hidden;
    pollJobs();
  }
}
document.querySelectorAll(".ops-bar button").forEach((b) =>
  b.onclick = () => doOp(b.dataset.op));
$("#q-close").onclick = () => $("#queue").hidden = true;

const OP_LABEL = { copy: "Kopiuj", move: "Przenieś", delete: "Kasuj" };
const STATE_LABEL = { queued: "oczekuje", running: "w toku", paused: "pauza",
  waiting_conflict: "konflikt nazwy", done: "gotowe", error: "błąd",
  cancelled: "anulowane" };
async function pollJobs() {
  try {
    const data = await api("/api/jobs");
    state.jobs = data.jobs;
    const active = state.jobs.filter((j) =>
      ["queued", "running", "paused", "waiting_conflict"].includes(j.state));
    document.querySelector('[data-op="queue"]').innerHTML =
      `Kolejka (${active.length})`;
    const eta = active.reduce((sum, j) => sum + (j.eta || 0), 0);
    $("#q-total").textContent = active.length
      ? `${active.length} zadań · razem ok. ${Math.ceil(eta)} s` : "";
    $("#q-list").innerHTML = state.jobs.slice().reverse().map((j) => `
      <div class="job">
        <div class="jtop"><span class="jop">${OP_LABEL[j.op] || j.op}</span>
          <span>${j.sources.map((s) => esc(s.name)).join(", ")}
            ${j.dest_dir ? "→ " + esc(j.dest_dir) : ""}</span>
          <span class="jmeta">${j.percent}% · ${STATE_LABEL[j.state] || j.state}
            ${j.state === "running" && j.eta ? `· zostało ok. ${Math.ceil(j.eta)} s` : ""}
            ${j.speed ? `· ${fmtSize(j.speed)}/s` : ""}</span></div>
        <div class="jbar"><div class="jfill" style="width:${j.percent}%"></div></div>
        ${j.error ? `<div class="jerr">${esc(j.error)}</div>` : ""}
        ${j.state === "waiting_conflict" ? `
          <div class="jerr">Plik „${esc(j.conflict.name)}” już istnieje w miejscu docelowym.</div>
          <div class="jactions">
            <button data-job="${j.id}" data-act="resolve" data-how="overwrite">Nadpisz</button>
            <button data-job="${j.id}" data-act="resolve" data-how="skip">Pomiń</button>
            <button data-job="${j.id}" data-act="resolve" data-how="rename">Zmień nazwę</button>
            <label class="toggle"><input type="checkbox" id="apply-${j.id}">
              zastosuj do wszystkich</label>
          </div>` : ""}
        <div class="jactions">
          ${j.state === "paused"
            ? `<button data-job="${j.id}" data-act="resume">Wznów</button>`
            : ["queued", "running"].includes(j.state)
              ? `<button data-job="${j.id}" data-act="pause">Pauza</button>` : ""}
          ${["queued", "running", "paused", "waiting_conflict"].includes(j.state)
            ? `<button data-job="${j.id}" data-act="remove">Usuń z kolejki</button>` : ""}
        </div>
      </div>`).join("") || "<div class='jmeta'>Kolejka jest pusta</div>";
    document.querySelectorAll("#q-list button").forEach((b) =>
      b.onclick = async () => {
        await api(`/api/jobs/${b.dataset.job}/${b.dataset.act}`,
          { method: "POST", body: JSON.stringify({
              action: b.dataset.how || "",
              apply_all: document.getElementById("apply-" + b.dataset.job)?.checked }) });
        pollJobs();
      });
    if (active.length) setTimeout(pollJobs, 700);
    else if (state.jobs.some((j) => j.state === "done")) load(state.path);
  } catch { /* serwer chwilowo niedostępny */ }
}

/* ---------- połączenia (etap 3) ---------- */
async function refreshConnections() {
  state.connections = await api("/api/connections");
  const ts = state.connections.tailscale;
  document.querySelector(".status .chip").innerHTML =
    `<i class="dot ${ts.connected ? "" : "off"}"></i>Tailscale: ${
      ts.connected ? "połączony" : "rozłączony"}`;
}
document.querySelectorAll("[data-conn]").forEach((b) =>
  b.onclick = () => b.dataset.conn === "gdrive"
    ? gdriveModal() : sftpModal(b.dataset.conn));
$("#tailscale-btn").onclick = tailscaleModal;

function sftpModal(name) {
  const profile = state.connections?.sftp.find((x) => x.name === name) || {};
  modal(`Połączenie SSH: ${name}`, `
    <label>Host / adres Tailscale</label>
    <input id="m-host" value="${esc(profile.host || "")}" placeholder="100.x.x.x">
    <label>Użytkownik</label>
    <input id="m-user" value="${esc(profile.user || "")}">
    <label>Hasło (nie jest zapisywane; puste = klucz SSH programu)</label>
    <input id="m-pass" type="password">
    <p>Albo wygeneruj klucz programu i wklej klucz publiczny na serwerze
       do ~/.ssh/authorized_keys.</p>`,
    [["Anuluj", () => {}],
     ["Pokaż klucz publiczny", async () => {
        const d = await api("/api/ssh/key", { method: "POST", body: "{}" });
        modal("Klucz publiczny PLIKI",
          `<textarea rows="4" readonly>${esc(d.public_key)}</textarea>`,
          [["Zamknij", () => {}, true]]);
        return false;
      }],
     ["Połącz", async () => {
        const d = await api("/api/connect/sftp", { method: "POST",
          body: JSON.stringify({ name, host: modalValue("m-host"),
            user: modalValue("m-user"), password: modalValue("m-pass") }) });
        await refreshConnections();
        load(d.home, d.provider);
      }, true]]);
}
function gdriveModal() {
  const connected = state.connections?.gdrive.connected;
  if (connected) {
    modal("Google Drive", "Konto jest podłączone.",
      [["Odłącz konto", async () => {
          await api("/api/gdrive", { method: "POST",
            body: JSON.stringify({ action: "disconnect" }) });
          refreshConnections();
        }],
       ["Otwórz Dysk", () => load("root", "gdrive"), true]]);
    return;
  }
  modal("Podłącz Google Drive (kreator)", `
    <p>Google wymaga własnego klienta OAuth. Krok po kroku:
    1) console.cloud.google.com → nowy projekt,
    2) włącz Google Drive API,
    3) Ekran zgody OAuth → typ Zewnętrzny, dodaj siebie jako użytkownika testowego,
    4) Dane logowania → ID klienta OAuth → Aplikacja internetowa,
    5) autoryzowany URI przekierowania: http://127.0.0.1:8765/oauth,
    6) wklej client_id i client_secret poniżej.</p>
    <label>client_id</label><input id="m-cid">
    <label>client_secret</label><input id="m-secret" type="password">`,
    [["Anuluj", () => {}],
     ["Zapisz i pokaż link logowania", async () => {
        const d = await api("/api/gdrive", { method: "POST",
          body: JSON.stringify({ action: "save_client",
            client_id: modalValue("m-cid"),
            client_secret: modalValue("m-secret") }) });
        modal("Zaloguj się do Google", `
          <p>Otwórz link w przeglądarce, zaloguj się i zatwierdź.
          Przeglądarka wróci na 127.0.0.1:8765 — skopiuj z adresu wartość
          parametru <b>code</b> i wklej poniżej.</p>
          <p><a href="${esc(d.auth_url)}" target="_blank">${esc(d.auth_url)}</a></p>
          <label>code</label><input id="m-code">`,
          [["Anuluj", () => {}],
           ["Połącz", async () => {
              await api("/api/gdrive", { method: "POST",
                body: JSON.stringify({ action: "code",
                  code: modalValue("m-code") }) });
              await refreshConnections();
              load("root", "gdrive");
            }, true]]);
        return false;
      }, true]]);
}
function tailscaleModal() {
  const ts = state.connections?.tailscale || {};
  modal("Konfiguracja Tailscale", `
    <p>${esc(ts.warning || "")}</p>
    <p>Tryb: ${esc(ts.mode || "")} · sidecar ts-proxy.exe:
       ${ts.sidecar_present ? "obecny" : "brak (zbuduj z bin\ts-proxy albo użyj ręcznego proxy)"}
       ${ts.auth_url ? `<br>Link logowania: <a href="${esc(ts.auth_url)}"
          target="_blank">${esc(ts.auth_url)}</a>` : ""}</p>
    <label>Ręczne proxy SOCKS5 (host:port, puste = sidecar)</label>
    <input id="m-proxy" value="${esc(ts.socks5 || "")}" placeholder="127.0.0.1:1055">
    <label>Nazwa urządzenia</label><input id="m-device" value="pliki">`,
    [["Zamknij", () => {}],
     ["Wyloguj i usuń klucze", async () => {
        await api("/api/tailscale", { method: "POST",
          body: JSON.stringify({ action: "logout" }) });
        refreshConnections();
      }],
     ["Zapisz", async () => {
        await api("/api/tailscale", { method: "POST",
          body: JSON.stringify({ action: "save",
            manual_proxy: modalValue("m-proxy"),
            device_name: modalValue("m-device") }) });
        refreshConnections();
      }],
     ["Start sidecara", async () => {
        await api("/api/tailscale", { method: "POST",
          body: JSON.stringify({ action: "start" }) });
        refreshConnections();
      }, true]]);
}
$("#back-btn").onclick = () => load(state.parent);
addEventListener("auxclick", (ev) => {
  if (ev.button === 3) { ev.preventDefault(); load(state.parent); }
});
addEventListener("keydown", (ev) => {
  const typing = ["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName);
  if (ev.key === "Escape" && !$("#viewer").hidden) { closeViewer(); return; }
  if (typing) return;
  if (ev.key === "/") {
    ev.preventDefault(); $("#filter").focus();
  } else if (ev.key === "Enter") {
    openEntry(state.selected);
  } else if (ev.key === "Backspace") { ev.preventDefault();
    load(state.parent);
  } else if (["F2", "F5", "F6", "F7", "F8"].includes(ev.key)) {
    ev.preventDefault();
    doOp({ F2: "rename", F5: "copy", F6: "move", F7: "mkdir",
           F8: "delete" }[ev.key]);
  } else if (ev.key === "Tab") {
    ev.preventDefault(); $("#panel2").click();
  }
});

/* ---------- start ---------- */
(async () => {
  mosaic();
  const data = await api("/api/state");
  state.drives = data.drives; state.favorites = data.favorites;
  state.settings = data.settings;
  state.view = data.settings.view || "floating";
  state.layout = data.settings.layout || "circle";
  state.sort = data.settings.sort || "date";
  state.panel2Path = data.settings.panel2_path || "";
  state.panel2Provider = data.settings.panel2_provider || "local";
  state.connections = data.connections;
  for (const [id, key] of [["show-size", "show_size"], ["show-date", "show_date"],
                           ["show-snippet", "show_snippet"]]) {
    $("#" + id).checked = data.settings[key] !== false;
  }
  document.querySelectorAll("#view-seg button").forEach((b) =>
    b.classList.toggle("active", b.dataset.view === state.view));
  document.querySelectorAll("#layout-seg button").forEach((b) =>
    b.classList.toggle("active", b.dataset.layout === state.layout));
  document.querySelectorAll("#sort-seg button").forEach((b) =>
    b.classList.toggle("active", b.dataset.sort === state.sort));
  await load(data.start_path);
  refreshConnections().catch(() => {});
  pollJobs();
})();
