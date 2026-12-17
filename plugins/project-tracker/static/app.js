"use strict";
// innerHTML is used as a template renderer; every value derived from tracker
// files passes through esc() below, and the only raw interpolations are code
// constants (icons, state labels). No unsanitised string reaches innerHTML.
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
// markdown-lite for tracker text: escape FIRST, then render only **bold** and `code`
const fmt = s => esc(s).replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>");
const MARK = {done:"[x]", wip:"[~]", open:"[ ]", blocked:"[-]"};
const LABEL = {done:"done", wip:"in progress", open:"open", blocked:"blocked"};
const STATES = ["done","wip","open","blocked"];
const state = {projects:[], query:"", filter:"all", slug:null};
let detailView = "tasks"; // Tasks/Artifacts toggle: Refresh keeps it, opening a different page resets it

const artIcoSvg = {
  html: '<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5.5 4.5-3 3.5 3 3.5M10.5 4.5l3 3.5-3 3.5"/></svg>',
  pdf: '<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 1.5h5.5L13 5v9.5H4z"/><path d="M9.5 1.5V5H13M6 8.5h4M6 11h4"/></svg>',
  img: '<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="1.5" y="2.5" width="13" height="11" rx="1.5"/><circle cx="5.5" cy="6" r="1.2"/><path d="m2.5 12 3.5-3.5 2.5 2.5 2.5-2.5 2.5 2.5"/></svg>',
  text: '<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><path d="M2.5 4h11M2.5 7h11M2.5 10h7M2.5 13h5"/></svg>',
  download: '<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2.5v7M5 7l3 3 3-3M2.5 12.5v1a1 1 0 0 0 1 1h9a1 1 0 0 0 1-1v-1"/></svg>',
  copy: '<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5.5" y="5.5" width="9" height="9" rx="1.5"/><path d="M10.5 3.5v-1a1 1 0 0 0-1-1h-7a1 1 0 0 0-1 1v7a1 1 0 0 0 1 1h1"/></svg>',
  check: '<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m2.5 8.5 3.5 3.5 7.5-8"/></svg>'
};
const copyText = t => { // navigator.clipboard needs a secure context; the tailnet serves plain http
  if(navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t);
  const ta = document.createElement("textarea");
  ta.value = t;
  ta.style.position = "fixed";
  ta.style.opacity = "0";
  document.body.appendChild(ta);
  ta.select();
  try{ document.execCommand("copy"); } finally { ta.remove(); }
  return Promise.resolve();
};
let railOpen = (() => { try { return localStorage.getItem("tracker.rail") !== "0" } catch(e) { return true } })();
const lsSet = (k, v) => { try { localStorage.setItem(k, v) } catch(e) {} };
const artIco = kind => `<span class="art-ico">${artIcoSvg[kind] || artIcoSvg.download}</span>`;
const ART_KIND = ext => ({html:"html", htm:"html", svg:"html", pdf:"pdf", png:"img", jpg:"img", jpeg:"img", webp:"img", gif:"img", txt:"text", csv:"text", json:"text", md:"text"}[ext] || "download");
const fmtBytes = n => n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : n >= 1024 ? Math.round(n / 1024) + " KB" : n + " B";
const artThumb = (slug, a) => {
  const url = artifactUrl(slug, a.path);
  const ext = a.path.split(".").pop().toLowerCase();
  const kind = ART_KIND(ext);
  const ph = `<span class="art-thumb-ph">${artIcoSvg[kind] || artIcoSvg.download}</span>`;
  const copy = `<span class="art-copy" role="button" tabindex="0" title="Copy full path" data-copy="${esc(a.abs || a.path)}">${artIcoSvg.copy}</span>`;
  if(kind === "img" || ext === "svg") return `<span class="art-thumb">${ph}<img src="${esc(url)}" loading="lazy" alt="" onerror="this.remove()">${copy}</span>`;
  if(kind === "pdf") return `<span class="art-thumb">${ph}<img src="/artifact-thumb/${encodeURIComponent(slug)}/${a.path.split("/").map(encodeURIComponent).join("/")}" loading="lazy" alt="" onerror="this.remove()">${copy}</span>`;
  if(kind === "html") return `<span class="art-thumb">${ph}<iframe class="art-thumb-frame" sandbox="allow-scripts" loading="lazy" src="${esc(url)}" title="preview"></iframe>${copy}</span>`;
  return `<span class="art-thumb art-thumb--icon">${ph}${copy}</span>`;
};
const artChip = (slug, a, i) => `<button class="art-chip" data-idx="${i}" title="Preview">${artThumb(slug, a)}<span class="art-txt"><span class="art-name">${esc(a.path.split("/").pop())}</span><span class="art-meta">${esc(a.path.split("/").slice(0, -1).join("/"))} · ${fmtBytes(a.bytes)}</span></span></button>`;
const artifactUrl = (slug, p) => "/artifact/" + encodeURIComponent(slug) + "/" + p.split("/").map(encodeURIComponent).join("/");
async function openArtifact(slug, a){
  const body = $("#artifact-body");
  $("#artifact-title").textContent = a.path.split("/").pop();
  $("#artifact-path").textContent = a.path + " · " + fmtBytes(a.bytes);
  const url = artifactUrl(slug, a.path);
  const kind = ART_KIND(a.path.split(".").pop().toLowerCase());
  body.innerHTML = "";
  if(kind === "html") body.innerHTML = `<iframe class="art-frame" sandbox="allow-scripts" src="${esc(url)}" title="Artefact preview"></iframe>`;
  else if(kind === "pdf") body.innerHTML = `<iframe class="art-frame" src="${esc(url)}" title="Artefact preview"></iframe>`;
  else if(kind === "img") body.innerHTML = `<img class="art-img" src="${esc(url)}" alt="Artefact preview">`;
  else if(kind === "text"){
    body.innerHTML = '<p class="empty">Loading…</p>';
    try {
      const t = await fetch(url).then(r => r.text());
      body.innerHTML = `<pre class="art-text">${esc(t.slice(0, 200000))}</pre>`;
    } catch(e){ body.innerHTML = `<p class="error">${esc(e.message)}</p>`; }
  }
  else body.innerHTML = `<div class="art-dl"><p class="empty">No inline preview for this file type.</p><a class="ghost" href="${esc(url)}" download>Download file</a></div>`;
  $("#artifact-dialog").showModal();
}

const ico = {
  refresh:'<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M13.6 7.1a5.7 5.7 0 1 0 .1 1.6"/><path d="M14 2.4v4.2H9.8"/></svg>',
  back:'<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 3.5 5 8l4.5 4.5"/></svg>',
  chevR:'<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6.5 3.5 11 8l-4.5 4.5"/></svg>',
  chevL:'<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 3.5 5 8l4.5 4.5"/></svg>',
  group:'<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2.75" y="3" width="10.5" height="4" rx="1.2"/><path d="M5 10h6M5 12.5h3.5"/></svg>',
  log:'<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2.75" y="2.25" width="10.5" height="11.5" rx="1.5"/><path d="M5.25 5.5h5.5M5.25 8h5.5M5.25 10.5h3.5"/></svg>',
  plus:'<svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M8 3v10M3 8h10"/></svg>',
  x:'<svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="m4 4 8 8M12 4l-8 8"/></svg>',
  vision:'<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M1.6 8s2.3-4.2 6.4-4.2S14.4 8 14.4 8s-2.3 4.2-6.4 4.2S1.6 8 1.6 8z"/><circle cx="8" cy="8" r="1.8"/></svg>',
  autonomy:'<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><path d="M2.5 4h6M11.5 4h2M2.5 8h2M7.5 8h6M2.5 12h6M11.5 12h2"/><circle cx="10" cy="4" r="1.5"/><circle cx="6" cy="8" r="1.5"/><circle cx="10" cy="12" r="1.5"/></svg>',
  edit:'<svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11.1 2.6a1.6 1.6 0 0 1 2.3 2.3L6.2 12.1 3 13l.9-3.2z"/><path d="m9.9 3.8 2.3 2.3"/></svg>'
};

async function api(path){
  const r = await fetch(path, {cache:"no-store"});
  if(!r.ok){ let m = String(r.status); try{ m = (await r.json()).error || m; }catch{} throw new Error(m); }
  return r.json();
}
const counts = p => p.counts || {done:0, wip:0, open:0, blocked:0};
async function post(path, body){
  const r = await fetch(path, {method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify(body || {})});
  if(!r.ok){ let m = String(r.status); try{ m = (await r.json()).error || m; }catch{} throw new Error(m); }
  return r.json();
}
const stamp = () => { $("#updated").textContent = "live · " + new Date().toLocaleTimeString([], {hour:"2-digit", minute:"2-digit"}); };

function badges(c, labels){
  return `<span class="badges">${STATES.map(k =>
    `<span class="badge ${k}">${c[k]} ${labels ? LABEL[k] : k}</span>`).join("")}</span>`;
}

function visibleProjects(){
  const q = state.query.toLowerCase();
  return state.projects
    .filter(p => !q || (p.title + " " + p.slug + " " + (p.stage || "")).toLowerCase().includes(q))
    .filter(p => {
      const c = counts(p), open = c.wip + c.open;
      if(state.filter === "attention") return c.blocked > 0;
      if(state.filter === "active") return open > 0;
      if(state.filter === "quiet") return open === 0;
      return true;
    })
    .sort((a,b) => (counts(b).blocked - counts(a).blocked)
      || ((counts(b).wip + counts(b).open) - (counts(a).wip + counts(a).open))
      || a.title.localeCompare(b.title));
}

function renderSidebar(){
  const q = state.query.toLowerCase();
  const list = state.projects
    .filter(p => !q || (p.title + " " + p.slug).toLowerCase().includes(q))
    .sort((a,b) => (counts(b).blocked - counts(a).blocked) || a.title.localeCompare(b.title));
  $("#nav-list").innerHTML = list.map(p => {
    const c = counts(p);
    return `<li><a href="#/${esc(p.slug)}" class="${state.slug === p.slug ? "active" : ""}${c.blocked ? " has-blocked" : ""}">
      <b>${esc(p.title)}</b><small><em>${c.wip + c.open} open</em>${c.blocked ? `<span>${c.blocked} blocked</span>` : "<span></span>"}</small></a></li>`;
  }).join("") || '<li class="empty">No tracked projects.</li>';
}

function card(p){
  const c = counts(p);
  return `<a class="card${c.blocked ? " attn" : ""}" href="#/${esc(p.slug)}">
    <h3>${esc(p.title)}</h3><div class="path">${esc(p.folder)}</div>
    ${p.error ? `<p class="error">${esc(p.error)}</p>` : `${p.stage ? `<p>${esc(p.stage)}</p>` : ""}${badges(c, true)}
    ${p.next_preview ? `<p class="next">Next: ${fmt(p.next_preview)}</p>` : ""}`}</a>`;
}

function renderMain(){
  const m = $("#main");
  if(state.slug) return renderDetail(m);
  const list = visibleProjects();
  const t = {done:0, wip:0, open:0, blocked:0};
  for(const p of state.projects){ const c = counts(p); for(const k of STATES) t[k] += c[k]; }
  m.innerHTML = `
    <div class="hero">
      <div class="hero-txt"><h1>Projects</h1><p>Live from every PROGRESS.md tracker · ${state.projects.length} tracked</p></div>
      <button id="refresh-dash" class="ghost">${ico.refresh} Refresh</button>
    </div>
    <div class="pills">${STATES.map(k => `<span class="pill"><b>${t[k]}</b>${LABEL[k]}</span>`).join("")}</div>
    <div class="chips" role="group">
      ${[["all","All"],["attention","Needs attention"],["active","Active"],["quiet","Clear"]].map(([v,l]) =>
        `<button class="chip" data-filter="${v}" aria-pressed="${state.filter === v}">${l}</button>`).join("")}
    </div>
    <div class="grid">${list.map(card).join("") || '<p class="empty">Nothing matches this filter.</p>'}</div>`;
  m.querySelectorAll(".chip").forEach(b => b.onclick = () => { state.filter = b.dataset.filter; renderMain(); });
  $("#refresh-dash").onclick = loadAll;
}

function decRows(title, rows){
  if(!rows || !rows.length) return "";
  return `<section><h2>${esc(title)}</h2>${rows.map(r =>
    `<div class="dec-row"><span class="dec-id">${esc(r[0])}</span><span>${r.slice(1).map(fmt).join(" · ")}</span></div>`).join("")}</section>`;
}

async function renderDetail(m){
  m.innerHTML = '<p class="empty">Loading…</p>';
  const slug = state.slug;
  let d, arts = [];
  try {
    const [det, ar] = await Promise.all([
      api("/api/projects/" + encodeURIComponent(slug)),
      api("/api/projects/" + encodeURIComponent(slug) + "/artifacts").catch(() => ({artifacts: []}))
    ]);
    d = det;
    arts = ar.artifacts || [];
  }
  catch(e){ m.innerHTML = `<p class="error">Could not load this project: ${esc(e.message)}</p>`; return; }
  const c = counts(d), groups = [];
  for(const t of (d.tasks || [])){
    const g = groups[groups.length - 1];
    if(g && g.section === t.section) g.items.push(t); else groups.push({section: t.section, items:[t]});
  }
  let filter = null; // status filter driven by the badge buttons; local so navigation resets it
  let artSort = "newest"; // artifacts sort: newest (server order) / oldest / name
  let artTypeFilter = null; // file-type filter chip in the artifacts view
  let artGroup = true; // grouping on by default; local so navigation resets it
  const badgeBtns = () => `<span class="badges">${STATES.map(k =>
    `<button class="badge ${k}${filter === k ? " on" : ""}" data-state="${k}" aria-pressed="${filter === k}" ${c[k] ? `title="Show only ${LABEL[k]} tasks"` : "disabled"}>${c[k]} ${LABEL[k]}</button>`).join("")}</span>`;
  const typeChips = () => {
    const tc = {};
    arts.forEach(a => { const e = a.path.split(".").pop().toLowerCase(); tc[e] = (tc[e] || 0) + 1; });
    return `<span class="badges">${Object.keys(tc).map(e =>
      `<button class="badge type t-${ART_KIND(e)}${artTypeFilter === e ? " on" : ""}" data-type="${e}" aria-pressed="${artTypeFilter === e}" title="Show only ${e.toUpperCase()} files">${tc[e]} ${e.toUpperCase()}</button>`).join("")}</span>`;
  };
  const paint = () => {
    const shown = groups
      .map(g => ({section: g.section, items: g.items.filter(t => !filter || t.state === filter)}))
      .filter(g => g.items.length);
    const tasksHtml = `
        ${(!filter || filter === "blocked") && d.blockers && d.blockers.length ? `<div class="blockers"><h3>Blockers</h3><ul class="tasks">${d.blockers.map(b =>
          `<li class="${b.state}"><span class="mark">${MARK[b.state] || "[-]"}</span><span>${fmt(b.text)}</span></li>`).join("")}</ul></div>` : ""}
        <section><h2>Tracker${filter ? `<span class="muted">showing ${LABEL[filter]} only</span><button class="badge-clear">clear</button>` : ""}</h2>
          ${shown.map(g =>
            `<div class="phase"><h3>${esc(g.section || "tasks")}</h3><ul class="tasks">${g.items.map(t =>
              `<li class="${t.state}"><span class="mark">${MARK[t.state]}</span><span>${fmt(t.text)}</span></li>`).join("")}</ul></div>`).join("") || '<p class="empty">No tasks with this status.</p>'}</section>
        ${d.decisions ? decRows("Decision register — open questions", d.decisions.open) + decRows("Decision register — resolutions", d.decisions.resolutions) : ""}`;
    const order = arts.map((a, i) => i) // server ships newest-first; re-order client-side per sort mode
      .filter(i => !artTypeFilter || arts[i].path.split(".").pop().toLowerCase() === artTypeFilter);
    if(artSort === "oldest") order.reverse();
    else if(artSort === "name") order.sort((x, y) =>
      arts[x].path.split("/").pop().toLowerCase().localeCompare(arts[y].path.split("/").pop().toLowerCase()));
    const groupsHtml = order.length ? (() => {
      if(!artGroup) return `<div class="art-grid">${order.map(i => artChip(slug, arts[i], i)).join("")}</div>`;
      const buckets = new Map();
      for(const i of order){
        const seg = arts[i].path.includes("/") ? arts[i].path.split("/")[0] : "Project root";
        if(!buckets.has(seg)) buckets.set(seg, []);
        buckets.get(seg).push(i);
      }
      const names = [...buckets.keys()].sort((a, b) => a === "Project root" ? -1 : b === "Project root" ? 1 : a.localeCompare(b));
      return names.map(n =>
        `<div class="art-group"><h3>${esc(n)}<span>${buckets.get(n).length}</span></h3><div class="art-grid">${buckets.get(n).map(i => artChip(slug, arts[i], i)).join("")}</div></div>`).join("");
    })() : "";
    const artsHtml = order.length
      ? `<section class="artefacts"><div class="sec-head"><h2>Artifacts</h2><div class="sec-tools">
          <div class="view-toggle group-toggle"><button class="vt-btn${artGroup ? " on" : ""}" data-group aria-pressed="${artGroup}" title="Group artifacts by folder" aria-label="Group artifacts by folder">${ico.group}</button></div>
          <div class="view-toggle sort-group">${["newest", "oldest", "name"].map(s =>
          `<button class="vt-btn${artSort === s ? " on" : ""}" data-sort="${s}" aria-pressed="${artSort === s}">${s[0].toUpperCase() + s.slice(1)}</button>`).join("")}</div></div></div>${groupsHtml}</section>`
      : `<section class="artefacts"><h2>Artifacts</h2><p class="empty">${artTypeFilter ? "No " + artTypeFilter.toUpperCase() + " artifacts in this project." : "No artifacts in this project yet."}</p></section>`;
    m.innerHTML = `
    <div class="detail-grid${railOpen ? "" : " rail-hidden"}">
      <div class="detail-main">
        <div class="topline"><a class="back" href="#/">${ico.back} All projects</a>
          <button id="refresh2" class="ghost">${ico.refresh} Refresh</button></div>
        <div class="hero">
          <div class="hero-txt"><h1>${esc(d.title)}</h1>
            <p><span class="path">${esc(d.folder)}</span>${d.owner ? ` · Owner ${esc(d.owner)}` : ""}${d.stage ? ` · ${esc(d.stage)}` : ""}${d.status_date ? ` · status ${esc(d.status_date)}` : ""}${d.last_change ? ` · last tracker change ${esc(d.last_change)}` : ""}</p>
            <div class="hero-badges">${detailView === "artifacts" ? typeChips() : badgeBtns()}</div></div>
          <div class="hero-actions">
            <div class="doc-btns" role="group" aria-label="Project documents">
              <button id="doc-vision" class="ghost sm" title="View and edit vision (VISION.md)" aria-label="View and edit vision">${ico.vision}</button>
              <button id="doc-autonomy" class="ghost sm" title="View and edit autonomy (AUTONOMY.md)" aria-label="View and edit autonomy">${ico.autonomy}</button>
            </div>
            <div class="view-toggle" role="tablist" aria-label="Project view">
              <button class="vt-btn${detailView === "tasks" ? " on" : ""}" data-view="tasks" role="tab" aria-selected="${detailView === "tasks"}">Tasks</button>
              <button class="vt-btn${detailView === "artifacts" ? " on" : ""}" data-view="artifacts" role="tab" aria-selected="${detailView === "artifacts"}">Artifacts</button>
            </div>
            ${railOpen ? "" : `<button id="rail-expand" class="ghost sm" title="Show change log" aria-label="Show change log" aria-expanded="false" aria-controls="log-feed">${ico.log}</button>`}
          </div>
        </div>
        ${detailView === "artifacts" ? artsHtml : tasksHtml}
      </div>
      <aside class="log-rail">
        <div class="rail-head"><h2>Change log</h2><button id="rail-toggle" class="ghost sm" title="Collapse change log" aria-label="Collapse change log" aria-expanded="true" aria-controls="log-feed">${ico.chevR}</button></div>
        ${d.log && d.log.length ? `<div class="log-feed">${d.log.map(r =>
          `<div class="log-row"><span class="log-date">${esc(r.date)}${r.time ? ` <span class="log-time">${esc(r.time)}</span>` : ""}</span><span class="log-who">${esc(r.who)}</span><span class="log-text">${fmt(r.change)}</span></div>`).join("")}</div>`
        : '<p class="empty">No change log entries yet.</p>'}
      </aside>
    </div>`;
    m.querySelectorAll(".vt-btn[data-view]").forEach(b => b.onclick = () => { detailView = b.dataset.view; paint(); });
    m.querySelectorAll(".sort-group .vt-btn").forEach(b => b.onclick = () => { artSort = b.dataset.sort; paint(); });
    const groupBtn = m.querySelector(".group-toggle .vt-btn");
    if(groupBtn) groupBtn.onclick = () => { artGroup = !artGroup; paint(); };
    m.querySelectorAll(".badges .badge[data-state]").forEach(b => b.onclick = () => {
      filter = filter === b.dataset.state ? null : b.dataset.state;
      paint();
    });
    m.querySelectorAll(".badges .badge[data-type]").forEach(b => b.onclick = () => {
      artTypeFilter = artTypeFilter === b.dataset.type ? null : b.dataset.type;
      paint();
    });
    m.querySelectorAll(".art-copy").forEach(el => el.onclick = ev => {
      ev.stopPropagation(); // the chip underneath opens the preview modal
      copyText(el.dataset.copy).then(() => {
        el.classList.add("copied");
        el.innerHTML = artIcoSvg.check;
        setTimeout(() => { el.classList.remove("copied"); el.innerHTML = artIcoSvg.copy; }, 1200);
      });
    });
    const railT = m.querySelector("#rail-toggle");
    if(railT) railT.onclick = () => { railOpen = false; lsSet("tracker.rail", "0"); paint(); };
    const railX = m.querySelector("#rail-expand");
    if(railX) railX.onclick = () => { railOpen = true; lsSet("tracker.rail", "1"); paint(); };
    const clr = m.querySelector(".badge-clear");
    if(clr) clr.onclick = () => { filter = null; paint(); };
    m.querySelectorAll(".art-chip").forEach(el => el.onclick = () => openArtifact(slug, arts[Number(el.dataset.idx)]));
    m.querySelector("#doc-vision").onclick = () => openDoc(slug, "vision");
    m.querySelector("#doc-autonomy").onclick = () => openDoc(slug, "autonomy");
    $("#refresh2").onclick = loadAll;
  };
  paint();
}

const DOC_LABEL = {vision: "Vision", autonomy: "Autonomy"};
let docState = null; // open document dialog state: {slug, kind, filename, exists, content, starter, editing, busy, draft}

// Safe markdown-lite for the owner docs: parse block structure on the raw text,
// escape each text chunk first, then add only our own block and inline tags.
// No raw HTML from a file ever reaches the DOM.
function mdDoc(src){
  const lines = String(src || "").replace(/\r\n?/g, "\n").split("\n");
  const inline = s => esc(s).replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>");
  const out = [];
  let list = null, para = [], quote = [];
  const flushPara = () => { if(para.length){ out.push(`<p>${para.map(inline).join("<br>")}</p>`); para = []; } };
  const flushList = () => { if(list){ out.push(`<ul>${list.map(li => `<li>${inline(li)}</li>`).join("")}</ul>`); list = null; } };
  const flushQuote = () => { if(quote.length){ out.push(`<blockquote>${quote.map(inline).join("<br>")}</blockquote>`); quote = []; } };
  const flush = () => { flushPara(); flushList(); flushQuote(); };
  for(const raw of lines){
    const line = raw.trim();
    if(!line){ flush(); continue; }
    let m;
    if((m = line.match(/^(#{1,3})\s+(.*)$/))){ flush(); out.push(`<h${m[1].length}>${inline(m[2])}</h${m[1].length}>`); continue; }
    if((m = line.match(/^[-*+]\s+(.*)$/))){ flushPara(); flushQuote(); (list = list || []).push(m[1]); continue; }
    if((m = line.match(/^>\s?(.*)$/))){ flushPara(); flushList(); quote.push(m[1]); continue; }
    if(/^-{3,}$/.test(line)){ flush(); out.push("<hr>"); continue; }
    flushList(); flushQuote(); para.push(line);
  }
  flush();
  return out.join("");
}

function docControls(){
  const editing = !!docState.editing;
  const exists = !!(docState.exists || docState.content);
  $("#doc-edit").hidden = editing || !exists;
  $("#doc-cancel").hidden = !editing;
  $("#doc-save").hidden = !editing;
  $("#doc-save").disabled = !!docState.busy;
}

function paintDoc(){
  const body = $("#doc-body");
  $("#doc-file").textContent = docState.filename || "";
  docControls();
  if(docState.editing){
    body.innerHTML = `<textarea id="doc-text" class="doc-edit" spellcheck="false" aria-label="${esc(DOC_LABEL[docState.kind] + " markdown")}"></textarea>`;
    const ta = $("#doc-text");
    ta.value = docState.draft || "";
    ta.focus();
    ta.addEventListener("keydown", e => {
      if((e.metaKey || e.ctrlKey) && e.key === "Enter"){ e.preventDefault(); saveDoc(); }
    });
    return;
  }
  if(docState.exists){
    body.innerHTML = `<div class="doc-view">${mdDoc(docState.content)}</div>`;
    return;
  }
  body.innerHTML = `<div class="doc-empty"><p class="empty">No ${esc(docState.filename || "file")} in this project yet.</p>
    <button id="doc-create" class="ghost">${ico.plus} Create from template</button></div>`;
  $("#doc-create").onclick = () => startDocEdit(true);
}

function startDocEdit(fromTemplate){
  if(!docState) return;
  docState.editing = true;
  docState.draft = fromTemplate ? (docState.starter || "") : docState.content;
  $("#doc-error").hidden = true;
  $("#doc-status").textContent = "";
  paintDoc();
}

async function openDoc(slug, kind){
  docState = {slug, kind, filename: "", exists: false, content: "", starter: "", editing: false, busy: false, draft: ""};
  $("#doc-title").textContent = DOC_LABEL[kind];
  $("#doc-file").textContent = "Loading…";
  $("#doc-status").textContent = "";
  $("#doc-error").hidden = true;
  $("#doc-body").innerHTML = '<p class="empty">Loading…</p>';
  $("#doc-dialog").showModal();
  try {
    const r = await api(`/api/projects/${encodeURIComponent(slug)}/docs/${kind}`);
    if(!docState) return; // the dialog was closed while the request was in flight
    docState.filename = r.filename || "";
    docState.exists = !!r.exists;
    docState.content = r.content || "";
    docState.starter = r.starter || "";
    paintDoc();
  } catch(e){
    if(!docState) return;
    $("#doc-file").textContent = "";
    $("#doc-body").innerHTML = `<p class="error">Could not load this document: ${esc(e.message)}</p>`;
  }
}

async function saveDoc(){
  if(!docState || docState.busy) return;
  const ta = $("#doc-text");
  const content = ta ? ta.value : "";
  docState.busy = true;
  docControls();
  $("#doc-status").textContent = "Saving…";
  $("#doc-error").hidden = true;
  try {
    const r = await post(`/api/projects/${encodeURIComponent(docState.slug)}/docs/${docState.kind}`, {content});
    docState.exists = true;
    docState.content = r.content ?? content;
    docState.filename = r.filename || docState.filename;
    docState.editing = false;
    docState.busy = false;
    docState.draft = "";
    $("#doc-status").textContent = "Saved";
    paintDoc();
  } catch(e){
    docState.busy = false;
    docControls();
    $("#doc-status").textContent = "";
    const err = $("#doc-error");
    err.textContent = "Could not save: " + e.message;
    err.hidden = false;
  }
}

function route(){
  const slug = location.hash.startsWith("#/") && location.hash.length > 2 ? decodeURIComponent(location.hash.slice(2)) : null;
  if(slug !== state.slug) detailView = "tasks"; // navigating to a different page starts on tasks
  state.slug = slug;
  renderSidebar();
  renderMain();
}

async function loadAll(){
  try {
    const data = await api("/api/projects");
    state.projects = data.projects;
    stamp();
    route();
  } catch(e){ $("#main").innerHTML = `<p class="error">Could not reach the tracker API: ${esc(e.message)}</p>`; }
}

$("#search").addEventListener("input", e => { state.query = e.target.value.trim(); renderSidebar(); if(!state.slug) renderMain(); });
$("#add-root").innerHTML = ico.plus;
const setNav = open => {
  document.documentElement.classList.toggle("nav-hidden", !open);
  $("#nav-toggle").setAttribute("aria-expanded", String(open));
  lsSet("tracker.nav", open ? "1" : "0");
};
$("#nav-toggle").onclick = () => setNav(false);
$("#nav-expand").onclick = () => setNav(true);
$("#roots-close").innerHTML = ico.x;
$("#artifact-close").innerHTML = ico.x;
$("#artifact-close").onclick = () => $("#artifact-dialog").close();
$("#artifact-dialog").addEventListener("close", () => { $("#artifact-body").innerHTML = ""; });
$("#doc-close").innerHTML = ico.x;
$("#doc-edit").innerHTML = ico.edit + " Edit";
$("#doc-edit").onclick = () => startDocEdit(false);
$("#doc-cancel").onclick = () => {
  if(!docState) return;
  docState.editing = false;
  docState.busy = false;
  $("#doc-error").hidden = true;
  $("#doc-status").textContent = "";
  paintDoc();
};
$("#doc-save").onclick = saveDoc;
$("#doc-close").onclick = () => $("#doc-dialog").close();
$("#doc-dialog").addEventListener("keydown", e => {
  if(e.key === "Escape"){ e.preventDefault(); $("#doc-dialog").close(); }
});
$("#doc-dialog").addEventListener("close", () => {
  if($("#doc-dialog").open) return; // reopened before this queued close event fired
  docState = null;
  $("#doc-body").innerHTML = "";
});
$("#theme-toggle").onclick = () => {
  const light = document.documentElement.classList.toggle("theme-light");
  try{ localStorage.setItem("tracker.theme", light ? "light" : "dark"); }catch(e){}
};

async function refreshRootsList(){
  const r = await api("/api/roots");
  const row = (p, removable) => `<div class="root-row"><span class="mono">${esc(p)}</span>${removable
    ? `<button class="rm" data-path="${esc(p)}" title="Remove">${ico.x}</button>` : '<span class="hint">via --add</span>'}</div>`;
  $("#roots-list").innerHTML =
    (r.saved.map(p => row(p, true)).join("") || '<p class="hint">No extra folders linked yet.</p>')
    + r.cli.map(p => row(p, false)).join("");
  $("#roots-list").querySelectorAll(".rm").forEach(b => b.onclick = async () => {
    try { await post("/api/roots/remove", {path: b.dataset.path}); await refreshRootsList(); loadAll(); }
    catch(e){ $("#roots-error").textContent = e.message; }
  });
}

$("#add-root").onclick = () => { $("#roots-error").textContent = ""; $("#root-path").value = ""; $("#roots-dialog").showModal(); refreshRootsList(); };
$("#roots-close").onclick = () => $("#roots-dialog").close();
$("#roots-form").onsubmit = async e => {
  e.preventDefault();
  $("#roots-error").textContent = "";
  try {
    await post("/api/roots/add", {path: $("#root-path").value.trim()});
    $("#root-path").value = "";
    await refreshRootsList();
    loadAll();
  } catch(err){ $("#roots-error").textContent = err.message; }
};

window.addEventListener("hashchange", route);
loadAll();
