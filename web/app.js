/* Anime Review Studio — front end (no framework, no build step) */

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

const state = {
  shows: [],
  filter: "",
  selected: null,
  detail: null,
  tab: "library",
  builder: blankBuilder(),
  build: null,
  renamerTab: "media",
  renamerPlan: null,
  renamer: { folder: "", show: "", season: "1", language: "", mode: "solo", ost: "" },
  templates: { start: "1", count: "12", songs: "12" },
  explore: { query: "", searchResult: null, score: "", threshold: "1", scoreRows: null, review: "", groups: null },
};

/* ── helpers ─────────────────────────────────────────────────────────── */
function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function toast(message, isError = false) {
  const node = $("#toast");
  node.textContent = message;
  node.className = `toast show${isError ? " err" : ""}`;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (node.className = "toast"), 3600);
}

async function api(path, body) {
  const options = body === undefined
    ? {}
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const response = await fetch(path, options);
  return response.json();
}

function scoreChips(text) {
  const match = String(text || "").match(/\[([-\d.,\s]+)\]/);
  if (!match) return [];
  return match[1].split(",").map((n) => parseFloat(n)).filter((n) => !Number.isNaN(n));
}

function sparkline(values) {
  if (!values.length) return "";
  const width = 320, height = 42, pad = 3;
  const min = 0, max = 10;
  const step = values.length > 1 ? (width - pad * 2) / (values.length - 1) : 0;
  const points = values.map((v, i) => {
    const x = pad + i * step;
    const y = height - pad - ((v - min) / (max - min)) * (height - pad * 2);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  return `<svg class="spark" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none">
    <polyline points="${points.join(" ")}" fill="none" stroke="#8b5cf6" stroke-width="1.6" stroke-linejoin="round"/>
    <polyline points="${points.join(" ")} ${width - pad},${height} ${pad},${height}" fill="rgba(139,92,246,.10)" stroke="none"/>
  </svg>`;
}

function copyText(text) {
  navigator.clipboard.writeText(text).then(
    () => toast("Copied to clipboard."),
    () => toast("Copy failed. Select the text and copy it.", true)
  );
}

/* ── library ─────────────────────────────────────────────────────────── */
async function loadLibrary() {
  const data = await api("/api/library");
  state.shows = data.shows || [];
  $("#lib-count").textContent = `${state.shows.length} shows`;
  $("#brand-sub").textContent = `${state.shows.length} shows · ${state.shows.reduce((n, s) => n + (s.episodes || 0), 0)} episodes`;
  renderSidebar();
}

function renderSidebar() {
  const needle = state.filter.trim().toLowerCase();
  const rows = state.shows
    .filter((s) => !needle || s.name.toLowerCase().includes(needle))
    .slice(0, 400);
  $("#sidebar-list").innerHTML = `
    <input class="lib-search" type="text" placeholder="Filter shows…" value="${esc(state.filter)}" data-libfilter />
    ${rows.map((s) => `
      <div class="show-row ${s.name === state.selected ? "active" : ""} ${s.dropped ? "dropped" : ""}" data-show="${esc(s.name)}">
        <span class="name">${esc(s.name)}</span>
        <span class="badge">${s.score != null ? s.score.toFixed(2) : "—"}</span>
      </div>`).join("") || `<div class="empty">No match.</div>`}
  `;
  const input = $("[data-libfilter]");
  input.addEventListener("input", (event) => {
    state.filter = event.target.value;
    const pos = event.target.selectionStart;
    renderSidebar();
    const again = $("[data-libfilter]");
    again.focus();
    again.setSelectionRange(pos, pos);
  });
  $$(".show-row").forEach((row) =>
    row.addEventListener("click", () => openShow(row.dataset.show))
  );
}

async function openShow(name) {
  state.selected = name;
  setTab("library");
  renderSidebar();
  const data = await api(`/api/show?name=${encodeURIComponent(name)}`);
  if (!data.ok) {
    toast(data.error, true);
    return;
  }
  state.detail = data;
  render();
}

/* ── shell ───────────────────────────────────────────────────────────── */
function setTab(tab) {
  state.tab = tab;
  $$("#nav .nav-item").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  render();
}

function render() {
  const main = $("#main");
  if (state.tab === "library") main.innerHTML = viewLibrary();
  if (state.tab === "builder") main.innerHTML = viewBuilder();
  if (state.tab === "explore") main.innerHTML = viewExplore();
  if (state.tab === "renamer") main.innerHTML = viewRenamer();
  if (state.tab === "templates") main.innerHTML = viewTemplates();
  wire();
}

/* ── library view ────────────────────────────────────────────────────── */
function viewLibrary() {
  if (!state.detail) {
    const total = state.shows.reduce((n, s) => n + (s.episodes || 0), 0);
    const scored = state.shows.filter((s) => s.score != null);
    const best = [...scored].sort((a, b) => b.score - a.score).slice(0, 5);
    return `
      <div class="page-head">
        <div>
          <h2>Library</h2>
          <p>${state.shows.length} shows · ${total} episodes · imported from Anime.txt</p>
        </div>
        <button class="ghost" data-action="export">Export legacy table</button>
      </div>
      <div class="grid stats">
        ${stat("Shows", state.shows.length)}
        ${stat("Episodes", total)}
        ${stat("Average score", (scored.reduce((n, s) => n + s.score, 0) / (scored.length || 1)).toFixed(2))}
        ${stat("Dropped", state.shows.filter((s) => s.dropped).length)}
      </div>
      <div class="card">
        <div class="card-head"><h3>Top rated</h3></div>
        <table class="grid">
          <thead><tr><th>Show</th><th>Score</th><th>Installments</th><th>Episodes</th></tr></thead>
          <tbody>${best.map((s) => `
            <tr data-show="${esc(s.name)}" style="cursor:pointer">
              <td>${esc(s.name)}</td><td class="num">${s.score.toFixed(2)}</td>
              <td class="num">${s.installments}</td><td class="num">${s.episodes}</td>
            </tr>`).join("")}</tbody>
        </table>
      </div>
      <div class="card"><div class="empty">Pick a show on the left to read its review.</div></div>`;
  }

  const { show, views } = state.detail;
  const dropped = show.name.toUpperCase().includes("DROPPED");
  const episodes = show.installments.filter((i) => i.name !== "Average").reduce((n, i) => n + Number(i.episodes || 0), 0);
  return `
    <div class="page-head">
      <div class="detail-head">
        <div class="rating-badge">${esc(show.rating || "—")}</div>
        <div>
          <h2>${esc(show.name)}</h2>
          <div class="chips" style="margin-top:8px">
            ${dropped ? `<span class="pill bad">Dropped</span>` : ""}
            <span class="pill">${episodes} episodes</span>
            <span class="pill">${show.installments.length - 1} installments</span>
          </div>
        </div>
      </div>
      <div class="row">
        <button class="ghost small" data-action="copy-show">Copy full review</button>
      </div>
    </div>
    ${show.installments.map((inst, index) => {
      const view = views[index] || {};
      const chips = scoreChips(inst.ratings);
      return `<div class="card inst-card ${inst.name === "Average" ? "avg" : ""}">
        <header>
          <h3>${esc(inst.name)}</h3>
          <span class="pill score">${esc(inst.score || "—")}</span>
          <span class="pill">${esc(inst.episodes)} ep</span>
          ${useful(inst.nine_plus) ? `<span class="pill good">9+: ${esc(inst.nine_plus)}</span>` : ""}
          ${useful(inst.ten) ? `<span class="pill good">10/10: ${esc(inst.ten)}</span>` : ""}
        </header>
        ${chips.length ? sparkline(chips) : ""}
        ${inst.ratings && chips.length ? `<p class="hint" style="margin:4px 0 12px">${esc(inst.ratings.split("\n")[0].slice(0, 160))}</p>` : ""}
        <dl class="kv">
          ${view.review ? `<dt>Review</dt><dd class="review-block wrap-para">${esc(view.review)}</dd>` : ""}
          ${view.music && view.music.length ? `<dt>Music</dt><dd>${view.music.map((m) => esc(m)).join("<br>")}</dd>` : ""}
          ${view.arcs ? `<dt>Arcs</dt><dd class="review-block wrap-para">${esc(view.arcs)}</dd>` : ""}
          ${view.scenes ? `<dt>Scenes</dt><dd>${esc(view.scenes)}</dd>` : ""}
          ${view.history ? `<dt>History</dt><dd>${esc(view.history)}</dd>` : ""}
        </dl>
      </div>`;
    }).join("")}`;
}

function useful(value) {
  const text = String(value ?? "").trim();
  return text !== "" && text !== "[]" && text !== "None" && text !== "N/A";
}

function stat(label, value) {
  return `<div class="stat"><div class="k">${label}</div><div class="v">${value}</div></div>`;
}

/* ── builder ─────────────────────────────────────────────────────────── */
function blankBuilder() {
  return {
    name: "", scores: "", scenes: "", finalScore: "", averageReview: "",
    showMvp: "", arcRanking: "",
    music: { composers: "", total: "" },
    installments: [blankInstallment()],
    compareScore: "", compareThreshold: "1",
  };
}

function blankInstallment() {
  return {
    episodes: 12, type: "Season", officialScore: "", review: "", rewatches: "",
    music: { worthy: "n", lines: "" },
    watch: { start: "", end: "", previous: [] },
    arcs: [],
  };
}

function setDeep(path, value) {
  const keys = path.split(".");
  let node = state.builder;
  for (let i = 0; i < keys.length - 1; i += 1) node = node[keys[i]];
  node[keys[keys.length - 1]] = value;
}

const BIND = (path) => `data-bind="${path}"`;

function inputField(label, path, value, placeholder = "", type = "text") {
  return `<label class="field"><span>${label}</span>
    <input type="${type}" ${BIND(path)} value="${esc(value)}" placeholder="${esc(placeholder)}" /></label>`;
}

function textField(label, path, value, placeholder = "", rows = 4) {
  return `<label class="field"><span>${label}</span>
    <textarea rows="${rows}" ${BIND(path)} placeholder="${esc(placeholder)}">${esc(value)}</textarea></label>`;
}

function viewBuilder() {
  const b = state.builder;
  return `
    <div class="page-head">
      <div><h2>New review</h2><p>Paste episode scores, fill the installments, get the finished table.</p></div>
      <button class="ghost small" data-action="reset-builder">Start over</button>
    </div>
    <div class="builder-grid">
      <div class="grid">
        <div class="card">
          <div class="card-head"><h3>Show</h3></div>
          <div class="grid two">
            ${inputField("Anime name", "name", b.name, "e.g. In/Spectre")}
            ${inputField("Overall rating (optional)", "finalScore", b.finalScore, "defaults to the weighted average")}
          </div>
          <div style="margin-top:12px">
            ${textField("Episode scores", "scores", b.scores, "7.5, 7.5, 8, 9, 6.25, …", 4)}
            <p class="hint" id="score-count" style="margin-top:6px">${scoreCountHint(b.scores)}</p>
          </div>
          <div style="margin-top:12px">
            ${textField("Favourite scenes", "scenes", b.scenes, "s1e1 - 13:47 {A+}, s1e12 - 33:21 {S}, mov1e1 - 05:00 {A}", 3)}
            <p class="hint" style="margin-top:6px">Format: s/p/ova/mov + season + episode - time {note}. Notes marked X are left out of the clean list.</p>
          </div>
        </div>

        <div class="card">
          <div class="card-head"><h3>Installments</h3>
            <button class="small primary" data-action="add-inst">+ Add installment</button>
          </div>
          ${b.installments.map((inst, i) => installmentEditor(inst, i)).join("")}
        </div>

        <div class="card">
          <div class="card-head"><h3>Music</h3></div>
          <div class="grid two">
            ${inputField("Composers", "music.composers", b.music.composers, "Name (OP1), Name (OST1)…")}
            ${inputField("Total OPs + OSTs + EDs", "music.total", b.music.total, "0", "number")}
          </div>
          <div class="grid two" style="margin-top:12px">
            ${textField("Arc ranking (one per line)", "arcRanking", b.arcRanking, "Land of Waves [6 - 19]", 4)}
            ${inputField("MVP of the show", "showMvp", b.showMvp, "e.g. Kakashi")}
          </div>
        </div>

        <div class="card">
          <div class="card-head"><h3>Average review</h3>
            <div class="row">
              <button class="ghost small" data-action="avg-template">Insert template</button>
              <button class="ghost small" data-action="compare-review">Compare with library</button>
            </div>
          </div>
          ${textField("Category review", "averageReview", b.averageReview, "=== Season 1 ===\nMain: 7.0 / 10 …", 8)}
          <div id="compare-out" style="margin-top:10px"></div>
        </div>
      </div>

      <div class="builder-side">
        <div class="card">
          <div class="card-head"><h3>Build</h3></div>
          <button class="primary" style="width:100%" data-action="build">Generate table</button>
          <div id="build-summary" style="margin-top:12px">${state.build ? summaryHtml(state.build) : `<p class="hint">The summary appears after a build.</p>`}</div>
        </div>
        <div class="card">
          <div class="card-head"><h3>Similar scores</h3></div>
          <div class="mini-grid">
            ${inputField("Score", "compareScore", b.compareScore, "7.5")}
            ${inputField("± range", "compareThreshold", b.compareThreshold, "1", "number")}
          </div>
          <button class="small" style="margin-top:10px" data-action="compare-score">Find shows</button>
          <div id="score-out" style="margin-top:10px"></div>
        </div>
      </div>
    </div>
    <div id="build-output">${state.build ? buildOutput(state.build) : ""}</div>`;
}

function scoreCountHint(text) {
  const count = String(text || "").split(/[,\n;]+/).map((s) => s.trim()).filter(Boolean).length;
  return `${count} scores detected.`;
}

function installmentEditor(inst, index) {
  return `<div class="inst-editor">
    <div class="top">
      <strong>Installment ${index + 1}</strong>
      ${state.builder.installments.length > 1 ? `<button class="small danger" data-action="remove-inst" data-index="${index}">Remove</button>` : ""}
    </div>
    <div class="mini-grid">
      ${inputField("Episodes", `installments.${index}.episodes`, inst.episodes, "12", "number")}
      ${inputField("Type", `installments.${index}.type`, inst.type, "Season / Season 2 Part 1 / OVA / Movie")}
      ${inputField("Official score", `installments.${index}.officialScore`, inst.officialScore, "defaults to the average")}
      ${inputField("Rewatches", `installments.${index}.rewatches`, inst.rewatches, "0", "number")}
    </div>

    <div class="mini-grid" style="margin-top:10px">
      <label class="field"><span>Music worth it?</span>
        <select ${BIND(`installments.${index}.music.worthy`)}>
          <option value="n" ${inst.music.worthy === "n" ? "selected" : ""}>No</option>
          <option value="y" ${inst.music.worthy === "y" ? "selected" : ""}>Yes</option>
        </select>
      </label>
      ${textField("Music lines", `installments.${index}.music.lines`, inst.music.lines, "OST 1 : Awakening - 8.0/10\nEnding 1 : Wind - 9.75/10", 3)}
    </div>

    <div style="margin-top:10px">
      ${textField("Review", `installments.${index}.review`, inst.review, "Review text. Lines that start with mvp or asps feed the tables.", 5)}
    </div>

    <details class="section">
      <summary>Watch history</summary>
      <div class="mini-grid">
        ${inputField("Start date", `installments.${index}.watch.start`, inst.watch.start, "13/12/2024")}
        ${inputField("End date", `installments.${index}.watch.end`, inst.watch.end, "20/12/2024")}
      </div>
      <div style="margin-top:8px">
        <div class="row"><span class="hint">Earlier watches (score + date)</span>
          <button class="small" data-action="add-watch" data-index="${index}">+ Watch</button>
        </div>
        ${inst.watch.previous.map((w, wi) => `
          <div class="mini-grid" style="margin-top:8px">
            ${inputField("Score", `installments.${index}.watch.previous.${wi}.score`, w.score, "9.0")}
            ${inputField("Date", `installments.${index}.watch.previous.${wi}.date`, w.date, "13/12/2020")}
            <button class="small danger" data-action="remove-watch" data-index="${index}" data-watch="${wi}">Remove</button>
          </div>`).join("")}
      </div>
    </details>

    <details class="section">
      <summary>Arcs</summary>
      ${inst.arcs.map((arc, ai) => `
        <div class="arc-row">
          <div class="mini-grid">
            ${inputField("Name", `installments.${index}.arcs.${ai}.name`, arc.name, "Land of Waves")}
            ${inputField("First episode", `installments.${index}.arcs.${ai}.start`, arc.start, "6", "number")}
            ${inputField("Last episode", `installments.${index}.arcs.${ai}.end`, arc.end, "19", "number")}
            ${inputField("Official score", `installments.${index}.arcs.${ai}.rating`, arc.rating, "defaults to the average")}
            ${inputField("MVP", `installments.${index}.arcs.${ai}.mvp`, arc.mvp, "Haku")}
          </div>
          ${textField("Arc review", `installments.${index}.arcs.${ai}.review`, arc.review, "", 3)}
          <button class="small danger" data-action="remove-arc" data-index="${index}" data-arc="${ai}">Remove arc</button>
        </div>`).join("")}
      <button class="small" style="margin-top:10px" data-action="add-arc" data-index="${index}">+ Add arc</button>
    </details>
  </div>`;
}

function summaryHtml(build) {
  const s = build.summary;
  return `<div class="grid stats" style="grid-template-columns:1fr 1fr">
      ${stat("Final", s.finalScore)}
      ${stat("Weighted", s.weightedAverage)}
      ${stat("Episodes", s.episodes)}
      ${stat("Deviation", `±${s.deviation}`)}
      ${stat("9+ episodes", s.ninePlus)}
      ${stat("Perfect", s.perfect)}
    </div>
    ${build.warnings.length ? `<div class="warn-list" style="margin-top:10px">${build.warnings.map((w) => `<div>${esc(w)}</div>`).join("")}</div>` : ""}`;
}

function buildOutput(build) {
  return `<div class="card" style="margin-top:16px">
      <div class="card-head">
        <h3>Result — ${esc(build.show.name)}</h3>
        <div class="row">
          <button class="small" data-action="copy-table">Copy table</button>
          <button class="small" data-action="download-table">Download .txt</button>
          <button class="small primary" data-action="save-show">Save to library</button>
        </div>
      </div>
      ${build.warnings.length ? `<div class="warn-list" style="margin-bottom:10px">${build.warnings.map((w) => `<div>${esc(w)}</div>`).join("")}</div>` : ""}
      <pre>${esc(build.table)}</pre>
      ${build.formattedScenes.length ? `<details class="section"><summary>Readable scenes (${build.formattedScenes.length})</summary><pre>${esc(build.formattedScenes.join("\n"))}</pre></details>` : ""}
      ${build.categoryTables.length ? `<details class="section"><summary>Episode category tables</summary>${build.categoryTables.map((t) => `<p class="hint" style="margin:10px 0 4px">${esc(t.label)}</p><pre>${esc(t.text)}</pre>`).join("")}</details>` : ""}
    </div>`;
}

/* ── explore ─────────────────────────────────────────────────────────── */
function viewExplore() {
  const e = state.explore;
  return `
    <div class="page-head"><div><h2>Explore</h2><p>Search the library and compare scores with past reviews.</p></div></div>
    <div class="grid two">
      <div class="card">
        <div class="card-head"><h3>Search</h3></div>
        <input type="text" data-explore="query" value="${esc(e.query)}" placeholder="In/Spectre; Season 1; Review" />
        <p class="hint" style="margin-top:6px">Syntax: Series; Installment; Header. Headers: Review, Music, Score, Arcs, History, Favourite Scenes…</p>
        <button class="primary small" style="margin-top:10px" data-action="run-search">Search</button>
        ${e.searchResult ? `<pre style="margin-top:12px">${esc(e.searchResult.text || e.searchResult.error)}</pre>` : ""}
      </div>

      <div class="card">
        <div class="card-head"><h3>Score comparator</h3></div>
        <div class="mini-grid">
          <label class="field"><span>Score</span><input type="text" data-explore="score" value="${esc(e.score)}" placeholder="7.5" /></label>
          <label class="field"><span>± range</span><input type="text" data-explore="threshold" value="${esc(e.threshold)}" placeholder="1" /></label>
        </div>
        <button class="primary small" style="margin-top:10px" data-action="explore-score">Find</button>
        ${e.scoreRows ? renderScoreRows(e.scoreRows) : ""}
      </div>
    </div>

    <div class="card">
      <div class="card-head"><h3>Review comparison</h3>
        <span class="hint">category scores within ±1 of a past review</span>
      </div>
      <textarea rows="6" data-explore="review" placeholder="=== Season 1 ===&#10;Main: 7.0 / 10&#10;Story / Plot: 8.0 / 10">${esc(e.review)}</textarea>
      <div class="row" style="margin-top:10px">
        <button class="primary small" data-action="explore-review">Compare</button>
        <div class="legend" id="pillar-legend"></div>
      </div>
      <div style="margin-top:12px">${e.groups ? renderGroups(e.groups) : ""}</div>
    </div>`;
}

function renderScoreRows(rows) {
  if (!rows.length) return `<div class="empty">Nothing within that range.</div>`;
  return `<table class="grid" style="margin-top:12px">
    <thead><tr><th>Show</th><th>Installment</th><th>Score</th><th>Δ</th></tr></thead>
    <tbody>${rows.map((r) => `
      <tr>
        <td>${esc(r.show)}</td><td>${esc(r.installment)}</td>
        <td class="num">${r.score.toFixed(2)}</td>
        <td class="num delta ${r.delta > 0 ? "up" : r.delta < 0 ? "down" : "same"}">${r.delta > 0 ? "+" : ""}${r.delta.toFixed(2)}</td>
      </tr>`).join("")}</tbody>
  </table>`;
}

function renderGroups(groups) {
  if (!groups.length) return `<div class="empty">No overlaps found.</div>`;
  return groups.map((g) => `
    <div class="match-group">
      <header><strong>${esc(g.show)}</strong><span class="pill">${esc(g.season)}</span></header>
      <div class="match-items">${g.items.map((i) => `
        <div class="match-item">
          <span class="cat">${i.pillar ? `<i class="pillar-dot" style="background:${esc(i.pillar)}"></i>` : `<i class="pillar-dot" style="background:#3a4459"></i>`}${esc(i.category)}</span>
          <span class="tiny muted">${i.stored} → <b>${i.new}</b>
            <span class="delta ${i.direction}">${i.delta > 0 ? "+" : ""}${i.delta}</span></span>
        </div>`).join("")}</div>
    </div>`).join("");
}

/* ── renamer ─────────────────────────────────────────────────────────── */
function viewRenamer() {
  const plan = state.renamerPlan;
  return `
    <div class="page-head"><div><h2>Renamer</h2><p>Preview first, then apply. Nothing moves until you press Apply.</p></div></div>
    <div class="tabbar">
      <button class="${state.renamerTab === "media" ? "active" : ""}" data-rename-tab="media">Episodes</button>
      <button class="${state.renamerTab === "music" ? "active" : ""}" data-rename-tab="music">Music</button>
    </div>
    ${state.renamerTab === "media" ? `
      <div class="card">
        <div class="card-head"><h3>Episodes and subtitles</h3></div>
        <div class="mini-grid">
          ${renField("folder", "Folder", "/media/Show/Season 1")}
          ${renField("show", "Show name", "Goblin Slayer")}
          ${renField("season", "Season", "1", "1", "number")}
          ${renField("language", "Subtitle language", "English")}
        </div>
        <div class="row" style="margin-top:12px">
          <button class="primary small" data-action="plan-media">Preview</button>
          <button class="small" data-action="apply-media">Apply</button>
        </div>
        <p class="hint" style="margin-top:8px">Result: <code>Show [1x01].mkv</code> and <code>[English] Show [1x01].srt</code>.</p>
      </div>` : `
      <div class="card">
        <div class="card-head"><h3>Music tracks</h3></div>
        <div class="mini-grid">
          ${renField("folder", "Folder", "/music/Album")}
          <label class="field"><span>Mode</span>
            <select data-ren="mode">
              <option value="solo" ${state.renamer.mode === "solo" ? "selected" : ""}>Solo Mission — pair by OST-list order</option>
              <option value="coop" ${state.renamer.mode === "coop" ? "selected" : ""}>Co-op Replay — pair by leading number in the file name</option>
            </select>
          </label>
        </div>
        <div style="margin-top:12px">
          <label class="field"><span>OST list</span>
            <textarea rows="6" data-ren="ost" placeholder="OST 3 : Title - 7.75/10">${esc(state.renamer.ost)}</textarea>
          </label>
        </div>
        <div class="row" style="margin-top:12px">
          <button class="primary small" data-action="plan-music">Preview</button>
          <button class="small" data-action="apply-music">Apply</button>
        </div>
        <p class="hint" style="margin-top:8px">New names look like <code>[7.75] Title, #03.flac</code>.</p>
      </div>`}
    <div class="card" id="plan-card" style="margin-top:14px">${plan ? planHtml(plan) : `<div class="empty">No plan yet.</div>`}</div>`;
}

function renField(key, label, placeholder, value = "", type = "text") {
  return `<label class="field"><span>${label}</span>
    <input type="${type}" data-ren="${key}" value="${esc(value)}" data-value="${esc(state.renamer[key])}" placeholder="${esc(placeholder)}" /></label>`;
}

function planHtml(plan) {
  const warnings = (plan.warnings || []).map((w) => `<div>${esc(w)}</div>`).join("");
  const pairs = (plan.pairs || []).map((p) => `
    <div class="rename-pair"><span class="old" title="${esc(p.old)}">${esc(p.old)}</span><span class="muted">→</span><span class="new" title="${esc(p.new)}">${esc(p.new)}</span></div>`).join("");
  const result = plan.result ? `
    <p class="tiny" style="margin-top:10px">Renamed: ${plan.result.renamed.length} · skipped: ${plan.result.skipped.length} · errors: ${plan.result.errors.length}</p>` : "";
  return `
    <div class="card-head"><h3>${plan.count || 0} file(s)</h3>${state.renamerTab === "media" ? "" : ""}</div>
    ${warnings ? `<div class="warn-list" style="margin-bottom:10px">${warnings}</div>` : ""}
    ${pairs || `<div class="empty">No matching files.</div>`}
    ${result}`;
}

/* ── templates ───────────────────────────────────────────────────────── */
function tplField(key, label) {
  return `<label class="field"><span>${label}</span>
    <input type="number" data-tpl="${key}" value="${esc(state.templates[key])}" /></label>`;
}

function viewTemplates() {
  return `
    <div class="page-head"><div><h2>Templates</h2><p>Paste-ready blocks for writing a review.</p></div></div>
    <div class="card">
      <div class="card-head"><h3>Generate</h3></div>
      <div class="mini-grid">
        ${tplField("start", "First episode")}
        ${tplField("count", "Episode count")}
        ${tplField("songs", "Song count")}
      </div>
      <button class="primary small" style="margin-top:12px" data-action="make-templates">Generate</button>
    </div>
    <div class="card" id="templates-out"><div class="empty">Nothing generated yet.</div></div>`;
}

/* ── wiring ──────────────────────────────────────────────────────────── */
function wire() {
  // sidebar filter handled in renderSidebar; show rows in tables
  $$("tr[data-show]").forEach((row) => row.addEventListener("click", () => openShow(row.dataset.show)));

  // bindable inputs
  $$("[data-bind]").forEach((element) => {
    const path = element.dataset.bind;
    const handler = () => setDeep(path, element.value);
    element.addEventListener("input", handler);
    element.addEventListener("change", handler);
  });

  const scores = $('[data-bind="scores"]');
  if (scores) scores.addEventListener("input", () => {
    const hint = $("#score-count");
    if (hint) hint.textContent = scoreCountHint(scores.value);
  });

  $$("[data-explore]").forEach((element) => {
    element.addEventListener("input", () => (state.explore[element.dataset.explore] = element.value));
  });

  $$("[data-rename-tab]").forEach((button) =>
    button.addEventListener("click", () => {
      state.renamerTab = button.dataset.renameTab;
      state.renamerPlan = null;
      render();
    })
  );

  $$("[data-ren]").forEach((element) => {
    if (element.dataset.value !== undefined) element.value = element.dataset.value;
    element.addEventListener("input", () => (state.renamer[element.dataset.ren] = element.value));
    element.addEventListener("change", () => (state.renamer[element.dataset.ren] = element.value));
  });

  $$("[data-tpl]").forEach((element) => {
    element.addEventListener("input", () => (state.templates[element.dataset.tpl] = element.value));
  });

  const legend = $("#pillar-legend");
  if (legend) fillLegend(legend);

  $$("[data-action]").forEach((button) => button.addEventListener("click", () => act(button)));
}

async function fillLegend(node) {
  const data = await api("/api/legend");
  const items = data.items || [];
  node.innerHTML = items.map((i) => `<span><i class="pillar-dot" style="background:${esc(i.hex)}"></i>${esc(i.label)}</span>`).join("");
}

/* ── actions ─────────────────────────────────────────────────────────── */
async function act(button) {
  const action = button.dataset.action;
  const index = Number(button.dataset.index);

  if (action === "add-inst") {
    state.builder.installments.push(blankInstallment());
    render();
  } else if (action === "remove-inst") {
    state.builder.installments.splice(index, 1);
    render();
  } else if (action === "add-arc") {
    state.builder.installments[index].arcs.push({ name: "", start: "", end: "", rating: "", mvp: "", review: "" });
    render();
  } else if (action === "remove-arc") {
    state.builder.installments[index].arcs.splice(Number(button.dataset.arc), 1);
    render();
  } else if (action === "add-watch") {
    state.builder.installments[index].watch.previous.push({ score: "", date: "" });
    render();
  } else if (action === "remove-watch") {
    state.builder.installments[index].watch.previous.splice(Number(button.dataset.watch), 1);
    render();
  } else if (action === "reset-builder") {
    state.builder = blankBuilder();
    state.build = null;
    render();
  } else if (action === "build") {
    await runBuild();
  } else if (action === "save-show") {
    if (!state.build) return;
    const result = await api("/api/show/save", { show: state.build.show });
    if (result.ok) {
      toast(`Saved ${state.build.show.name}.`);
      await loadLibrary();
    } else toast(result.error, true);
  } else if (action === "copy-table") {
    copyText(state.build.table);
  } else if (action === "download-table") {
    const blob = new Blob([`NAME: ${state.build.show.name}\nRATING: ${state.build.show.rating}\n${state.build.table}\n`], { type: "text/plain" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `${state.build.show.name.replaceAll(/[\\/:]/g, "-")}.txt`;
    link.click();
    URL.revokeObjectURL(link.href);
  } else if (action === "avg-template") {
    state.builder.averageReview = "=== Season 1 ===\n" + [
      "Main", "Story / Plot", "Non-Plot", "Humor", "Fan-service Toleration", "Dialogue",
      "World-building", "Characters", "Visuals", "Sound", "Enjoyment",
    ].map((c) => `${c}: `).join("\n");
    render();
  } else if (action === "compare-review") {
    await compareBuilderReview();
  } else if (action === "compare-score") {
    await compareBuilderScore();
  } else if (action === "run-search") {
    const result = await api("/api/search", { query: state.explore.query });
    state.explore.searchResult = result;
    render();
  } else if (action === "explore-score") {
    const score = Number(String(state.explore.score).replace(",", "."));
    if (Number.isNaN(score)) return toast("Enter a numeric score.", true);
    const query = new URLSearchParams({ score: String(score), threshold: String(Number(state.explore.threshold) || 1) });
    const result = await api(`/api/compare?${query}`);
    state.explore.scoreRows = result.rows || [];
    render();
  } else if (action === "explore-review") {
    const result = await api("/api/compare-review", { text: state.explore.review, tolerance: 1 });
    if (!result.ok) return toast(result.error, true);
    state.explore.groups = result.groups;
    render();
  } else if (action === "plan-media" || action === "apply-media") {
    await runMedia(action === "apply-media");
  } else if (action === "plan-music" || action === "apply-music") {
    await runMusic(action === "apply-music");
  } else if (action === "make-templates") {
    const params = {
      start: Number(state.templates.start) || 1,
      count: Number(state.templates.count) || 12,
      songs: Number(state.templates.songs) || 12,
    };
    const result = await api("/api/templates", params);
    $("#templates-out").innerHTML = `
      ${templateBlock("Episode blocks", result.episodes)}
      ${templateBlock("Average review", result.averageReview)}
      ${templateBlock("Song list", result.songs)}`;
    $$("[data-copy]").forEach((b) => b.addEventListener("click", () => copyText(b.dataset.copy)));
  } else if (action === "copy-show") {
    copyText($(".main").innerText);
  } else if (action === "export") {
    const result = await api("/api/export");
    const blob = new Blob([result.text], { type: "text/plain" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "anime-legacy-export.txt";
    link.click();
    URL.revokeObjectURL(link.href);
  }
}

function templateBlock(title, text) {
  return `<div class="card" style="margin-top:12px">
    <div class="card-head"><h3>${esc(title)}</h3><button class="small" data-copy="${esc(text)}">Copy</button></div>
    <pre>${esc(text)}</pre></div>`;
}

async function runBuild() {
  const payload = { ...state.builder, scores: state.builder.scores };
  const result = await api("/api/build", payload);
  if (!result.ok) return toast(result.error || "Build failed.", true);
  state.build = result;
  render();
  $("#build-output")?.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function compareBuilderReview() {
  const out = $("#compare-out");
  const result = await api("/api/compare-review", { text: state.builder.averageReview, tolerance: 1 });
  if (!result.ok) {
    out.innerHTML = `<div class="warn-list"><div>${esc(result.error)}</div></div>`;
    return;
  }
  out.innerHTML = `<div class="card-head"><h3>${result.count} match(es)</h3></div>${renderGroups(result.groups.slice(0, 6))}`;
}

async function compareBuilderScore() {
  const out = $("#score-out");
  const score = Number(String(state.builder.compareScore).replace(",", "."));
  if (Number.isNaN(score)) {
    out.innerHTML = `<div class="warn-list"><div>Enter a numeric score.</div></div>`;
    return;
  }
  const threshold = Number(state.builder.compareThreshold) || 1;
  const result = await api(`/api/compare?${new URLSearchParams({ score: String(score), threshold: String(threshold) })}`);
  out.innerHTML = renderScoreRows(result.rows || []);
}

async function runMedia(apply) {
  const body = {
    folder: state.renamer.folder,
    show: state.renamer.show,
    season: Number(state.renamer.season) || 1,
    language: state.renamer.language,
    apply,
  };
  const result = await api("/api/renamer/media", body);
  if (!result.ok) return toast(result.error, true);
  state.renamerPlan = result;
  render();
}

async function runMusic(apply) {
  const body = {
    folder: state.renamer.folder,
    mode: state.renamer.mode,
    ost: state.renamer.ost,
    apply,
  };
  const result = await api("/api/renamer/music", body);
  if (!result.ok) return toast(result.error, true);
  state.renamerPlan = result;
  render();
}

/* ── boot ────────────────────────────────────────────────────────────── */
$("#nav").addEventListener("click", (event) => {
  const button = event.target.closest(".nav-item");
  if (button) setTab(button.dataset.tab);
});

$("#reimport").addEventListener("click", async () => {
  if (!confirm("Read Anime.txt again and replace the saved library?")) return;
  const result = await api("/api/import", {});
  if (!result.ok) return toast(result.error, true);
  toast(`Imported ${result.imported} shows.`);
  state.detail = null;
  state.selected = null;
  await loadLibrary();
  render();
});

loadLibrary().then(() => {
  if (state.shows.length) openShow(state.shows[0].name);
  else render();
});
