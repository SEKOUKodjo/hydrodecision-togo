"""
=============================================================================
 Tableau de bord d'aide a la decision : acces a l'eau potable au Togo
 Page unique (FR / EN, theme clair / sombre)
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
import methodo
import maps as M
from i18n import tr, mod, js_dict, abbr, GLOSSAIRE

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


def card(title_key, *body, cls="", tools=None):  # noqa: D401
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



BASEMAPS = ("clair", "sombre", "sat", "osm", "aucun")
DEF_W = D.DEFAULT_WEIGHTS


def ab(txt: str) -> str:
    """Rend cliquables les sigles connus d'un texte."""
    for sg in GLOSSAIRE:
        txt = re.sub(rf"\b{sg}\b", abbr(sg), txt)
    return txt


# ---------------------------------------------------------------------------
# Mise en page : une seule page
# ---------------------------------------------------------------------------
map_tools = ui.div(
    {"class": "map-overlay"},
    ui.div({"class": "map-filters"},
           ui.div({"class": "mf-title"}, icon_svg("sliders"), L("filtres"),
                  ui.input_action_button("f_reset", None, icon=icon_svg("rotate-left"), class_="mf-reset", title="Réinitialiser")),
           ui.input_select("f_region", L("f_region"), {"": "Toutes", **{r: r for r in D.REGIONS}}),
           ui.input_select("f_pref", L("f_prefecture"), {"": "Toutes"}),
           ui.input_select("f_com", L("f_commune"), {"": "Toutes"})),
    ui.div({"class": "map-mode"},
           ui.input_radio_buttons("map_ind", None, {"taux_couv": tr("m_couv", "fr"), "dist_moy": tr("m_dist", "fr")},
                                  selected="taux_couv", inline=True)),
)

page = ui.div(
    {"class": "one-page"},
    ui.div({"class": "op-kpi"}, ui.output_ui("kpis"),
           ui.div({"class": "panel mini-crit"},
                  ui.div({"class": "card-head"}, ui.h3(L("g_mini_crit")),
                         ui.tags.a({"href": "#", "class": "voir-tout", "data-volet": "prio"}, L("voir_tout"))),
                  ui.output_ui("mini_crit"))),
    ui.div({"class": "op-mid"},
           card("g_desserte_region", ui.output_ui("g_couv")),
           card("g_distance", ui.output_ui("g_dist")),
           card("g_ouvrages", ui.output_ui("g_ouv"))),
    ui.div({"class": "op-map panel map-card"},
           ui.div({"class": "card-head"}, ui.h3(L("g_carte_unique")),
                  ui.input_radio_buttons("bm", None, {b: tr(f"bm_{b}", "fr") for b in BASEMAPS}, selected=K.FOND_DEFAUT, inline=True)),
           ui.div({"class": "map-wrap"}, ui.output_ui("carte"), map_tools),
           ui.div({"class": "map-note"}, ui.span({"class": "crit-line"}), L("contour_crit"))),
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
                   f"window.GLOSS = {json.dumps({k: {'fr': v[0], 'en': v[1]} for k, v in GLOSSAIRE.items()}, ensure_ascii=False)};"),
    ui.include_js(WWW / "app.js"),
    ui.tags.title(K.APP_NAME),
)

app_ui = ui.page_fluid(
    head,
    ui.div({"class": "main main-one"},
           ui.div({"class": "content"},
                  ui.div({"class": "titlecard"},
                         ui.div({"class": "tc-left"}, ui.img(src="logo_gauche.png", class_="tc-logo", alt=""),
                                ui.h1(L("t_page")), ui.output_ui("filter_chip", inline=True)),
                         ui.div({"class": "title-actions"},
                                ui.div({"class": "lang-switch"}, ui.tags.button("FR", {"data-lang": "fr", "class": "on"}),
                                       ui.tags.button("EN", {"data-lang": "en"})),
                                ui.tags.button({"class": "theme-btn", "id": "theme-btn", "title": "Thème"},
                                               ui.span({"class": "ic-sun"}, icon_svg("sun")), ui.span({"class": "ic-moon"}, icon_svg("moon"))),
                                ui.input_action_button("btn_details", L("details"), icon=icon_svg("circle-info"),
                                                       class_="btn-details"),
                                ui.tags.button({"type": "button", "id": "btn-fs", "class": "btn-fs", "title": "Plein écran"},
                                               icon_svg("expand")))),
                  page)),
    class_="p-0",
)


# ---------------------------------------------------------------------------
# Serveur
# ---------------------------------------------------------------------------
def server(input, output, session):
    lang = reactive.value("fr")
    theme = reactive.value("light")

    def flt():
        return (input.f_region() or None), (input.f_pref() or None), (input.f_com() or None)

    def cible_lome():
        r, p, c = flt()
        p = p or (D.commune_pref(c) if c else None)
        return p in K.GRAND_LOME

    def niveau():
        r, p, c = flt()
        return "canton" if c else "commune" if p else "prefecture" if r else "region"

    def territoire(lg):
        r, p, c = flt()
        if c:
            n = D.COMMUNE_LABEL.get(c, c)
            return f"Commune {n}" if lg == "fr" else f"{n} municipality"
        if p:
            n = D.PREF_LABEL.get(p, p)
            return f"Préfecture de {n}" if lg == "fr" else f"{n} prefecture"
        if r:
            return f"Région {r}" if lg == "fr" else f"{r} region"
        return "Togo"

    @reactive.calc
    def prio():
        r, p, c = flt()
        return D.priority(DEF_W, not cible_lome(), r, p, commune=c)

    @reactive.calc
    def prio_nat():
        return D.priority(DEF_W, True)

    # ---------------- langue, theme, filtres
    @reactive.effect
    @reactive.event(input.lang)
    def _lang():
        lg = input.lang() if input.lang() in ("fr", "en") else "fr"
        lang.set(lg)
        ui.update_radio_buttons("bm", choices={b: tr(f"bm_{b}", lg) for b in BASEMAPS}, selected=input.bm(), inline=True)
        ui.update_radio_buttons("map_ind", choices={"taux_couv": tr("m_couv", lg), "dist_moy": tr("m_dist", lg)},
                                selected=input.map_ind(), inline=True)
        ui.update_select("f_region", choices={"": tr("f_toutes", lg), **{r: r for r in D.REGIONS}}, selected=input.f_region())
        ui.update_select("f_pref", choices={"": tr("f_toutes", lg), **dict(D.prefectures(input.f_region() or None))},
                         selected=input.f_pref())
        ui.update_select("f_com", choices={"": tr("f_toutes", lg),
                                           **dict(D.communes(input.f_region() or None, input.f_pref() or None))},
                         selected=input.f_com())

    @reactive.effect
    @reactive.event(input.theme)
    def _theme():
        theme.set("dark" if input.theme() == "dark" else "light")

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

    @render.ui
    def filter_chip():
        r, p, c = flt()
        if not (r or p or c):
            return None
        return ui.span({"class": "chip-filter"}, icon_svg("filter"), territoire(lang.get()))

    @reactive.effect
    @reactive.event(input.btn_details)
    def _details():
        lg = lang.get()
        lab = (("Résumé", "Méthodologie", "Priorités et recommandations") if lg == "fr" else
               ("Summary", "Methodology", "Priorities and recommendations"))
        onglets = ("<div class='dt-tabs'>" + "".join(f"<button type='button' data-volet='{k}' class='{'on' if i == 0 else ''}'>{t}</button>"
                                                     for i, (k, t) in enumerate(zip(("resume", "methodo", "prio"), lab))) + "</div>")
        v1 = f"<div class='dt-volet' data-volet='resume'>{methodo.resume(lg)}</div>"
        v2 = f"<div class='dt-volet' data-volet='methodo' style='display:none'>{methodo.build(lg)}<p class='map-note'>{tr('src_note', lg)}</p></div>"
        v3 = (f"<div class='dt-volet' data-volet='prio' style='display:none'>{methodo.criteres(lg)}"
              f"<h5 class='dt-h'>{tr('g_critiques', lg)} : {territoire(lg)}</h5><p class='map-note'>{tr('plan_note', lg)}</p>"
              + tab_crit() + "</div>")
        ui.modal_show(ui.modal(ui.HTML(onglets + v1 + v2 + v3),
                               title=("Détails" if lg == "fr" else "Details"),
                               size="xl", easy_close=True, footer=ui.modal_button(tr("close", lg))))

    # ---------------- indicateurs
    @render.ui
    def kpis():
        lg = lang.get(); r, p, c = flt()
        n = D.national(r, p, commune=c)
        pts = D.filt_points(r, p, commune=c)
        eau = pts[pts["eau_potable"]]
        pea = pts[pts["code"] == "PEA"]
        ko = int((pea["fonctionnel"] == "Non").sum())
        col = "prefecture" if r else "region"
        det = " · ".join(f"{k} {C.fmt(v)}" for k, v in pea[pea["fonctionnel"] == "Non"].groupby(pea[col].astype(str)).size()
                         .sort_values(ascending=False).head(5).items())
        expo = int(eau["expose"].sum())
        nloc = int(eau["fri"].notna().sum()) or 1
        vc = eau["code"].astype(str).value_counts()
        comp = " · ".join(f"{abbr(k) if k in GLOSSAIRE else ('Châteaux' if lg == 'fr' else 'Towers')} {C.fmt(vc.get(k, 0))}"
                          for k in ("PMH", "BF", "PEA", "CHATEAU", "COSO") if vc.get(k, 0))
        return ui.div({"class": "kpis"},
                      kpi(pct(n["taux_couv"], lg), tr("kc_couv", lg), "house-circle-check", "sky"),
                      kpi(f"{C.fmt(n['dist_moy'])} m", tr("kc_dist", lg), "person-walking", "blue"),
                      kpi(C.fmt(n["n_eau"]), tr("kc_points", lg), "faucet-drip", "teal"),
                      kpi(C.fmt(ko), ui.HTML(ab(tr("kc_pea", lg))), "screwdriver-wrench", "alert"),
                      kpi(C.fmt(expo), tr("kc_expo", lg), "house-flood-water", "orange"))

    # ---------------- graphiques
    @render.ui
    def g_couv():
        r, p, c = flt()
        a = D.aggregate(niveau(), r, p, commune=c).sort_values("taux_couv").head(10)
        return hc(C.bar_desserte(a, theme.get(), lang.get(), height=max(200, min(22 * len(a) + 55, 300))), lang.get())

    @render.ui
    def g_dist():
        r, p, c = flt()
        return hc(C.bar_distance(D.filt_cantons(r, p, commune=c), theme.get(), lang.get(), height=215), lang.get())

    @render.ui
    def g_ouv():
        r, p, c = flt()
        d = D.plan_filtre(r, p, c)
        col = "canton" if (p or c) else "prefecture" if r else "region"
        return hc(C.bar_ouvrages(d, col, theme.get(), lang.get(), height=245, top=8), lang.get())

    # ---------------- carte
    @render.ui
    def carte():
        lg = lang.get(); r, p, c = flt()
        lvl = "canton" if (r or p or c) else "prefecture"
        a = D.aggregate(lvl, r, p, commune=c)
        if lvl == "canton":
            pl = D.plan_par("canton")
            a = a.join(pl, on="cid")
            pr = prio_nat().set_index("cid")[["classe", "rang", "score"]]
            a = a.join(pr, on="cid")
        else:
            a = a.join(D.plan_par("prefecture"), on="pref_key")
            nc = prio_nat()[prio_nat()["classe"] == "Critique"].groupby("pref_key").size()
            a["n_crit"] = a["pref_key"].map(nc).fillna(0)
        v = input.map_ind() or "taux_couv"
        lab = tr("i_couv", lg) if v == "taux_couv" else tr("i_dist", lg)
        crit = prio_nat()
        crit = crit[crit["classe"] == "Critique"]
        if r:
            crit = crit[crit["region"] == r]
        if p:
            crit = crit[crit["pref_key"] == p]
        extra = M.contour_critiques(crit["cid"], lg)
        fig = M.choropleth(a, lvl, v, lab, theme.get(), lg, input.bm(), height=720,
                           scale="div" if v == "taux_couv" else "seq", region=r, pref=p, commune=c,
                           cmin=0 if v == "taux_couv" else None, cmax=100 if v == "taux_couv" else None,
                           hover_fmt=":.1f" if v == "taux_couv" else ":,.0f", note="fiche", extra_traces=extra,
                           decalage_px=120)
        return plot(fig)

    # ---------------- mini tableau des cantons critiques (colonne de gauche)
    @render.ui
    def mini_crit():
        lg = lang.get(); r, p, c = flt()
        d = D.plan_filtre(r, p, c)
        d = d.sort_values("rang").head(10)
        if d.empty:
            return ui.div({"class": "empty"}, "Aucun canton classé" if lg == "fr" else "No ranked canton")
        cv = D.aggregate("canton").set_index("cid")["taux_couv"]
        rows = "".join(
            f"<tr><td class='nom' title='{x.canton}'>{x.canton}</td>"
            f"<td class='num'>{pct(cv.get('|'.join(x.membres.split('|')[:2]), np.nan), lg, 0)}</td>"
            f"<td class='num sc p-{x.classe}' title='{x.classe}'>{C.fmt(x.score)}</td></tr>"
            for x in d.itertuples())
        th = ("<th>Canton</th><th class='num'>" + ("Couverts" if lg == "fr" else "Covered") + "</th><th class='num'>Score</th>")
        return ui.HTML(f"<table class='tbl mini'><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table>")

    # ---------------- tableau des cantons prioritaires (fenetre Details)
    def tab_crit():
        lg = lang.get(); r, p, c = flt()
        d = D.plan_filtre(r, p, c)
        d = d[d["classe"].isin(["Critique", "Élevée"])].sort_values("rang")
        ag = D.aggregate("canton").set_index("cid")
        first = ["|".join(m.split("|")[:2]) for m in d["membres"]]
        d = d.assign(couv=[ag["taux_couv"].get(f, np.nan) for f in first],
                     nc=[sum(ag["bat_non_couv"].get("|".join(m.split("|")[i:i + 2]), 0) for i in range(0, len(m.split("|")), 2)) for m in d["membres"]],
                     dist=[ag["dist_moy"].get(f, np.nan) for f in first],
                     rang_txt=[str(i + 1) for i in range(len(d))])
        if d.empty:
            return ("<div class='empty'>" + ("Aucun canton critique ou prioritaire dans ce territoire." if lg == "fr"
                    else "No critical or high-priority canton in this area.") + "</div>")
        cols = [("rang_txt", "#", ""), ("canton", "c_canton", ""), ("prefecture", "c_pref", ""), ("region", "c_region", ""),
                ("classe", "c_classe", ""), ("couv", "c_couv2", "pct"), ("nc", "c_bat_nc", "int"), ("dist", "c_dist", "int"),
                ("n_rehab", "s_rehab", "int"), ("n_pv", "s_pv", "int"), ("n_pmh", "s_pmh", "int"), ("n_protect", "c_protect2", "int")]
        h = html_table(d, cols, lg, max_rows=80, badge_col="classe", height=420)
        return ab(str(h))


app = App(app_ui, server, static_assets=WWW)
