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


def ul_html(items):
    return "<ul class='hyp'>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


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
    ui.div({"class": "col-mid"}, card("g_types_region", ui.output_ui("parc_types")), card("g_pea_etat", ui.output_ui("parc_pea")),
           card("g_pea_manque", ui.output_ui("parc_pea_manque"))),
    ui.div({"class": "col-map"}, card("g_carte_points", ui.div({"class": "map-opts"},
           ui.input_checkbox_group("parc_layers", None, {str(i): g[0] for i, g in enumerate(C.GROUPE_LABEL)},
                                   selected=["0", "1", "2"], inline=True)),
           ui.output_ui("parc_map"), tools=basemap_radio("bm_parc"), cls="map-card")),
), ui.div({"class": "grid-3eq"},
          card("g_organisme", ui.output_ui("parc_org")), card("g_coso", ui.output_ui("parc_coso")),
          card("g_coso_cout", ui.output_ui("parc_coso_cost"))), value="parc")

page_pression = ui.nav_panel("pression", ui.div(
    {"class": "local-filters"},
    ui.input_select("pres_level", L("f_niveau"), {"region": "Région", "prefecture": "Préfecture", "commune": "Commune",
                                                  "canton": "Canton"}, selected="prefecture"),
    ui.input_select("pres_indic", L("f_indic"), {"taux_couv": tr("i_couv", "fr"), "dist_moy": tr("i_dist", "fr"),
                                                  "bat_par_point": tr("i_bat_point", "fr"), "bat_non_couv": tr("i_bat_nc", "fr")})),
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
), value="inondation")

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

RECO_BUDGETS = {str(int(b / 1e9)): f"{int(b / 1e9)} milliards FCFA" for b in K.RECO_BUDGETS} | {"total": "Besoin total"}
page_reco = ui.nav_panel(
    "reco",
    ui.div({"class": "panel sim-bar reco-bar"},
           ui.div({"class": "sim-main"},
                  ui.input_radio_buttons("reco_budget", L("r_budget"), RECO_BUDGETS, selected="30", inline=True),
                  ui.input_radio_buttons("reco_horizon", L("r_horizon"), {str(h): str(h) for h in K.RECO_HORIZONS},
                                         selected=str(K.RECO_HORIZONS[-1]), inline=True)),
           ui.div({"class": "map-note"}, L("r_note"))),
    ui.div({"class": "signal", "id": "signal"},
           ui.div({"class": "signal-ic"}, icon_svg("bell")),
           ui.div({"class": "signal-body"}, ui.div({"class": "signal-tag"}, L("signal_tag")), ui.output_ui("reco_signal"))),
    ui.output_ui("reco_kpis"),
    card("r_comparaison", ui.output_ui("reco_compare")),
    ui.div({"class": "grid-2"}, card("g_invest_pie", ui.output_ui("reco_pie")), card("r_par_region", ui.output_ui("reco_region"))),
    card("g_propositions", ui.output_ui("reco_props")),
    card("g_plan", ui.output_ui("reco_plan")),
    ui.tags.details({"class": "panel adv-costs"}, ui.tags.summary(L("r_hyp")), ui.output_ui("reco_costs")),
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
           ui.div({"class": "min-name"}, ui.span(K.MINISTERE["fr"], {"data-min": "1"}), f" ({K.MINISTERE_SIGLE})" if K.MINISTERE_SIGLE else "")),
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
                   f"window.MIN = {json.dumps(K.MINISTERE, ensure_ascii=False)};"),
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
                                ui.div({"class": "title-actions"},
                                       ui.tags.button({"type": "button", "id": "btn-reco", "class": "btn btn-details btn-reco"},
                                                      icon_svg("lightbulb"), L("btn_reco")),
                                       ui.input_action_button("btn_details", L("details"), icon=icon_svg("circle-info"),
                                                              class_="btn-details"))),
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
        ui.update_select("pres_indic", choices={"taux_couv": tr("i_couv", lg), "dist_moy": tr("i_dist", lg),
                                                "bat_par_point": tr("i_bat_point", lg), "bat_non_couv": tr("i_bat_nc", lg)},
                         selected=input.pres_indic())
        ui.update_radio_buttons("reco_budget", choices={str(int(b / 1e9)): (f"{int(b / 1e9)} milliards FCFA" if lg == "fr"
                                                                              else f"FCFA {int(b / 1e9)} billion") for b in K.RECO_BUDGETS}
                                | {"total": tr("r_total", lg)}, selected=input.reco_budget(), inline=True)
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
                      kpi(C.fmt(n["n_bat"]), tr("k_bat", lg), "house", "blue",
                          sub=tr("k_pop_info", lg, y=date_label(*ym(), lg), n=C.fmt(n["pop_ref"]))),
                      kpi(C.fmt(n["n_eau"]), tr("k_points", lg), "faucet-drip", "teal"),
                      kpi(pct(n["taux_couv"], lg), tr("k_couv", lg), "droplet", "sky",
                          sub=f"{tr('k_dist', lg)} : {C.fmt(n['dist_moy'])} m" if lg == "fr" else f"{tr('k_dist', lg)}: {C.fmt(n['dist_moy'])} m"),
                      kpi(C.fmt(n["bat_non_couv"]), tr("k_bat_nc", lg), "triangle-exclamation", "orange"),
                      kpi(C.fmt(crit), tr("k_cantons_crit", lg), "bullseye", "red"))

    @render.ui
    def acc_bar():
        r, p = flt()
        a = AG(niveau_inf(), r, p)
        a = a.sort_values("taux_couv").head(15)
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
        return plot(M.choropleth(a, lvl, "taux_couv", tr("i_couv", lg), theme.get(), lg, input.bm_acc(),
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
                      kpi(C.fmt(ko), tr("k_pea_ko", lg), "triangle-exclamation", "alert",
                          sub=" · ".join(f"{k} {C.fmt(v)}" for k, v in
                                         pea[pea["fonctionnel"] == "Non"].groupby(
                                             pea["prefecture" if r else "region"].astype(str)).size()
                                         .sort_values(ascending=False).head(5).items())),
                      kpi(f"{recv} / {len(cs)}", tr("k_coso", lg), "solar-panel", "sky",
                          sub=f"{pct(noplan, lg, 0)} {tr('k_coso_plan', lg)}"))

    @render.ui
    def parc_types():
        r, p = flt()
        return hc(C.bar_types_region(FP(r, p), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def parc_pea():
        r, p = flt()
        col = "canton_label" if p else "prefecture" if r else "region"
        return hc(C.bar_pea_etat(FP(r, p), col, theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def parc_pea_manque():
        r, p = flt()
        return hc(C.bar_pea_manque(FP(r, p), theme.get(), lang.get(), height=240), lang.get())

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

    # ------------------------------------------------------------- PRESSION
    @reactive.calc
    def pres_agg():
        r, p = flt()
        return AG(input.pres_level(), r, p)

    @render.ui
    def pres_kpis():
        lg = lang.get(); r, p = flt()
        n = NAT(r, p)
        return ui.div({"class": "kpis"},
                      kpi(pct(n["taux_couv"], lg), tr("i_couv", lg), "droplet", "sky",
                          sub=f"{C.fmt(n['n_bat_couv'])} / {C.fmt(n['n_bat'])}"),
                      kpi(C.fmt(n["bat_non_couv"]), tr("k_bat_nc", lg), "triangle-exclamation", "orange"),
                      kpi(f"{C.fmt(n['dist_moy'])} m", tr("k_dist", lg), "route", "blue"),
                      kpi(C.fmt(n["bat_par_point"]), tr("k_bat_point", lg), "house", "teal"))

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
                           scale=scale, region=r, pref=p, commune=com(), cmin=0 if v == "taux_couv" else None,
                           cmax=100 if v == "taux_couv" else None, hover_fmt=hf)
        note = ui.div({"class": "map-note"}, tr("commune_map", lg)) if lvl == "commune" else None
        return ui.TagList(note, plot(fig))

    @render.ui
    def pres_norme():
        return hc(C.donut_distance(pres_agg(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def pres_table():
        lg = lang.get()
        a = pres_agg().sort_values("taux_couv")
        cols = [("nom", "c_nom", "")]
        if input.pres_level() != "region":
            cols.append(("region", "c_region", ""))
        cols += [("n_bat", "c_bat", "int"), ("pop_ref", "c_pop_info", "int"), ("n_eau", "c_points", "int"), ("taux_couv", "c_couv", "pct"),
                 ("bat_non_couv", "c_bat_nc", "int"), ("dist_moy", "c_dist", "int"), ("bat_par_point", "c_bat_point", "int")]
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
                      kpi(C.fmt(crit["bat_non_couv"].sum()), tr("k_bat_nc_prio", lg), "house", "orange"))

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
                              ("region", "c_region", ""), ("n_bat", "c_bat", "int"), ("pop_ref", "c_pop_info", "int"),
                              ("taux_couv", "c_couv", "pct"),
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

    # ------------------------------------------------------------- RECOMMANDATIONS (figees)
    def scen_key():
        return f"{input.reco_horizon()}_{input.reco_budget()}"

    def scen():
        return D.RECO["scenarios"][scen_key()]

    def budget_txt(b, lg):
        return tr("r_total", lg) if b is None else money(b, lg)

    @render.ui
    def reco_signal():
        lg = lang.get(); sc = scen(); h = input.reco_horizon()
        tot = D.RECO["scenarios"][f"{h}_total"]
        cant = D.RECO_CANTONS
        top = cant[(cant["horizon"] == int(h)) & cant["cid"].isin(sc["cantons"][:3])].set_index("cid").reindex(sc["cantons"][:3])["canton"]
        tete = ", ".join(top.dropna())
        if lg == "fr":
            debut = (f"Avec <b>{budget_txt(sc['budget'], lg)}</b> d'ici <b>{h}</b>" if sc["budget"] is not None else
                     f"Pour couvrir les bâtiments d'ici <b>{h}</b>, il faut <b>{money(sc['cout'], lg)}</b>")
            txt = (f"{debut} : réparer <b>{C.fmt(sc['rehab'])}</b> PEA, construire "
                   f"<b>{C.fmt(sc['neufs_pv'])}</b> forages solaires et <b>{C.fmt(sc['neufs_pmh'])}</b> pompes manuelles dans "
                   f"<b>{sc['n_cantons']}</b> cantons, en commençant par {tete}. La part des bâtiments couverts passe de "
                   f"<b>{pct(sc['couv_avant'], lg, 0)}</b> à <b>{pct(sc['couv_apres'], lg, 0)}</b> (hors Grand Lomé).")
            if sc["budget"] is not None:
                txt += f" Besoin total pour tout couvrir : {money(tot['cout'], lg)}."
        else:
            debut = (f"With <b>{budget_txt(sc['budget'], lg)}</b> by <b>{h}</b>" if sc["budget"] is not None else
                     f"Covering buildings by <b>{h}</b> takes <b>{money(sc['cout'], lg)}</b>")
            txt = (f"{debut}: repair <b>{C.fmt(sc['rehab'])}</b> stand-alone posts, build "
                   f"<b>{C.fmt(sc['neufs_pv'])}</b> solar boreholes and <b>{C.fmt(sc['neufs_pmh'])}</b> handpumps in "
                   f"<b>{sc['n_cantons']}</b> cantons, starting with {tete}. The share of covered buildings rises from "
                   f"<b>{pct(sc['couv_avant'], lg, 0)}</b> to <b>{pct(sc['couv_apres'], lg, 0)}</b> (excluding Greater Lomé).")
            if sc["budget"] is not None:
                txt += f" Full need to cover everyone: {money(tot['cout'], lg)}."
        return ui.HTML(txt)

    @render.ui
    def reco_kpis():
        lg = lang.get(); sc = scen()
        eur = money(sc["cout"] / K.PARITE_EUR, lg).replace("FCFA", "€" if lg == "fr" else "EUR")
        return ui.div({"class": "kpis kpis-row"},
                      kpi(money(sc["cout"], lg), tr("k_invest", lg), "coins", "blue", sub=eur),
                      kpi(C.fmt(sc["rehab"]), tr("k_rehab", lg), "screwdriver-wrench", "teal"),
                      kpi(C.fmt(sc["neufs_pv"] + sc["neufs_pmh"]), tr("k_nouveaux", lg), "faucet-drip", "sky",
                          sub=f"{C.fmt(sc['neufs_pv'])} {tr('r_pv', lg)} · {C.fmt(sc['neufs_pmh'])} {tr('r_pmh', lg)}"),
                      kpi(C.fmt(sc["gain"]), tr("k_gain", lg), "house", "orange", sub=f"{sc['n_cantons']} cantons"),
                      kpi(pct(sc["couv_apres"], lg, 0), tr("k_apres", lg), "droplet", "green",
                          sub=f"{tr('k_avant', lg)} : {pct(sc['couv_avant'], lg, 0)}"))

    @render.ui
    def reco_compare():
        lg = lang.get(); cur = scen_key()
        hs = [str(h) for h in K.RECO_HORIZONS]
        bs = [str(int(b / 1e9)) for b in K.RECO_BUDGETS] + ["total"]
        th = (f"<th>{tr('r_budget', lg)}</th>" + "".join(
            f"<th class='num'>{h} · {x}</th>" for h in hs for x in
            ((tr('k_apres', lg).split(' ')[0] + ' %') if False else ("Couverture" if lg == "fr" else "Coverage"),
             "Ouvrages neufs" if lg == "fr" else "New facilities", "Cantons", "Coût" if lg == "fr" else "Cost")))
        rows = []
        for b in bs:
            cells = []
            for h in hs:
                sc = D.RECO["scenarios"][f"{h}_{b}"]
                sel = " class='num sel'" if f"{h}_{b}" == cur else " class='num'"
                cells += [f"<td{sel}>{pct(sc['couv_apres'], lg, 0)}</td>", f"<td{sel}>{C.fmt(sc['neufs_pv'] + sc['neufs_pmh'])}</td>",
                          f"<td{sel}>{sc['n_cantons']}</td>", f"<td{sel}>{money(sc['cout'], lg)}</td>"]
            lab = tr("r_total", lg) if b == "total" else (f"{b} milliards FCFA" if lg == "fr" else f"FCFA {b} billion")
            rows.append(f"<tr><td><b>{lab}</b></td>{''.join(cells)}</tr>")
        return ui.HTML(f"<div class='tbl-wrap'><table class='tbl tbl-compare'><thead><tr>{th}</tr></thead>"
                       f"<tbody>{''.join(rows)}</tbody></table></div>")

    @render.ui
    def reco_pie():
        return hc(C.pie_reco(scen(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def reco_region():
        return hc(C.bar_reco_region(scen(), theme.get(), lang.get(), height=300), lang.get())

    @render.ui
    def reco_props():
        lg = lang.get(); sc = scen()
        noplan = (~D.COSO["plan_maintenance"]).mean() * 100
        regs = ", ".join(list(sc["par_region"])[:3])
        if lg == "fr":
            items = [f"<b>Réparer d'abord</b> : {C.fmt(sc['rehab'])} PEA auxquels il manque la pompe ou le réservoir.",
                     f"<b>Construire</b> : {C.fmt(sc['neufs_pv'])} forages solaires là où les bâtiments non couverts sont nombreux, "
                     f"{C.fmt(sc['neufs_pmh'])} pompes manuelles dans les petits villages.",
                     f"<b>Régions à financer en premier</b> : {regs}.",
                     f"<b>Protéger</b> {C.fmt(sc['protect'])} points d'eau exposés à la pollution par les crues (tête de forage surélevée, "
                     "dalle, drainage, contrôle de l'eau après chaque crue).",
                     f"<b>Entretenir</b> : un plan et un fonds d'entretien pour chaque ouvrage ({noplan:.0f} % des forages COSO n'ont pas de plan)."]
        else:
            items = [f"<b>Repair first</b>: {C.fmt(sc['rehab'])} stand-alone posts missing their pump or tank.",
                     f"<b>Build</b>: {C.fmt(sc['neufs_pv'])} solar boreholes where uncovered buildings are numerous, "
                     f"{C.fmt(sc['neufs_pmh'])} handpumps in small villages.",
                     f"<b>Regions to fund first</b>: {regs}.",
                     f"<b>Protect</b> {C.fmt(sc['protect'])} water points exposed to flood pollution (raised wellhead, apron, "
                     "drainage, water testing after each flood).",
                     f"<b>Maintain</b>: a maintenance plan and fund for every facility ({noplan:.0f}% of COSO boreholes have none)."]
        icons = ["screwdriver-wrench", "faucet-drip", "map-location-dot", "house-flood-water", "clipboard-check"]
        return ui.div({"class": "props"}, *[ui.div({"class": "prop"}, ui.div({"class": "prop-ic"}, icon_svg(ic)),
                                                   ui.div({"class": "prop-txt"}, ui.HTML(t)))
                                            for ic, t in zip(icons, items)])

    @render.ui
    def reco_plan():
        lg = lang.get(); sc = scen(); h = int(input.reco_horizon())
        d = D.RECO_CANTONS[D.RECO_CANTONS["horizon"] == h].set_index("cid").reindex(sc["cantons"]).reset_index()
        d = d.assign(rang_txt=[str(i + 1) for i in range(len(d))])
        return html_table(d, [("rang_txt", "#", ""), ("canton", "c_canton", ""), ("prefecture", "c_pref", ""), ("region", "c_region", ""),
                              ("classe", "c_classe", ""), ("n_rehab", "c_rehab", "int"), ("n_pv", "c_pv", "int"),
                              ("n_pmh", "c_pmh", "int"), ("n_protect", "c_protect", "int"), ("cout_total", "c_cout", "M"),
                              ("gain_total", "c_gain", "int")], lg, max_rows=20, badge_col="classe")

    @render.ui
    def reco_costs():
        lg = lang.get()
        hy = D.RECO["hypotheses"]
        keys = ["PV", "PMH", "PEA_REHAB", "PROTECT", "ENTRETIEN"]
        rows = []
        for k in keys:
            v, rng, st, sfr, sen = K.COUTS[k]
            rows.append(f"<tr><td>{report.COST_NAMES[k][0 if lg == 'fr' else 1]}</td><td class='num'>{C.fmt(v)}</td>"
                        f"<td class='num'>{rng}</td><td><span class='badge-s s-{st}'>{tr(st, lg)}</span></td>"
                        f"<td class='src'>{sfr if lg == 'fr' else sen}</td></tr>")
        th = "".join(f"<th>{tr(k, lg)}</th>" for k in ("c_ouvrage", "c_cout_u", "c_fourchette", "c_statut", "c_source"))
        if lg == "fr":
            hyp = ul_html([
                "Cantons traités dans l'ordre du score de priorité (poids par défaut, Grand Lomé exclu) ; un canton est financé "
                "en entier ou pas du tout, un canton trop cher pour le reliquat est sauté.",
                "1. Réparer les PEA à remettre en état du canton ; les bâtiments situés dans le rayon d'un PEA réparé deviennent couverts.",
                f"2. Regrouper les bâtiments encore non couverts en zones carrées inscrites dans le rayon d'accès "
                f"({hy['rayon_urbain'] * 1.414:.0f} m de côté en ville, {hy['rayon_rural'] * 1.414:.0f} m en zone rurale).",
                f"3. Dans chaque zone : forages solaires (en ville, ou à partir de {hy['seuil_pv']} bâtiments non couverts), "
                f"sinon pompes manuelles, à raison de {hy['cap_bat']['PV']} ou {hy['cap_bat']['PMH']} bâtiments par ouvrage "
                "(norme de 500 ou 250 habitants, avec 3,3 habitants par bâtiment en moyenne).",
                f"4. Zones de moins de {hy['seuil_isole']} bâtiments : habitat isolé, non équipé (à traiter au cas par cas).",
                "5. Protéger les points d'eau du canton exposés à la pollution par les crues ; fonds d'entretien annuel de chaque "
                f"nouvel ouvrage jusqu'à l'échéance (à partir de {hy['annee_depart']}).",
                f"Les bâtiments croissent de {hy['croissance'] * 100:.1f} % par an".replace(".", ",") + " (comme la population) depuis la date "
                "des images (2023) jusqu'à l'échéance."])
        else:
            hyp = ul_html([
                "Cantons handled in priority score order (default weights, Greater Lomé excluded); a canton is funded in full or "
                "not at all, and a canton too costly for the remaining budget is skipped.",
                "1. Repair the canton's stand-alone posts to restore; buildings within reach of a repaired post become covered.",
                f"2. Group still-uncovered buildings into square zones inscribed in the access radius ({hy['rayon_urbain'] * 1.414:.0f} m "
                f"sides in towns, {hy['rayon_rural'] * 1.414:.0f} m in rural areas).",
                f"3. In each zone: solar boreholes (in towns, or from {hy['seuil_pv']} uncovered buildings), otherwise handpumps, "
                f"at {hy['cap_bat']['PV']} or {hy['cap_bat']['PMH']} buildings per facility (500 or 250-person standard, "
                "3.3 people per building on average).",
                f"4. Zones with fewer than {hy['seuil_isole']} buildings: scattered housing, not equipped (case by case).",
                "5. Protect the canton's water points exposed to flood pollution; annual maintenance fund for each new facility "
                f"up to the target year (from {hy['annee_depart']}).",
                f"Buildings grow by {hy['croissance'] * 100:.1f}% a year (like population) from the imagery date (2023) to the target year."])
        return ui.HTML(hyp + f"<div class='tbl-wrap'><table class='tbl'><thead><tr>{th}</tr></thead>"
                       f"<tbody>{''.join(rows)}</tbody></table></div>")


app = App(app_ui, server, static_assets=WWW)
