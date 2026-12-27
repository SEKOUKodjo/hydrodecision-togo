// Navigation, langue (FR/EN) et theme (clair/sombre) - HydroDecision Togo
(function () {
  const store = {
    get: (k, d) => { try { return localStorage.getItem(k) || d; } catch (e) { return d; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} },
  };
  let lang = store.get("sad_lang", "fr");
  let theme = store.get("sad_theme", "light");
  let page = "accueil";


  // ---------------- Highcharts : rendu, langue, texte central des anneaux
  window.hcRender = function (id, opts, lg) {
    if (!window.Highcharts) return;
    Highcharts.charts.forEach((c, i) => { if (c && !document.body.contains(c.renderTo)) { c.destroy(); } });
    Highcharts.setOptions({ lang: lg === "fr" ? {
      decimalPoint: ",", thousandsSep: " ", downloadPNG: "Télécharger en PNG", downloadJPEG: "Télécharger en JPEG",
      downloadSVG: "Télécharger en SVG", contextButtonTitle: "Exporter le graphique", noData: "Aucune donnée" } : {
      decimalPoint: ".", thousandsSep: ",", downloadPNG: "Download PNG", downloadJPEG: "Download JPEG",
      downloadSVG: "Download SVG", contextButtonTitle: "Export chart", noData: "No data" } });
    const center = opts._center; delete opts._center;
    if (center) {
      opts.chart.events = { render: function () {
        const s = this.series[0]; if (!s || !s.center) return;
        if (this._ct) this._ct.destroy();
        const cx = this.plotLeft + s.center[0], cy = this.plotTop + s.center[1];
        this._ct = this.renderer.text(center.html, cx, cy, true)
          .css({ color: center.color, fontSize: "15px", textAlign: "center", lineHeight: "16px" })
          .attr({ align: "center", zIndex: 6 }).add();
        const bb = this._ct.getBBox(); this._ct.attr({ y: cy - bb.height / 2 + 12 });
      } };
    }
    // clic sur un element : fiche de commentaire (la legende garde son comportement)
    opts.plotOptions = opts.plotOptions || {};
    opts.plotOptions.series = opts.plotOptions.series || {};
    opts.plotOptions.series.cursor = "pointer";
    opts.plotOptions.series.point = { events: { click: function () {
      if (this.options.cnote && window.showNote) window.showNote(this.options.ctitle, this.options.cnote, this.series.chart.container);
    } } };
    const el = document.getElementById(id);
    if (el) Highcharts.chart(el, opts);
  };
  function reflowCharts() {
    if (!window.Highcharts) return;
    Highcharts.charts.forEach((c) => { if (c && c.renderTo.offsetParent !== null) c.reflow(); });
  }

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", theme);
    document.documentElement.setAttribute("data-bs-theme", theme);
  }
  applyTheme();

  function translate() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (window.I18N && I18N[k]) el.textContent = I18N[k][lang];
    });
    document.querySelectorAll("[data-min]").forEach((el) => { el.textContent = MIN[lang]; });
    const t = document.getElementById("page-title");
    if (t) { t.setAttribute("data-i18n", "t_" + page); t.textContent = I18N["t_" + page][lang]; }
    document.querySelectorAll(".lang-switch button").forEach((b) => b.classList.toggle("on", b.dataset.lang === lang));
  }

  function send() {
    if (!window.Shiny || !Shiny.setInputValue) return;
    Shiny.setInputValue("lang", lang, { priority: "event" });
    Shiny.setInputValue("theme", theme);
    Shiny.setInputValue("page", page);
  }

  document.addEventListener("DOMContentLoaded", () => {
    translate();
    document.querySelectorAll(".side-link").forEach((a) => {
      a.addEventListener("click", (e) => {
        e.preventDefault();
        page = a.dataset.page;
        document.querySelectorAll(".side-link").forEach((x) => x.classList.toggle("active", x === a));
        translate();
        if (window.Shiny) Shiny.setInputValue("page", page);
        document.getElementById("sidebar").classList.remove("open");
        document.getElementById("btn-reco").style.display = page === "reco" ? "none" : "";
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    });
    // bouton « Recommandations » : renvoie vers la page dediee
    document.getElementById("btn-reco").addEventListener("click", () => {
      document.querySelector('.side-link[data-page="reco"]').click();
    });
    document.querySelectorAll(".lang-switch button").forEach((b) => {
      b.addEventListener("click", () => {
        lang = b.dataset.lang; store.set("sad_lang", lang); translate();
        if (window.Shiny) Shiny.setInputValue("lang", lang, { priority: "event" });
      });
    });
    document.getElementById("theme-btn").addEventListener("click", () => {
      theme = theme === "dark" ? "light" : "dark"; store.set("sad_theme", theme); applyTheme();
      if (window.Shiny) Shiny.setInputValue("theme", theme);
    });
    const fp = document.getElementById("filter-panel");
    document.getElementById("filter-btn").addEventListener("click", (e) => {
      e.stopPropagation(); fp.classList.toggle("open");
      document.getElementById("filter-btn").classList.toggle("on", fp.classList.contains("open"));
    });
    document.addEventListener("click", (e) => {
      if (fp.classList.contains("open") && !fp.contains(e.target) && !e.target.closest(".selectize-dropdown")) {
        fp.classList.remove("open"); document.getElementById("filter-btn").classList.remove("on");
      }
    });
    document.getElementById("burger").addEventListener("click", () => {
      document.getElementById("sidebar").classList.toggle("open");
    });
  });

  $(document).on("shiny:sessioninitialized", () => { send(); });
  // re-traduit les libelles re-rendus par le serveur (updates)
  $(document).on("shiny:value shiny:inputchanged", () => { setTimeout(translate, 0); });
  // flash de l'encadre de recommandation : a l'arrivee sur l'onglet et a chaque nouveau calcul
  function flashSignal() {
    const s = document.getElementById("signal");
    if (!s || s.offsetParent === null) return;
    s.classList.remove("flash"); void s.offsetWidth; s.classList.add("flash");
  }
  $(document).on("shiny:value", (ev) => { if (ev.name === "reco_signal") setTimeout(flashSignal, 50); });
  $(document).on("animationend", "#signal", function (ev) { if (ev.target === this) this.classList.remove("flash"); });
  $(document).on("click", '.side-link[data-page="reco"]', () => setTimeout(flashSignal, 300));

  // indicateur de filtre actif
  $(document).on("shiny:inputchanged", (ev) => {
    if (["f_region", "f_pref", "f_com", "f_date"].includes(ev.name)) {
      setTimeout(() => {
        const first = $("#f_date option").first().val();
        const on = ($("#f_region").val() || "") !== "" || ($("#f_pref").val() || "") !== "" || ($("#f_com").val() || "") !== "" ||
                   (($("#f_date").val() || first) !== first);
        document.getElementById("filter-dot").classList.toggle("show", on);
      }, 0);
    }
  });
  // redimensionne les graphiques quand un onglet devient visible
  $(document).on("shiny:visualchange shiny:value", () => {
    setTimeout(() => document.querySelectorAll(".js-plotly-plot").forEach((g) => {
      if (g.offsetParent !== null && window.Plotly) Plotly.Plots.resize(g);
    }) || reflowCharts(), 60);
  });
})();

// ---------------- Ponderation du score de priorite : mode automatique (total = 100 %) ou libre
(function () {
  const KEYS = ["deficit", "pop", "risque", "fonct", "durable"];
  const DEF = { deficit: 40, pop: 25, risque: 15, fonct: 10, durable: 10 };
  let mode = "auto", busy = false, ref = null;  // ref : proportions des autres poids memorisees au debut du geste
  const T = (k) => {
    const l = document.documentElement.lang === "en" ? "en" : "fr";
    return (window.I18N && I18N[k]) ? I18N[k][l] : k;
  };
  const ion = (k) => $("#w_" + k).data("ionRangeSlider");
  const val = (k) => Number($("#w_" + k).val()) || 0;
  const vals = () => Object.fromEntries(KEYS.map((k) => [k, val(k)]));

  // repartit `total` (entier) selon des proportions, avec arrondi au plus fort reste
  function share(total, weights) {
    const keys = Object.keys(weights);
    let sum = keys.reduce((a, k) => a + weights[k], 0);
    const base = sum > 0 ? weights : Object.fromEntries(keys.map((k) => [k, 1]));
    sum = sum > 0 ? sum : keys.length;
    const raw = keys.map((k) => ({ k, x: (base[k] * total) / sum }));
    const out = Object.fromEntries(raw.map((r) => [r.k, Math.floor(r.x)]));
    let rest = total - Object.values(out).reduce((a, b) => a + b, 0);
    raw.sort((a, b) => (b.x - Math.floor(b.x)) - (a.x - Math.floor(a.x)));
    for (let i = 0; rest > 0; i = (i + 1) % raw.length, rest--) out[raw[i].k] += 1;
    return out;
  }
  function setAll(v) {
    ref = null;
    busy = true;
    KEYS.forEach((k) => { const s = ion(k); if (s && val(k) !== v[k]) s.update({ from: v[k] }); });
    busy = false;
    KEYS.forEach((k) => $("#w_" + k).trigger("change"));
    refresh();
  }
  function refresh() {
    const v = vals(), tot = KEYS.reduce((a, k) => a + v[k], 0);
    const box = document.getElementById("w-total");
    if (!box) return;
    const ok = tot === 100;
    box.className = "w-total " + (ok ? "ok" : "warn");
    const reste = 100 - tot;
    const note = mode === "auto" ? T("w_note_auto")
      : T("w_note_libre") + (reste > 0 ? " " + T("w_reste").replace("{x}", reste) : "");
    box.innerHTML = `<b>${T("w_total")} : ${tot} %</b><span>${note}</span>`;
    KEYS.forEach((k) => {
      const e = document.getElementById("w-eff-" + k);
      if (!e) return;
      const eff = tot > 0 ? (v[k] / tot) * 100 : 0;
      e.textContent = (mode === "libre" && !ok) ? `${T("w_eff")} : ${eff.toFixed(1).replace(".", document.documentElement.lang === "en" ? "." : ",")} %` : "";
    });
    document.getElementById("w-norm").style.display = mode === "libre" ? "" : "none";
    document.querySelectorAll("#w-mode button").forEach((b) => b.classList.toggle("on", b.dataset.mode === mode));
  }
  function normalize() { setAll(share(100, vals())); }

  $(document).on("change", KEYS.map((k) => "#w_" + k).join(","), function () {
    if (busy) return;
    if (mode === "auto") {
      const k = this.id.slice(2), v = vals(), others = {};
      KEYS.filter((o) => o !== k).forEach((o) => { others[o] = v[o]; });
      if (!ref || ref.key !== k) ref = { key: k, others: { ...others } };
      const sumOthers = Object.values(others).reduce((a, b) => a + b, 0);
      if (v[k] + sumOthers !== 100) {
        const res = share(Math.max(0, 100 - v[k]), ref.others);
        busy = true;
        Object.keys(res).forEach((o) => { const s = ion(o); if (s && val(o) !== res[o]) { s.update({ from: res[o] }); $("#w_" + o).trigger("change"); } });
        busy = false;
      }
    } else {
      // reglage libre : le total ne peut pas depasser 100 % ; le curseur deplace est plafonne
      const k = this.id.slice(2), v = vals();
      const autres = KEYS.filter((o) => o !== k).reduce((a, o) => a + v[o], 0);
      const max = Math.max(0, 100 - autres);
      if (v[k] > max) {
        busy = true;
        ion(k).update({ from: max });
        busy = false;
        $("#w_" + k).trigger("change");
      }
    }
    refresh();
  });
  $(document).on("click", "#w-mode button", function () {
    mode = this.dataset.mode; ref = null;
    if (mode === "auto" && KEYS.reduce((a, k) => a + val(k), 0) !== 100) normalize();
    refresh();
  });
  $(document).on("click", "#w-norm", normalize);
  $(document).on("click", "#w-reset", () => setAll({ ...DEF }));
  $(document).on("shiny:sessioninitialized", () => setTimeout(refresh, 300));
  $(document).on("click", ".lang-switch button", () => setTimeout(refresh, 50));
})();

// ---------------- Fiche de commentaire au clic sur un graphique ou une carte
(function () {
  let box = null, timer = null, openedAt = 0;
  function ensure() {
    if (box) return box;
    box = document.createElement("div");
    box.className = "note-card"; box.setAttribute("role", "status"); box.setAttribute("aria-live", "polite");
    box.innerHTML = '<div class="note-head"><span class="note-dot"></span><b class="note-title"></b>' +
                    '<button type="button" class="note-close" aria-label="Fermer">&times;</button></div><div class="note-text"></div>';
    document.body.appendChild(box);
    box.querySelector(".note-close").addEventListener("click", hide);
    return box;
  }
  function hide() { if (box) box.classList.remove("show"); clearTimeout(timer); }
  window.showNote = function (title, text, anchor) {
    if (!text) return;
    const b = ensure();
    b.querySelector(".note-title").textContent = title || "";
    b.querySelector(".note-text").innerHTML = text;
    // du cote oppose au graphique clique, pour ne jamais cacher ses libelles
    // place la fiche du cote ou il reste le plus d'espace, et a l'oppose vertical du graphique
    const r = anchor ? anchor.getBoundingClientRect() : { left: 0, right: 0, top: 0, bottom: 0 };
    const side = document.getElementById("sidebar");
    const xmin = side && side.offsetParent !== null && getComputedStyle(side).transform === "none" ? side.getBoundingClientRect().right : 0;
    const libreG = r.left - xmin, libreD = window.innerWidth - r.right;
    const gauche = libreG > libreD;
    // en bas par defaut ; en haut seulement si le graphique occupe toute la largeur et le bas de l'ecran
    const haut = Math.max(libreG, libreD) < 350 && (r.top + r.bottom) / 2 > window.innerHeight / 2;
    b.classList.toggle("left", gauche); b.classList.toggle("right", !gauche); b.classList.toggle("top", haut);
    b.classList.remove("show"); void b.offsetWidth; b.classList.add("show");
    openedAt = Date.now();
    clearTimeout(timer); timer = setTimeout(hide, 10000);
  };
  document.addEventListener("click", (e) => {
    if (!box || !box.classList.contains("show") || Date.now() - openedAt < 400 || box.contains(e.target)) return;
    hide();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") hide(); });
  $(document).on("click", ".side-link", hide);

  // cartes Plotly : clic sur un territoire ou un point
  function bindPlotly() {
    document.querySelectorAll(".js-plotly-plot").forEach((gd) => {
      if (gd.dataset.noteBound || typeof gd.on !== "function") return;
      gd.dataset.noteBound = "1";
      gd.on("plotly_click", (ev) => {
        const pt = ev && ev.points && ev.points[0];
        if (!pt) return;
        const cd = pt.customdata || [];
        if (pt.text) showNote(cd[0] || pt.location, pt.text, gd);
        else if (cd.length) showNote(cd[0], cd.slice(1).filter((x) => x !== "" && x != null).join(" · "), gd);
      });
    });
  }
  $(document).on("shiny:value", () => { setTimeout(bindPlotly, 300); setTimeout(bindPlotly, 1200); });
})();
