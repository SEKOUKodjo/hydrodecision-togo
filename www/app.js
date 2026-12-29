// Page unique : langue (FR/EN), theme (clair/sombre), graphiques, fiches et sigles - HydroDecision Togo
(function () {
  const store = {
    get: (k, d) => { try { return localStorage.getItem(k) || d; } catch (e) { return d; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} },
  };
  let lang = store.get("sad_lang", "fr");
  let theme = store.get("sad_theme", "light");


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
    // clic sur une modalite de la legende : definition du sigle (la modalite est aussi masquee / affichee)
    opts.plotOptions.series.events = { legendItemClick: function () {
      const sg = window.sigle && window.sigle(this.name);
      if (sg && window.showNote) window.showNote(sg, GLOSS[sg][document.documentElement.lang === "en" ? "en" : "fr"], this.chart.container);
    } };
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
    document.querySelectorAll(".lang-switch button").forEach((b) => b.classList.toggle("on", b.dataset.lang === lang));
  }

  function send() {
    if (!window.Shiny || !Shiny.setInputValue) return;
    Shiny.setInputValue("lang", lang, { priority: "event" });
    Shiny.setInputValue("theme", theme);
  }

  document.addEventListener("DOMContentLoaded", () => {
    translate();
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
    // plein ecran
    const fs = document.getElementById("btn-fs");
    if (fs) fs.addEventListener("click", () => {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen && document.documentElement.requestFullscreen();
      else document.exitFullscreen && document.exitFullscreen();
    });
  });

  $(document).on("shiny:sessioninitialized", () => { send(); });
  // re-traduit les libelles re-rendus par le serveur (updates)
  $(document).on("shiny:value shiny:inputchanged", () => { setTimeout(translate, 0); });
  // redimensionne les graphiques quand un onglet devient visible
  $(document).on("shiny:visualchange shiny:value", () => {
    setTimeout(() => document.querySelectorAll(".js-plotly-plot").forEach((g) => {
      if (g.offsetParent !== null && window.Plotly) Plotly.Plots.resize(g);
    }) || reflowCharts(), 60);
  });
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
  // sigles cliquables : definition dans la fiche
  window.sigle = function (txt) {
    if (!window.GLOSS || !txt) return null;
    return Object.keys(GLOSS).find((k) => new RegExp("\\b" + k + "\\b").test(txt)) || null;
  };
  $(document).on("click", ".abbr", function (e) {
    e.stopPropagation();
    const k = this.dataset.abbr, l = document.documentElement.lang === "en" ? "en" : "fr";
    if (window.GLOSS && GLOSS[k]) showNote(k, GLOSS[k][l], this.closest(".panel, .kpi") || this);
  });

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

// ---------------- Page unique : la carte prend la hauteur des colonnes de gauche et du centre
(function () {
  function egaliser() {
    const mid = document.querySelector(".op-mid"), card = document.querySelector(".op-map");
    const gd = document.querySelector("#carte .js-plotly-plot");
    if (!mid || !card || !gd || !window.Plotly) return;
    if (getComputedStyle(document.querySelector(".one-page")).gridTemplateAreas.indexOf("map map") >= 0) {
      if (gd.layout.height !== 640) Plotly.relayout(gd, { height: 640 });
      return;
    }
    const autres = card.getBoundingClientRect().height - gd.getBoundingClientRect().height;
    const h = Math.max(520, Math.round(mid.getBoundingClientRect().height - autres));
    if (Math.abs((gd.layout.height || 0) - h) > 4) Plotly.relayout(gd, { height: h });
  }
  let t = null;
  const plus_tard = () => { clearTimeout(t); t = setTimeout(egaliser, 250); };
  $(document).on("shiny:value", plus_tard);
  window.addEventListener("resize", plus_tard);
})();
