(() => {
  "use strict";
  const D = JSON.parse(document.getElementById("data").textContent);
  const T = D.t;
  const repos = D.repos;
  const grid = document.getElementById("grid");
  const cards = Array.from(grid.children);
  const q = document.getElementById("q");
  const cat = document.getElementById("cat");
  const sort = document.getElementById("sort");
  const count = document.getElementById("count");
  const empty = document.getElementById("empty");
  const dlg = document.getElementById("detail");
  let opener = null;

  const fmt = (n) => String(Math.abs(n)).replace(/\B(?=(\d{3})+(?!\d))/g, T.thousands);
  const fold = (s) => (s || "").toLocaleLowerCase(document.documentElement.lang)
    .normalize("NFD").replace(/[̀-ͯ]/g, "");

  const index = repos.map((r) => fold([
    r.repo, r.what, r.when, r.scenario || "", r.usage || "", (r.topics || []).join(" "), r.language || "", T.cats[r.cat],
    r.rows.map((x) => x.join(" ")).join(" "),
  ].join(" ")));

  // Theme toggle: system preference unless the visitor picked one.
  const root = document.documentElement;
  const themeBtn = document.querySelector(".theme");
  const media = matchMedia("(prefers-color-scheme: dark)");
  const isDark = () => root.dataset.theme ? root.dataset.theme === "dark" : media.matches;
  const syncTheme = () => themeBtn.setAttribute("aria-pressed", String(isDark()));
  themeBtn.addEventListener("click", () => {
    root.dataset.theme = isDark() ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch (e) { /* storage unavailable */ }
    syncTheme();
  });
  media.addEventListener("change", syncTheme);
  syncTheme();

  // Filters, search and sort, mirrored in the URL so a view can be shared.
  const params = new URLSearchParams(location.search);
  if (params.has("q")) q.value = params.get("q");
  if (params.has("cat") && cat.querySelector(`option[value="${CSS.escape(params.get("cat"))}"]`)) cat.value = params.get("cat");
  if (params.has("sort") && sort.querySelector(`option[value="${CSS.escape(params.get("sort"))}"]`)) sort.value = params.get("sort");

  const sorters = {
    stars: (a, b) => b.stars - a.stars,
    gain: (a, b) => (b.gain ?? -Infinity) - (a.gain ?? -Infinity) || b.stars - a.stars,
    name: (a, b) => a.name.localeCompare(b.name, document.documentElement.lang, { sensitivity: "base" }),
  };

  function apply() {
    const terms = fold(q.value).split(/\s+/).filter(Boolean);
    const c = cat.value;
    let shown = 0;
    const order = repos.slice().sort(sorters[sort.value] || sorters.stars);
    const frag = document.createDocumentFragment();
    for (const r of order) {
      const el = cards[r.i];
      const ok = (!c || r.cat === c) && terms.every((t) => index[r.i].includes(t));
      el.hidden = !ok;
      if (ok) shown++;
      frag.appendChild(el);
    }
    grid.appendChild(frag);
    count.textContent = T.count.replace("{n}", shown);
    empty.hidden = shown !== 0;
    const p = new URLSearchParams();
    if (q.value.trim()) p.set("q", q.value.trim());
    if (c) p.set("cat", c);
    if (sort.value !== "stars") p.set("sort", sort.value);
    const s = p.toString();
    history.replaceState(null, "", s ? `?${s}` : location.pathname);
  }

  let timer;
  q.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(apply, 120); });
  cat.addEventListener("change", apply);
  sort.addEventListener("change", apply);
  document.getElementById("clear").addEventListener("click", () => {
    q.value = ""; cat.value = ""; sort.value = "stars"; apply(); q.focus();
  });
  if (q.value || cat.value || sort.value !== "stars") apply();

  // Detail dialog.
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  };

  // `kod` parçalarını <code> olarak gösterir (innerHTML kullanmadan).
  function rich(node, text) {
    node.replaceChildren(...text.split("`").map((part, k) => (k % 2 ? el("code", null, part) : document.createTextNode(part))));
  }

  function openDetail(i, from) {
    const r = repos[i];
    opener = from;
    $("d-owner").textContent = r.owner;
    $("d-title").textContent = r.name;
    $("d-cat").textContent = T.cats[r.cat];
    $("d-what").textContent = r.what;
    $("d-when").textContent = r.when;
    for (const key of ["scenario", "usage"]) {
      rich($("d-" + key), r[key] || "");
      $("d-" + key + "-sec").hidden = !r[key];
    }
    const meta = $("d-meta");
    meta.replaceChildren();
    meta.append(el("span", "stars", `★ ${fmt(r.stars)} ${T.stars}`));
    if (r.gain != null) {
      const g = el("span", "gain", `${r.gain >= 0 ? "+" : "−"}${fmt(r.gain)}`);
      g.title = T.gain_title;
      meta.append(g);
    } else if (D.hasPrev) {
      meta.append(el("span", "gain gain-new", T.new_entry));
    }
    if (r.language) meta.append(el("span", "lang", r.language));
    const rows = $("d-rows");
    rows.replaceChildren();
    for (const [part, purpose, example] of r.rows) {
      const tr = el("tr");
      const th = el("th", null, part);
      th.scope = "row";
      th.dataset.label = T.col_part;
      const td1 = el("td", null, purpose);
      td1.dataset.label = T.col_purpose;
      const td2 = el("td", null, example);
      td2.dataset.label = T.col_example;
      th.dir = "auto";
      td2.dir = "auto";
      tr.append(th, td1, td2);
      rows.append(tr);
    }
    const topics = $("d-topics");
    topics.replaceChildren(...(r.topics || []).map((t) => el("li", null, t)));
    $("d-topics-sec").hidden = !(r.topics || []).length;
    $("d-link").href = r.url;
    dlg.showModal();
    dlg.querySelector(".d-inner").scrollTop = 0;
    $("d-close").focus();
  }

  grid.addEventListener("click", (e) => {
    const card = e.target.closest(".card");
    if (!card || e.target.closest("a")) return;
    const btn = card.querySelector(".open");
    openDetail(Number(card.dataset.i), btn);
  });
  $("d-close").addEventListener("click", () => dlg.close());
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
  dlg.addEventListener("close", () => { if (opener) opener.focus(); opener = null; });
})();
