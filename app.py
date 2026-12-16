"""
=============================================================================
 Tableau de bord d'aide a la decision : acces a l'eau potable au Togo
 (FR / EN, theme clair / sombre)
-----------------------------------------------------------------------------
 Lancement :  shiny run app.py   (http://127.0.0.1:8000)
=============================================================================
"""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from faicons import icon_svg
from shiny import App, reactive, render, ui

import charts as C
import config as K
import data as D
import details
import maps as M
import report
from i18n import tr, mod, js_dict, date_label, money, NIVEAU_LABEL

WWW = Path(__file__).resolve().parent / "www"
PLOT_CFG = {"displaylogo": False, "responsive": True, "scrollZoom": True,
            "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"]}


# ---------------------------------------------------------------------------
# Helpers UI
# ---------------------------------------------------------------------------
def L(key, tag="span"):
    """Texte statique traduisible cote navigateur."""
    return getattr(ui.tags, tag)(tr(key, "fr"), {"data-i18n": key})


def _json(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return None if np.isnan(o) else float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


_HC_N = [0]


def hc(opts: dict, lang: str):
    """Graphique Highcharts (rendu cote navigateur par window.hcRender)."""
    _HC_N[0] += 1
    cid = f"hc{_HC_N[0]}"
    js = json.dumps(opts, default=_json, ensure_ascii=False).replace("</", "<\\/")
    h = opts.get("chart", {}).get("height", 320)
    return ui.HTML(f"<div id='{cid}' class='hc' style='height:{h}px'></div>"
                   f"<script>window.hcRender('{cid}', {js}, '{lang}');</script>")


def plot(fig):
    return ui.HTML(fig.to_html(include_plotlyjs=False, full_html=False, config=PLOT_CFG,
                               default_width="100%", default_height=f"{fig.layout.height or 330}px"))


def card(title_key, *body, cls="", tools=None):
    head = ui.div({"class": "card-head"}, ui.h3(L(title_key)), tools) if title_key else None
    return ui.div({"class": f"panel {cls}"}, head, *body)


def kpi(value, label, icon, tone="blue", sub=None):
    return ui.div({"class": f"kpi kpi-{tone}"},
                  ui.div({"class": "kpi-txt"}, ui.div({"class": "kpi-val"}, value),
                         ui.div({"class": "kpi-lab"}, label),
                         ui.div({"class": "kpi-sub"}, sub) if sub else None),
                  ui.div({"class": "kpi-ico"}, icon_svg(icon)))


def dec_fr(html: str) -> str:
    """Virgule decimale en francais dans les cellules numeriques."""
    return re.sub(r"(<td class='num'>[\d\s]*)\.(\d)", r"\1,\2", html)


def pct(v, lg, dec=1):
    s = f"{v:.{dec}f} %"
    return s.replace(".", ",") if lg == "fr" else s.replace(" %", "%")


def html_table(df: pd.DataFrame, cols: list[tuple[str, str, str]], lang: str, max_rows=400, badge_col=None,
               height=None):
    """cols: (colonne, cle i18n, format)  format in {'', 'int', 'pct', 'dec1', 'M'}"""
    if df.empty:
        return ui.div({"class": "empty"}, tr("no_data", lang))
    th = "".join(f"<th class='{'num' if f else ''}'>{tr(k, lang)}</th>" for _, k, f in cols)
    rows = []
    for r in df.head(max_rows).itertuples(index=False):
        tds = []
        for c, _, f in cols:
            v = getattr(r, c)
            if c == badge_col:
                tds.append(f"<td><span class='badge-p p-{v}'>{mod(v, lang)}</span></td>")
            elif f == "int":
                tds.append(f"<td class='num'>{C.fmt(v)}</td>")
            elif f in ("pct", "dec1"):
                tds.append(f"<td class='num'>{C.fmt(v, 1)}</td>")
            elif f == "M":
                tds.append(f"<td class='num'>{C.fmt(v / 1e6, 1)}</td>")
            else:
                tds.append(f"<td>{mod(str(v), lang) if pd.notna(v) else '–'}</td>")
        row = "".join(tds)
        rows.append("<tr>" + (dec_fr(row) if lang == "fr" else row) + "</tr>")
    style = f" style='max-height:{height}px'" if height else ""
    return ui.HTML(f"<div class='tbl-wrap'{style}><table class='tbl'><thead><tr>{th}</tr></thead>"
                   f"<tbody>{''.join(rows)}</tbody></table></div>")


def date_choices(lang):
    return {f"{y}-{m:02d}": date_label(y, m, lang) for y, m in D.dates_estimation()}


DATE_DEFAUT = "{}-{:02d}".format(*D.mois_courant())

BASEMAPS = ("clair", "sombre", "sat", "osm", "aucun")


def basemap_radio(id_):
    return ui.input_radio_buttons(id_, None, {b: tr(f"bm_{b}", "fr") for b in BASEMAPS},
                                  selected=K.FOND_DEFAUT, inline=True)


BASEMAP_IDS = ["bm_acc", "bm_parc", "bm_pres", "bm_inon", "bm_prio"]
PAGES = [("accueil", "house", "nav_accueil"), ("parc", "faucet-drip", "nav_parc"),
         ("pression", "people-group", "nav_pression"), ("inondation", "house-flood-water", "nav_inondation"),
         ("priorites", "bullseye", "nav_priorites"), ("reco", "lightbulb", "nav_reco")]

# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
page_accueil = ui.nav_panel("accueil", ui.div(
    {"class": "grid-3"},
    ui.div({"class": "col-kpi"}, ui.output_ui("acc_kpis")),
    ui.div({"class": "col-mid"}, card("g_desserte_region", ui.output_ui("acc_bar")),
           card("g_acces", ui.output_ui("acc_acces")), card("g_compo", ui.output_ui("acc_donut"))),
    ui.div({"class": "col-map"}, card("g_carte_desserte", ui.output_ui("acc_map"), tools=basemap_radio("bm_acc"), cls="map-card")),
), value="accueil")

page_parc = ui.nav_panel("parc", ui.div(
    {"class": "grid-3"},
    ui.div({"class": "col-kpi"}, ui.output_ui("parc_kpis")),
    ui.div({"class": "col-mid"}, card("g_types_region", ui.output_ui("parc_types")), card("g_pea_etat", ui.output_ui("parc_pea"))),
    ui.div({"class": "col-map"}, card("g_carte_points", ui.div({"class": "map-opts"},
           ui.input_checkbox_group("parc_layers", None, {str(i): g[0] for i, g in enumerate(C.GROUPE_LABEL)},
                                   selected=["0", "1", "2"], inline=True)),
           ui.output_ui("parc_map"), tools=basemap_radio("bm_parc"), cls="map-card")),
), ui.div({"class": "grid-3eq"},
          card("g_organisme", ui.output_ui("parc_org")), card("g_coso", ui.output_ui("parc_coso")),
          card("g_coso_cout", ui.output_ui("parc_coso_cost"))),
    card("g_fonct_table", ui.output_ui("parc_table")), value="parc")

page_pression = ui.nav_panel("pression", ui.div(
    {"class": "local-filters"},
    ui.input_select("pres_level", L("f_niveau"), {"region": "Région", "prefecture": "Préfecture", "commune": "Commune",
                                                  "canton": "Canton"}, selected="prefecture"),
    ui.input_select("pres_indic", L("f_indic"), {"taux_desserte": tr("i_desserte", "fr"), "hab_par_epe": tr("i_hab_epe", "fr"),
                                                  "deficit_epe": tr("i_deficit", "fr"), "pop_non_desservie": tr("i_nondesservie", "fr")})),
    ui.div({"class": "grid-3"},
           ui.div({"class": "col-kpi"}, ui.output_ui("pres_kpis")),
           ui.div({"class": "col-mid"}, card("g_classement", ui.output_ui("pres_rank"))),
           ui.div({"class": "col-map"}, card("g_carte_pression", ui.output_ui("pres_map"), tools=basemap_radio("bm_pres"), cls="map-card"))),
    ui.div({"class": "grid-side"}, card("g_norme", ui.output_ui("pres_norme")), card("g_table_pression", ui.output_ui("pres_table"))),
    value="pression")

page_inondation = ui.nav_panel("inondation", ui.div(
    {"class": "grid-3"},
    ui.div({"class": "col-kpi"}, ui.output_ui("inon_kpis")),
    ui.div({"class": "col-mid"}, card("g_risque_classes", ui.output_ui("inon_pie")), card("g_risque_region", ui.output_ui("inon_region"))),
    ui.div({"class": "col-map"}, card("g_carte_risque", ui.div({"class": "map-opts"},
           ui.input_checkbox_group("inon_layers", None, {"cells": tr("cellules_risque", "fr"), "pts": tr("points_exposes", "fr")},
                                   selected=["cells", "pts"], inline=True)),
           ui.output_ui("inon_map"), tools=basemap_radio("bm_inon"), cls="map-card")),
), card("g_table_risque", ui.output_ui("inon_table")), value="inondation")

page_priorites = ui.nav_panel("priorites", ui.div(
    {"class": "grid-3"},
    ui.div({"class": "col-kpi"}, ui.output_ui("prio_kpis"),
           card("g_poids",
                ui.div({"class": "w-mode", "id": "w-mode"},
                       ui.tags.button({"type": "button", "class": "on", "data-mode": "auto"}, L("w_auto")),
                       ui.tags.button({"type": "button", "data-mode": "libre"}, L("w_libre"))),
                ui.div({"class": "w-total", "id": "w-total"}),
                *[ui.div({"class": "w-row", "data-w": k},
                         ui.input_slider(f"w_{k}", L(f"p_w_{k}"), 0, 100, D.DEFAULT_WEIGHTS[k], step=1),
                         ui.div({"class": "w-eff", "id": f"w-eff-{k}"}))
                  for k in ("deficit", "pop", "risque", "fonct", "durable")],
                ui.div({"class": "w-actions"},
                       ui.tags.button({"type": "button", "class": "w-btn", "id": "w-norm"}, icon_svg("scale-balanced"), L("w_norm")),
                       ui.tags.button({"type": "button", "class": "w-btn", "id": "w-reset"}, icon_svg("rotate-left"), L("w_defaut"))),
                ui.input_checkbox("excl_lome", L("p_excl_lome"), True), cls="params")),
    ui.div({"class": "col-mid"}, card("g_prio_classes", ui.output_ui("prio_pie")), card("g_prio_region", ui.output_ui("prio_region"))),
    ui.div({"class": "col-map"}, card("g_carte_prio", ui.output_ui("prio_map"), tools=basemap_radio("bm_prio"), cls="map-card")),
), card("g_table_prio", ui.output_ui("prio_table")), value="priorites")

cost_inputs = [ui.input_numeric(f"cost_{k}", ui.span(report.COST_NAMES[k][0]), v[0], min=0, step=100_000)
               for k, v in K.COUTS.items()]
page_reco = ui.nav_panel(
    "reco",
    ui.div({"class": "panel sim-bar"},
           ui.div({"class": "sim-main"},
                  ui.input_slider("sim_horizon", L("p_horizon"), D.mois_courant()[0], D.mois_courant()[0] + 10,
                                  max(2030, D.mois_courant()[0]), step=1, sep=""),
                  ui.input_slider("sim_objectif", L("p_objectif"), 50, 100, 100, step=5),
                  ui.input_select("sim_techno", L("p_techno"), {"mix": tr("tech_mix", "fr"), "pmh": tr("tech_pmh", "fr"),
                                                               "pv": tr("tech_pv", "fr"), "pea": tr("tech_pea", "fr")}),
                  ui.input_numeric("sim_budget", L("p_budget"), 0, min=0, step=100)),
           ui.tags.details({"class": "adv"}, ui.tags.summary(icon_svg("sliders"), L("p_avances")),
                           ui.div({"class": "sim-adv"},
                                  ui.input_slider("sim_cap_pmh", L("p_cap_pmh"), K.CAP_MIN, K.CAP_MAX, K.CAPACITE_DEFAUT["PMH"], step=25),
                                  ui.input_slider("sim_cap_bf", L("p_cap_bf"), K.CAP_MIN, K.CAP_MAX, K.CAPACITE_DEFAUT["BF"], step=25),
                                  ui.input_slider("sim_cap_pea", L("p_cap_pea"), K.CAP_MIN, K.CAP_MAX, K.CAPACITE_DEFAUT["PEA"], step=25),
                                  ui.input_slider("sim_panne", L("p_panne"), 10, 65, K.TAUX_PANNE_DEFAUT, step=5),
                                  ui.div(ui.input_checkbox("sim_protect", L("p_protect"), True),
                                         ui.input_checkbox("sim_excl_lome", L("p_excl_lome"), True))),
                           ui.div({"class": "sim-costs"}, *cost_inputs))),
    ui.div({"class": "signal", "id": "signal"},
           ui.div({"class": "signal-ic"}, icon_svg("bell")),
           ui.div({"class": "signal-body"}, ui.div({"class": "signal-tag"}, L("signal_tag")), ui.output_ui("reco_signal")),
           ui.download_button("dl_pdf", L("dl_pdf"), icon=icon_svg("file-pdf"), class_="btn-pdf")),
    ui.output_ui("reco_note"),
    ui.output_ui("reco_kpis"),
    ui.div({"class": "grid-2"}, card("g_invest_pie", ui.output_ui("reco_pie")),
           ui.div({"class": "panel"}, ui.div({"class": "card-head"}, ui.h3(ui.output_text("reco_region_title", inline=True))),
                  ui.output_ui("reco_region"))),
    card("g_propositions", ui.output_ui("reco_props")),
    card("g_plan", ui.output_ui("reco_plan")),
    ui.tags.details({"class": "panel adv-costs"}, ui.tags.summary(L("tout_voir")), ui.output_ui("reco_costs")),
    value="reco")

sidebar = ui.tags.aside(
    {"class": "sidebar", "id": "sidebar"},
    ui.div({"class": "brand"}, ui.img(src="logo_gauche.png", alt="logo"),
           ui.div(ui.div({"class": "brand-name"}, K.APP_NAME), ui.div({"class": "brand-sub"}, L("app_sub")))),
    ui.tags.nav({"class": "nav-side"}, *[
        ui.tags.a({"class": "side-link" + (" active" if p == "accueil" else ""), "data-page": p, "href": "#"},
                  icon_svg(ic), L(k)) for p, ic, k in PAGES]),
    ui.div({"class": "side-foot"}, L("src_note", "small")),
)

topbar = ui.tags.header(
    {"class": "topbar"},
    ui.tags.button({"class": "burger", "id": "burger", "aria-label": "menu"}, icon_svg("bars")),
    ui.img(src="logo_droit.png", class_="armoiries", alt="Armoiries"),
    ui.div({"class": "ministere"},
           ui.div({"class": "min-name"}, ui.span(K.MINISTERE["fr"], {"data-min": "1"}), f" ({K.MINISTERE_SIGLE})" if K.MINISTERE_SIGLE else ""),
           ui.div({"class": "min-sub"}, ui.span(K.DIRECTION["fr"], {"data-dir": "1"}))),
    ui.div({"class": "top-actions"},
           ui.div({"class": "lang-switch"}, ui.tags.button("FR", {"data-lang": "fr", "class": "on"}),
                  ui.tags.button("EN", {"data-lang": "en"})),
           ui.tags.button({"class": "theme-btn", "id": "theme-btn", "title": "Thème"},
                          ui.span({"class": "ic-sun"}, icon_svg("sun")), ui.span({"class": "ic-moon"}, icon_svg("moon"))),
           ui.tags.button({"class": "filter-btn", "id": "filter-btn", "type": "button"}, icon_svg("sliders"), L("filtres"),
                          ui.span({"class": "filter-dot", "id": "filter-dot"}))),
    ui.div({"class": "filter-panel", "id": "filter-panel"},
           ui.input_select("f_region", L("f_region"), {"": "Toutes", **{r: r for r in D.REGIONS}}),
           ui.input_select("f_pref", L("f_prefecture"), {"": "Toutes"}),
           ui.input_select("f_com", L("f_commune"), {"": "Toutes"}),
           ui.input_select("f_date", L("f_date"), date_choices("fr"), selected=DATE_DEFAUT),
           ui.input_action_button("f_reset", L("reset"), icon=icon_svg("rotate-left"), class_="btn-reset")),
)

head = ui.head_content(
    ui.tags.link(rel="preconnect", href="https://fonts.googleapis.com"),
    ui.tags.link(rel="stylesheet", href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"),
    ui.include_css(WWW / "styles.css"),
    ui.tags.script(src="plotly.min.js"),
    ui.tags.script(src="hc/highcharts.js"),
    ui.tags.script(src="hc/exporting.js"),
    ui.tags.script(src="hc/offline-exporting.js"),
    ui.tags.script(src="hc/accessibility.js"),
    ui.tags.script(f"window.I18N = {json.dumps(js_dict(), ensure_ascii=False)};"
                   f"window.MIN = {json.dumps(K.MINISTERE, ensure_ascii=False)};"
                   f"window.DIR = {json.dumps(K.DIRECTION, ensure_ascii=False)};"),
    ui.include_js(WWW / "app.js"),
    ui.tags.title(K.APP_NAME),
)

app_ui = ui.page_fluid(
    head,
    ui.div({"class": "app"}, sidebar,
           ui.div({"class": "main"}, topbar,
                  ui.div({"class": "content"},
                         ui.div({"class": "titlecard"},
                                ui.div(ui.h1(L("t_accueil"), id="page-title"),
                                       ui.div({"class": "subtitle"}, ui.span(K.MINISTERE["fr"], {"data-min": "1"}),
                                              f" ({K.MINISTERE_SIGLE})" if K.MINISTERE_SIGLE else "", ui.output_ui("filter_chip", inline=True))),
                                ui.input_action_button("btn_details", L("details"), icon=icon_svg("circle-info"),
                                                       class_="btn-details")),
                         ui.navset_hidden(page_accueil, page_parc, page_pression, page_inondation, page_priorites, page_reco,
                                          id="pages"),
                         ui.div({"class": "foot"}, L("src_note", "small"))))),
    class_="p-0",
)


# ---------------------------------------------------------------------------
# Serveur
# ---------------------------------------------------------------------------
def server(input, output, session):
    lang = reactive.value("fr")
    theme = reactive.value("light")

    def ym():
        v = input.f_date() or ""
        try:
            y, m = v.split("-")
            return int(y), int(m)
        except ValueError:
            return D.mois_courant()

    def fact():
        return D.facteur(*ym())

    def com():
        return input.f_com() or None

    def AG(level, r=None, p=None):
        return D.aggregate(level, r, p, fact=fact(), commune=com())

    def NAT(r=None, p=None):
        return D.national(r, p, fact=fact(), commune=com())

    def PRIO(w, excl=True, r=None, p=None):
        return D.priority(w, excl and not cible_lome(), r, p, fact=fact(), commune=com())

    def FP(r=None, p=None):
        return D.filt_points(r, p, commune=com())

    def FC(r=None, p=None):
        return D.filt_cantons(r, p, commune=com())

    def cible_lome():
        """Le filtre vise le Grand Lome : il est alors inclus dans les calculs."""
        p = input.f_pref() or (D.commune_pref(com()) if com() else None)
        return p in K.GRAND_LOME

    def niveau_inf():
        r, p = flt()
        return "canton" if com() else "commune" if p else "prefecture" if r else "region"

    def territoire(lg):
        r, p = flt()
        c = com()
        if c:
            n = D.COMMUNE_LABEL.get(c, c)
            return f"Commune {n}" if lg == "fr" else f"{n} municipality"
        if p:
            n = D.PREF_LABEL.get(p, p)
            return f"Préfecture de {n}" if lg == "fr" else f"{n} prefecture"
        if r:
            return f"Région {'des ' if r in ('Savanes', 'Plateaux') else 'de la ' if r in ('Kara',) else ''}{r}" \
                if lg == "fr" else f"{r} region"
        return "Togo"

    @reactive.effect
    @reactive.event(input.lang)
    def _lang():
        lg = input.lang() if input.lang() in ("fr", "en") else "fr"
        lang.set(lg)
        for id_ in BASEMAP_IDS:
            ui.update_radio_buttons(id_, choices={b: tr(f"bm_{b}", lg) for b in BASEMAPS}, selected=input[id_](), inline=True)
        ui.update_select("pres_level", choices={k: tr(f"lvl_{k}", lg) for k in ("region", "prefecture", "commune", "canton")},
                         selected=input.pres_level())
        ui.update_select("pres_indic", choices={"taux_desserte": tr("i_desserte", lg), "hab_par_epe": tr("i_hab_epe", lg),
                                                "deficit_epe": tr("i_deficit", lg), "pop_non_desservie": tr("i_nondesservie", lg)},
                         selected=input.pres_indic())
        ui.update_select("sim_techno", choices={k: tr(f"tech_{k}", lg) for k in ("mix", "pmh", "pv", "pea")},
                         selected=input.sim_techno())
        ui.update_select("f_region", choices={"": tr("f_toutes", lg), **{r: r for r in D.REGIONS}}, selected=input.f_region())
        ui.update_select("f_date", choices=date_choices(lg), selected=input.f_date())
        ui.update_select("f_com", choices={"": tr("f_toutes", lg),
                                           **dict(D.communes(input.f_region() or None, input.f_pref() or None))},
                         selected=input.f_com())
        ui.update_select("f_pref", choices={"": tr("f_toutes", lg), **dict(D.prefectures(input.f_region() or None))},
                         selected=input.f_pref())
        ui.update_checkbox_group("inon_layers", choices={"cells": tr("cellules_risque", lg), "pts": tr("points_exposes", lg)},
                                 selected=input.inon_layers(), inline=True)
        ui.update_checkbox_group("parc_layers", choices={str(i): (g[0] if lg == "fr" else g[1]) for i, g in enumerate(C.GROUPE_LABEL)},
                                 selected=input.parc_layers(), inline=True)

    @reactive.effect
    @reactive.event(input.theme)
    def _theme():
        theme.set("dark" if input.theme() == "dark" else "light")

    @reactive.effect
    @reactive.event(input.page)
    def _page():
        ui.update_navset("pages", selected=input.page())

    @reactive.effect
    @reactive.event(input.f_region)
    def _pref_choices():
        r = input.f_region() or None
        ui.update_select("f_pref", choices={"": tr("f_toutes", lang.get()), **dict(D.prefectures(r))}, selected="")
        ui.update_select("f_com", choices={"": tr("f_toutes", lang.get()), **dict(D.communes(r))}, selected="")

    @reactive.effect
    @reactive.event(input.f_pref)
    def _com_choices():
        ui.update_select("f_com", choices={"": tr("f_toutes", lang.get()),
                                           **dict(D.communes(input.f_region() or None, input.f_pref() or None))},
                         selected="")

    @reactive.effect
    @reactive.event(input.f_reset)
    def _reset():
        ui.update_select("f_region", selected="")
        ui.update_select("f_pref", selected="")
        ui.update_select("f_com", selected="")
        ui.update_select("f_date", selected=DATE_DEFAUT)

    def flt():
        return (input.f_region() or None), (input.f_pref() or None)

    def nom_fichier():
        import unicodedata
        t = unicodedata.normalize("NFKD", territoire("fr")).encode("ascii", "ignore").decode()
        return re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_").lower()

    def scope_label():
        return territoire(lang.get())

    @render.ui
    def filter_chip():
        r, p = flt()
        if not r and not p and not com():
            return None
        return ui.span({"class": "chip-filter"}, icon_svg("filter"), scope_label())

    @reactive.effect
    @reactive.event(input.btn_details)
    def _details():
        pg = input.page() or "accueil"
        lg = lang.get()
        ui.modal_show(ui.modal(ui.HTML(details.build(pg, lg, ym())),
                               title=(("Détails : " if lg == "fr" else "Details: ") + tr(f"t_{pg}", lg)),
                               size="l", easy_close=True, footer=ui.modal_button(tr("close", lg))))

    @reactive.calc
    def prio_default():
        return PRIO(D.DEFAULT_WEIGHTS, True)

    # ------------------------------------------------------------- ACCUEIL
    @render.ui
    def acc_kpis():
        lg = lang.get(); r, p = flt()
        n = NAT(r, p)
        pr = prio_default()
        if r:
            pr = pr[pr["region"] == r]
        if p:
            pr = pr[pr["pref_key"] == p]
        crit = (pr["classe"] == "Critique").sum()
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(n["pop_ref"]), tr("k_pop", lg, y=date_label(*ym(), lg)), "users", "blue"),
                      kpi(C.fmt(n["n_eau"]), tr("k_points", lg), "faucet-drip", "teal"),
                      kpi(pct(n["taux"], lg), tr("k_desserte", lg), "droplet", "sky",
                          sub=f"{C.fmt(n['hab_epe'])} {tr('c_hab_epe', lg)}"),
                      kpi(C.fmt(n["deficit"]), tr("k_deficit", lg), "triangle-exclamation", "orange"),
                      kpi(C.fmt(crit), tr("k_cantons_crit", lg), "bullseye", "red"))

    @render.ui
    def acc_bar():
        r, p = flt()
        a = AG(niveau_inf(), r, p)
        a = a.sort_values("taux_desserte").head(15)
        return hc(C.bar_desserte(a, theme.get(), lang.get(), height=max(220, 34 * len(a) + 50)), lang.get())

    @render.ui
    def acc_acces():
        r, p = flt()
        return hc(C.donut_acces(NAT(r, p), theme.get(), lang.get(), height=280), lang.get())

    @render.ui
    def acc_donut():
        r, p = flt()
        return hc(C.donut_compo(FP(r, p), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def acc_map():
        r, p = flt(); lg = lang.get()
        lvl = "canton" if (r or p or com()) else "prefecture"
        a = AG(lvl, r, p)
        return plot(M.choropleth(a, lvl, "taux_desserte", tr("i_desserte", lg), theme.get(), lg, input.bm_acc(),
                                 height=700, scale="div", region=r, pref=p, commune=com(), cmin=0, cmax=100, hover_fmt=":.1f"))

    # ------------------------------------------------------------- PARC
    @render.ui
    def parc_kpis():
        lg = lang.get(); r, p = flt()
        pts = FP(r, p)
        pea = pts[pts["code"] == "PEA"]
        ok = (pea["fonctionnel"] == "Oui").sum()
        ko = (pea["fonctionnel"] == "Non").sum()
        cs = D.COSO if not r else D.COSO[D.COSO["region"] == r]
        recv = cs["avancement"].isin(["Réception définitive", "Réception provisoire", "Achevé", "Réception technique"]).sum()
        noplan = (~cs["plan_maintenance"]).mean() * 100 if len(cs) else 0
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(len(pts)), tr("k_ouvrages", lg), "map-location-dot", "blue"),
                      kpi(pct(ok / max(len(pea), 1) * 100, lg, 0), tr("k_pea_ok", lg), "screwdriver-wrench", "teal",
                          sub=f"{C.fmt(ok)} / {C.fmt(len(pea))}"),
                      kpi(C.fmt(ko), tr("k_pea_ko", lg), "triangle-exclamation", "orange"),
                      kpi(f"{recv} / {len(cs)}", tr("k_coso", lg), "solar-panel", "sky",
                          sub=f"{pct(noplan, lg, 0)} {tr('k_coso_plan', lg)}"))

    @render.ui
    def parc_types():
        r, p = flt()
        return hc(C.bar_types_region(FP(r, p), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def parc_pea():
        r, p = flt()
        return hc(C.pie_pea(FP(r, p), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def parc_map():
        r, p = flt()
        groups = tuple(int(g) for g in input.parc_layers())
        return plot(M.map_points(FP(r, p), theme.get(), lang.get(), input.bm_parc(), groups, r, p, height=600,
                                    commune=com()))

    @render.ui
    def parc_org():
        r, p = flt()
        return hc(C.pie_organisme(FP(r, p), theme.get(), lang.get(), height=300), lang.get())

    def coso_f():
        r, _ = flt()
        return D.COSO if not r else D.COSO[D.COSO["region"] == r]

    @render.ui
    def parc_coso():
        return hc(C.pie_coso(coso_f(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def parc_coso_cost():
        return hc(C.bar_coso_cost(coso_f(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def parc_table():
        lg = lang.get(); r, p = flt()
        pts = FP(r, p)
        pts = pts.assign(is_pea=pts["code"] == "PEA", ko=(pts["code"] == "PEA") & (pts["fonctionnel"] == "Non"),
                         ag=(pts["code"] == "AGENCE") & (pts["fonctionnel"] == "Non"))
        t = (pts.groupby(["region", "prefecture"], observed=True)
             .agg(n_eau=("eau_potable", "sum"), n_pea=("is_pea", "sum"), n_ko=("ko", "sum"), n_ag=("ag", "sum"))
             .reset_index())
        t["pct_ko"] = np.where(t["n_pea"] > 0, t["n_ko"] / t["n_pea"] * 100, np.nan)
        t = t.sort_values("pct_ko", ascending=False)
        return html_table(t, [("region", "c_region", ""), ("prefecture", "c_pref", ""), ("n_eau", "c_points", "int"),
                              ("n_pea", "c_pea", "int"), ("n_ko", "c_pea_ko", "int"), ("pct_ko", "c_part", "pct"),
                              ("n_ag", "c_agences_ko", "int")], lg, height=360)

    # ------------------------------------------------------------- PRESSION
    @reactive.calc
    def pres_agg():
        r, p = flt()
        return AG(input.pres_level(), r, p)

    @render.ui
    def pres_kpis():
        lg = lang.get(); r, p = flt()
        n = NAT(r, p)
        a = pres_agg()
        a = a[a["pop_ref"] > 0]
        sous = (a["hab_par_epe"].fillna(np.inf) > K.EPE_HAB).sum()
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(n["hab_epe"]), tr("k_hab_epe", lg), "scale-unbalanced", "blue"),
                      kpi(C.fmt(n["non_desservie"]), tr("k_nondesservie", lg), "users", "orange"),
                      kpi(f"{sous} / {len(a)}", tr("k_sous_norme", lg), "triangle-exclamation", "red",
                          sub=tr(f"lvl_{input.pres_level()}", lg)),
                      kpi(C.fmt(n["deficit"]), tr("k_deficit", lg), "faucet-drip", "teal"))

    @render.ui
    def pres_rank():
        return hc(C.bar_ranking(pres_agg(), input.pres_indic(), theme.get(), lang.get(), n=12, height=500), lang.get())

    @render.ui
    def pres_map():
        lg = lang.get(); r, p = flt()
        lvl = input.pres_level()
        v = input.pres_indic()
        a = AG("canton" if lvl == "commune" else lvl, r, p)
        key, scale, hf = C.INDIC[v]
        fig = M.choropleth(a, lvl, v, tr(key, lg), theme.get(), lg, input.bm_pres(), height=540,
                           scale=scale, region=r, pref=p, commune=com(), cmin=0 if v == "taux_desserte" else None,
                           cmax=100 if v == "taux_desserte" else None, hover_fmt=hf)
        note = ui.div({"class": "map-note"}, tr("commune_map", lg)) if lvl == "commune" else None
        return ui.TagList(note, plot(fig))

    @render.ui
    def pres_norme():
        return hc(C.donut_norme(pres_agg(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def pres_table():
        lg = lang.get()
        a = pres_agg().sort_values("hab_par_epe", ascending=False)
        cols = [("nom", "c_nom", "")]
        if input.pres_level() != "region":
            cols.append(("region", "c_region", ""))
        cols += [("pop_ref", "c_pop", "int"), ("n_eau", "c_points", "int"), ("taux_desserte", "c_desserte", "pct"),
                 ("hab_par_epe", "c_hab_epe", "int"), ("deficit_epe", "c_deficit", "int")]
        return html_table(a, cols, lg, height=300)

    # ------------------------------------------------------------- INONDATION
    @render.ui
    def inon_kpis():
        lg = lang.get(); r, p = flt()
        pts = FP(r, p)
        eau = pts[pts["eau_potable"]]
        ex = eau[eau["expose"]]
        c = FC(r, p)
        n_c = (c["fri_max"] >= D.META["fri_seuils"]["p99"]).sum()
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(len(ex)), tr("k_exposes", lg), "house-flood-water", "blue",
                          sub=f"{pct(len(ex) / max(len(eau), 1) * 100, lg)} {tr('sur', lg)} {C.fmt(len(eau))}"),
                      kpi(C.fmt(ex["capacite"].sum()), tr("k_pop_exposee", lg), "users", "orange"),
                      kpi(C.fmt(n_c), tr("k_cantons_risque", lg), "triangle-exclamation", "red"),
                      kpi(C.fmt((ex["code"] == "COSO").sum()), tr("k_coso_exposes", lg), "solar-panel", "teal"))

    @render.ui
    def inon_pie():
        r, p = flt()
        return hc(C.pie_risque(FP(r, p), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def inon_region():
        r, p = flt()
        return hc(C.bar_risque_region(FP(r, p), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def inon_map():
        r, p = flt()
        lay = input.inon_layers()
        return plot(M.map_risque(AG("canton", r, p), FP(r, p), theme.get(), lang.get(), input.bm_inon(),
                                 r, p, show_cells="cells" in lay, show_pts="pts" in lay, height=600,
                                 commune=com()))

    @render.ui
    def inon_table():
        lg = lang.get(); r, p = flt()
        a = AG("canton", r, p)
        a = a[a["n_exposes"] > 0].sort_values("n_exposes", ascending=False)
        return html_table(a, [("canton", "c_canton", ""), ("prefecture", "c_pref", ""), ("region", "c_region", ""),
                              ("n_eau", "c_points", "int"), ("n_exposes", "c_exposes", "int"), ("part_exposes", "c_part", "pct"),
                              ("pop_ref", "c_pop", "int")], lg, max_rows=100, height=360)

    # ------------------------------------------------------------- PRIORITES
    @reactive.calc
    def prio():
        w = {"deficit": input.w_deficit(), "pop": input.w_pop(), "risque": input.w_risque(),
             "fonct": input.w_fonct(), "durable": input.w_durable()}
        r, p = flt()
        return PRIO(w, input.excl_lome(), r, p)

    @render.ui
    def prio_kpis():
        lg = lang.get()
        d = prio()
        crit = d[d["classe"] == "Critique"]
        high = d[d["classe"] == "Élevée"]
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(len(crit)), tr("k_cantons_crit", lg), "bullseye", "red",
                          sub=f"+ {C.fmt(len(high))} " + ("en priorité élevée" if lg == "fr" else "in high priority")),
                      kpi(C.fmt(crit["pop_ref"].sum()), tr("k_pop_prio", lg), "users", "orange"))

    @render.ui
    def prio_pie():
        return hc(C.pie_prio(prio(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def prio_region():
        return hc(C.bar_prio_region(prio(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def prio_table():
        lg = lang.get()
        d = prio().head(60)
        d = d.assign(rang_txt=d["rang"].astype(str))
        return html_table(d, [("rang_txt", "#", ""), ("canton", "c_canton", ""), ("prefecture", "c_pref", ""),
                              ("region", "c_region", ""), ("pop_ref", "c_pop", "int"), ("taux_desserte", "c_desserte", "pct"),
                              ("n_exposes", "c_exposes", "int"), ("score", "c_score", "dec1"), ("classe", "c_classe", "")],
                          lg, badge_col="classe", height=380)

    @render.ui
    def prio_map():
        lg = lang.get(); r, p = flt()
        d = prio().copy()
        d["nom"] = d["canton"]
        return plot(M.choropleth(d, "canton", "score", tr("i_score", lg), theme.get(), lg, input.bm_prio(), height=660,
                                 scale="prio", region=r, pref=p, commune=com(), cmin=0, cmax=100, hover_fmt=":.0f",
                                 note="priorite"))

    # ------------------------------------------------------------- RECOMMANDATIONS
    def couts():
        return {k: (input[f"cost_{k}"]() or v[0]) for k, v in K.COUTS.items()}

    def sim_params():
        return dict(horizon=input.sim_horizon(), objectif=input.sim_objectif(), cap_pmh=input.sim_cap_pmh(),
                    cap_bf=input.sim_cap_bf(), cap_pea=input.sim_cap_pea(), panne=input.sim_panne(),
                    techno=input.sim_techno(), budget=(input.sim_budget() or 0) * 1e6, protect=input.sim_protect(),
                    excl_lome=input.sim_excl_lome(), couts=couts())

    @reactive.calc
    def sim():
        r, p = flt()
        pr = PRIO(D.DEFAULT_WEIGHTS, input.sim_excl_lome(), r, p)
        return D.simulate(sim_params(), pr)

    @render.ui
    def reco_kpis():
        lg = lang.get()
        s = D.sim_summary(sim())
        eur = money(s["cout"] / K.PARITE_EUR, lg).replace("FCFA", "€" if lg == "fr" else "EUR")
        return ui.div({"class": "kpis kpis-row"},
                      kpi(money(s["cout"], lg), tr("k_invest", lg), "coins", "blue", sub=eur),
                      kpi(C.fmt(s["rehab"]), tr("k_rehab", lg), "screwdriver-wrench", "teal"),
                      kpi(C.fmt(s["neufs"]), tr("k_nouveaux", lg), "faucet-drip", "sky"),
                      kpi(C.fmt(s["gain"]), tr("k_gain", lg), "users", "orange", sub=f"{s['n_cantons']} cantons"),
                      kpi(pct(s["taux_apres"], lg, 0), tr("k_apres", lg), "droplet", "green",
                          sub=f"{tr('k_avant', lg)} : {pct(s['taux_avant'], lg, 0)}"))

    @render.ui
    def reco_signal():
        lg = lang.get()
        d = sim()
        txt, ok = report.signal_message(sim_params(), D.sim_summary(d), d, lg, territoire(lg))
        txt = txt[0].upper() + txt[1:] if txt and txt[0] != "<" else txt
        return ui.TagList(ui.HTML(txt), ui.tags.script(
            f"document.getElementById('signal').classList.toggle('ok', {str(ok).lower()});"))

    @render.ui
    def reco_note():
        lg = lang.get()
        if not cible_lome():
            return None
        return ui.div({"class": "note-lome"}, icon_svg("circle-info"), ui.span(
            "Le Grand Lomé est surtout desservi par des branchements TdE absents des données : montant à interpréter "
            "avec prudence." if lg == "fr" else
            "Greater Lomé is mainly served by TdE connections missing from the data: interpret this amount with caution."))

    @render.text
    def reco_region_title():
        lg = lang.get()
        niv = NIVEAU_LABEL[niveau_inf()][0 if lg == "fr" else 1].lower()
        return f"Investissement par {niv}" if lg == "fr" else f"Investment by {niv}"

    @render.ui
    def reco_pie():
        return hc(C.pie_invest(sim(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def reco_region():
        return hc(C.bar_cout(sim(), niveau_inf(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def reco_props():
        lg = lang.get()
        d = sim()
        items = report.proposals(D.sim_summary(d), d, lg, niveau_inf())
        icons = ["screwdriver-wrench", "faucet-drip", "map-location-dot", "house-flood-water", "clipboard-check"]
        return ui.div({"class": "props"}, *[ui.div({"class": "prop"}, ui.div({"class": "prop-ic"}, icon_svg(ic)),
                                                   ui.div({"class": "prop-txt"}, ui.HTML(t)))
                                            for ic, t in zip(icons, items)])

    @render.ui
    def reco_plan():
        lg = lang.get()
        d = sim()
        d = d[(d["cout_total"] > 0) & d["finance"]].copy()
        return html_table(d, [("canton", "c_canton", ""), ("prefecture", "c_pref", ""), ("region", "c_region", ""),
                              ("classe", "c_classe", ""), ("n_rehab", "c_rehab", "int"), ("n_neufs", "c_neufs", "int"),
                              ("cout_total", "c_cout", "M"), ("gain", "c_gain", "int")], lg, max_rows=15,
                          badge_col="classe")

    @render.download(filename=lambda: f"hydrodecision_togo_simulation_{nom_fichier()}_{input.sim_horizon()}_{lang.get()}.pdf",
                     media_type="application/pdf")
    def dl_pdf():
        d = sim()
        lg = lang.get()
        note = None
        if cible_lome():
            note = ("Le Grand Lomé est surtout desservi par des branchements TdE absents des données : montants à "
                    "interpréter avec prudence." if lg == "fr" else
                    "Greater Lomé is mainly served by TdE connections missing from the data: interpret with caution.")
        yield report.build_pdf(sim_params(), D.sim_summary(d), d, lg, territoire(lg), couts(), niveau_inf(), note)

    @render.ui
    def reco_costs():
        lg = lang.get()
        cur = couts()
        rows = []
        for k, (v, rng, st, sfr, sen) in K.COUTS.items():
            rows.append(f"<tr><td>{report.COST_NAMES[k][0 if lg == 'fr' else 1]}</td><td class='num'>{C.fmt(cur[k])}</td>"
                        f"<td class='num'>{rng}</td><td><span class='badge-s s-{st}'>{tr(st, lg)}</span></td>"
                        f"<td class='src'>{sfr if lg == 'fr' else sen}</td></tr>")
        th = "".join(f"<th>{tr(k, lg)}</th>" for k in ("c_ouvrage", "c_cout_u", "c_fourchette", "c_statut", "c_source"))
        return ui.HTML(f"<div class='tbl-wrap'><table class='tbl'><thead><tr>{th}</tr></thead>"
                       f"<tbody>{''.join(rows)}</tbody></table></div>")


app = App(app_ui, server, static_assets=WWW)
