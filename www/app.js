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
    document.querySelectorAll("[data-dir]").forEach((el) => { el.textContent = DIR[lang]; });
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
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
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
