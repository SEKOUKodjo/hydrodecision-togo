"""
Graphiques Highcharts (interactifs : un clic sur une modalite de la legende
la masque). Formes simples et lisibles par tous : anneaux, camemberts, barres.
Chaque fonction renvoie un dictionnaire d'options Highcharts.
"""
from __future__ import annotations

import copy

import numpy as np
import pandas as pd

import config as K
from i18n import tr, cat, mod, money, money_unit, GROUPE_LABEL  # noqa: F401  (GROUPE_LABEL reexporte)
import notes as N

FONT = "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"


def fmt(v, dec=0):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    return f"{v:,.{dec}f}".replace(",", " ")


def type_color(code, theme):
    return K.CAT[theme][K.TYPE_ORDRE.index(code)]


def base(theme: str, kind: str, height=320, legend=True) -> dict:
    ink = K.INK[theme]
    axis = {"labels": {"style": {"color": ink["muted"], "fontSize": "11px"}}, "gridLineColor": ink["grid"],
            "lineColor": ink["axis"], "tickColor": ink["axis"], "title": {"text": None}}
    return {
        "chart": {"type": kind, "height": height, "backgroundColor": "transparent",
                  "style": {"fontFamily": FONT}, "spacing": [8, 6, 6, 6]},
        "title": {"text": None}, "credits": {"enabled": False},
        "legend": {"enabled": legend, "itemStyle": {"color": ink["text"], "fontWeight": "500", "fontSize": "11.5px"},
                   "itemHiddenStyle": {"color": ink["axis"]}, "itemHoverStyle": {"color": K.UI["accent"]}},
        "tooltip": {"backgroundColor": "#ffffff" if theme == "light" else "#222b36", "borderColor": ink["axis"],
                    "borderRadius": 8, "style": {"color": ink["text"], "fontSize": "12px"}, "shadow": False},
        "xAxis": copy.deepcopy(axis), "yAxis": dict(copy.deepcopy(axis), gridLineDashStyle="Dot"),
        "plotOptions": {"series": {"borderWidth": 0, "animation": {"duration": 400}},
                        "bar": {"borderRadius": 4, "pointPadding": 0.08, "groupPadding": 0.12},
                        "column": {"borderRadius": 4},
                        "pie": {"borderColor": "#ffffff" if theme == "light" else "#16212B", "borderWidth": 2}},
        "exporting": {"enabled": False, "buttons": {"contextButton": {
            "menuItems": ["downloadPNG", "downloadJPEG", "downloadSVG"],
            "theme": {"fill": "transparent"}, "symbolStroke": ink["muted"]}}},
        "navigation": {"menuStyle": {"background": "#ffffff" if theme == "light" else "#1B2833"},
                       "menuItemStyle": {"color": ink["text"]}},
    }


def empty(theme, lang, height=260):
    o = base(theme, "bar", height, legend=False)
    o["series"] = []
    o["title"] = {"text": tr("no_data", lang), "verticalAlign": "middle",
                  "style": {"color": K.INK[theme]["muted"], "fontSize": "13px", "fontWeight": "400"}}
    return o


def note(pt: dict, n):
    """Ajoute le commentaire (titre, texte) affiche au clic sur l'element."""
    if n:
        pt["ctitle"], pt["cnote"] = n[0], N.accord(n[1])
    return pt


def donut(labels, values, colors, theme, lang, height=300, center_text=None, inner="56%", unit="", notes=None):
    if not len(values) or float(np.sum(values)) == 0:
        return empty(theme, lang, height)
    o = base(theme, "pie", height)
    o["series"] = [{"name": unit or " ", "innerSize": inner, "showInLegend": True,
                    "data": [note({"name": l, "y": float(v), "color": c}, notes[i] if notes else None)
                             for i, (l, v, c) in enumerate(zip(labels, values, colors))],
                    "dataLabels": {"enabled": True, "distance": -16, "format": "{point.percentage:.0f} %",
                                   "filter": {"property": "percentage", "operator": ">", "value": 6},
                                   "style": {"color": "#ffffff", "textOutline": "none", "fontSize": "12px",
                                             "fontWeight": "600"}}}]
    o["tooltip"]["pointFormat"] = "<b>{point.y:,.0f}</b> " + unit + " ({point.percentage:.1f} %)"
    o["legend"].update({"layout": "horizontal", "align": "center", "verticalAlign": "bottom", "itemDistance": 14,
                        "itemMarginBottom": 2})
    o["plotOptions"]["pie"].update({"cursor": "pointer", "center": ["50%", "50%"], "size": "92%"})
    if center_text:
        o["_center"] = {"html": center_text, "color": K.INK[theme]["text"]}  # texte au centre de l'anneau (app.js)
    return o


def hbar(categories, values, colors, theme, lang, height=300, suffix="", dec=0, plotline=None, name="", notes=None):
    if not len(values):
        return empty(theme, lang, height)
    o = base(theme, "bar", height, legend=False)
    o["xAxis"]["categories"] = [str(c) for c in categories]
    o["xAxis"]["lineWidth"] = 0
    o["yAxis"]["labels"]["format"] = "{value}" + suffix
    o["series"] = [{"name": name, "data": [note({"y": float(v), "color": c}, notes[i] if notes else None)
                                           for i, (v, c) in enumerate(zip(values, colors))],
                    "dataLabels": {"enabled": True, "format": "{point.y:,." + str(dec) + "f}" + suffix,
                                   "style": {"color": K.INK[theme]["text"], "textOutline": "none", "fontWeight": "500"}}}]
    o["tooltip"]["pointFormat"] = "<b>{point.y:,." + str(dec) + "f}" + suffix + "</b>"
    if plotline is not None:
        o["yAxis"]["plotLines"] = [{"value": plotline[0], "color": K.INK[theme]["muted"], "dashStyle": "Dash", "width": 1,
                                    "zIndex": 4, "label": {"text": plotline[1], "style": {"color": K.INK[theme]["muted"]}}}]
    return o


def stacked_bar(categories, series, theme, lang, height=320, suffix="", notes=None):
    """series : liste de (nom, valeurs, couleur). Clic sur la legende = masquer.
    notes : {nom de serie: [(titre, texte) par categorie]}."""
    if not len(categories):
        return empty(theme, lang, height)
    o = base(theme, "bar", height)
    o["xAxis"]["categories"] = [str(c) for c in categories]
    o["plotOptions"]["series"]["stacking"] = "normal"
    o["yAxis"]["reversedStacks"] = False  # 1re modalite de la legende = 1er segment a gauche
    o["series"] = [{"name": n, "data": [note({"y": float(x)}, (notes or {}).get(n, [None] * len(v))[i])
                                         for i, x in enumerate(v)], "color": c} for n, v, c in series]
    o["tooltip"]["shared"] = True
    o["tooltip"]["pointFormat"] = '<span style="color:{series.color}">●</span> {series.name} : <b>{point.y:,.0f}</b>' \
                                  + suffix + "<br/>"
    return o


# ---------------------------------------------------------------------------
# ACCUEIL
# ---------------------------------------------------------------------------
def color_desserte(v, theme):
    return (K.STATUS["critical"] if v < 50 else K.STATUS["serious"] if v < 75 else
            K.STATUS["warning"] if v < 90 else K.CAT[theme][0])


def bar_desserte(agg, theme, lang, height=300):
    """Couverture des batiments par territoire (part a 500 m en ville, 1 km en zone rurale)."""
    d = agg.dropna(subset=["taux_couv"]).sort_values("taux_couv")
    if d.empty:
        return empty(theme, lang)
    o = hbar(d["nom"], d["taux_couv"], [color_desserte(v, theme) for v in d["taux_couv"]], theme, lang,
             height, suffix=" %", dec=0, plotline=(100, ""), name=tr("i_couv", lang), notes=N.territoires(d, lang))
    o["yAxis"]["max"] = 100            # part plafonnee a 100 % : l'axe s'arrete a 100
    o["yAxis"]["endOnTick"] = False
    o["yAxis"]["tickInterval"] = 25
    o["series"][0]["dataLabels"].update({"crop": False, "overflow": "allow"})
    o["chart"]["marginRight"] = 40
    return o


def donut_compo(points, theme, lang, height=300):
    d = points[points["eau_potable"]]["code"].astype(str).value_counts()
    codes = [c for c in K.TYPE_ORDRE if c in d.index]
    eau = points[points["eau_potable"]]
    return donut([cat(c, lang) for c in codes], [d[c] for c in codes], [type_color(c, theme) for c in codes],
                 theme, lang, height, center_text=f"<b>{fmt(d.sum())}</b>", unit=tr("c_points", lang).lower(),
                 notes=N.composition(eau, codes, lang))


def donut_acces(n: dict, theme, lang, height=280):
    nb, nc = n["n_bat"], n["bat_non_couv"]
    cv = max(nb - nc, 0)
    part = cv / nb * 100 if nb else 0
    taux = f"{part:.0f} %" if lang == "fr" else f"{part:.0f}%"
    return donut([tr("couverts", lang), tr("non_couverts", lang)], [cv, nc], [K.CAT[theme][0], K.STATUS["serious"]], theme, lang,
                 height, center_text=f"<b>{taux}</b>", unit=tr("c_bat", lang).lower(), notes=N.acces(n, lang))


# ---------------------------------------------------------------------------
# ETAT DU PARC
# ---------------------------------------------------------------------------
def bar_types_region(pts, theme, lang, height=330):
    p = pts[pts["code"].isin(["PMH", "BF", "PEA", "CHATEAU", "COSO"]) & pts["eau_potable"]]
    if p.empty:
        return empty(theme, lang)
    t = p.groupby(["region", "code"], observed=True).size().unstack(fill_value=0)
    t = t.loc[t.sum(axis=1).sort_values(ascending=False).index]
    codes = [c for c in K.TYPE_ORDRE if c in t.columns]
    series = [(cat(c, lang), t[c].values, type_color(c, theme)) for c in codes]
    return stacked_bar(t.index, series, theme, lang, height,
                       notes={cat(c, lang): N.types_region(t, c, lang) for c in codes})


PEA_COULEUR = [("Complet (pompe + réservoir)", K.STATUS["good"]), ("Incomplet : réservoir sans pompe", K.STATUS["warning"]),
               ("Incomplet : pompe sans réservoir", K.STATUS["serious"]),
               ("Non équipé (ni pompe ni réservoir)", K.STATUS["critical"]), ("Non renseigné", "#9aa5ae")]


PEA_ETAT_GROUPE = {"Complet (pompe + réservoir)": "fonct", "Incomplet : réservoir sans pompe": "ko",
                   "Incomplet : pompe sans réservoir": "ko", "Non équipé (ni pompe ni réservoir)": "ko",
                   "Non renseigné": "inconnu"}


def bar_pea_etat(pts, col, theme, lang, height=300):
    """Etat de fonctionnement des PEA par territoire : fonctionnels, a remettre en etat, non renseignes."""
    p = pts[pts["code"] == "PEA"].assign(g=lambda d: d["etat"].astype(str).map(PEA_ETAT_GROUPE))
    p = p[p[col].notna() & (p[col].astype(str) != "")]
    if p.empty:
        return empty(theme, lang)
    t = p.groupby([p[col].astype(str), "g"]).size().unstack(fill_value=0)
    for g in ("ko", "fonct", "inconnu"):
        if g not in t.columns:
            t[g] = 0
    t = t.sort_values("ko", ascending=False).head(15)
    lab = {"ko": tr("pea_ko_s", lang), "fonct": tr("pea_ok_s", lang), "inconnu": tr("pea_nr_s", lang)}
    coul = {"ko": K.STATUS["critical"], "fonct": K.STATUS["good"], "inconnu": "#9aa5ae"}
    series = [(lab[g], t[g].values, coul[g]) for g in ("ko", "fonct", "inconnu")]
    return stacked_bar(t.index, series, theme, lang, height, notes={lab[g]: N.pea_etat(t, g, lang) for g in ("ko", "fonct", "inconnu")})


def bar_pea_manque(pts, theme, lang, height=260):
    """Ce qui manque aux PEA a remettre en etat."""
    p = pts[pts["code"] == "PEA"]["etat"].astype(str).value_counts()
    items = [("Incomplet : réservoir sans pompe", "manque_pompe", K.STATUS["warning"]),
             ("Incomplet : pompe sans réservoir", "manque_res", K.STATUS["serious"]),
             ("Non équipé (ni pompe ni réservoir)", "manque_tout", K.STATUS["critical"])]
    vals = [int(p.get(e, 0)) for e, _, _ in items]
    if not sum(vals):
        return empty(theme, lang)
    return hbar([tr(k, lang) for _, k, _ in items], vals, [c for _, _, c in items], theme, lang, height,
                name="PEA", notes=N.pea_manque(vals, [tr(k, lang) for _, k, _ in items], lang))


def pie_organisme(pts, theme, lang, height=300):
    d = pts[pts["eau_potable"]]["organisme"].astype(str).value_counts()
    return donut([mod(i, lang) for i in d.index], d.values, [K.CAT[theme][i % 8] for i in range(len(d))], theme, lang,
                 height, unit=tr("c_points", lang).lower(), notes=N.organisme(d, lang))


def pie_coso(coso, theme, lang, height=300):
    d = coso["type_court"].value_counts()
    return donut([mod(i, lang) for i in d.index], d.values, [K.CAT[theme][i % 8] for i in range(len(d))], theme, lang,
                 height, center_text=f"<b>{len(coso)}</b><br><span style='font-size:11px'>COSO</span>",
                 unit="forages" if lang == "fr" else "boreholes", notes=N.coso_usage(coso, list(d.index), lang))


def bar_coso_cost(coso, theme, lang, height=300):
    d = coso.dropna(subset=["contract_amount_work_companies"]).groupby("type_court")["contract_amount_work_companies"]
    d = (d.median() / 1e6).sort_values(ascending=False)
    if d.empty:
        return empty(theme, lang)
    return hbar([mod(i, lang) for i in d.index], d.values, [K.CAT[theme][4]] * len(d), theme, lang, height,
                suffix=" M", dec=1, name="FCFA", notes=N.coso_cout(coso, list(d.index), lang))


# ---------------------------------------------------------------------------
# PRESSION
# ---------------------------------------------------------------------------
INDIC = {
    "taux_couv": ("i_couv", "div", ":.1f"),
    "dist_moy": ("i_dist", "seq", ":,.0f"),
    "bat_par_point": ("i_bat_point", "seq", ":,.0f"),
    "bat_non_couv": ("i_bat_nc", "seq", ":,.0f"),
}


def bar_ranking(agg, value, theme, lang, n=12, height=440):
    d = agg.dropna(subset=[value])
    if d.empty:
        return empty(theme, lang)
    asc = value == "taux_couv"
    d = d.sort_values(value, ascending=asc).head(n)
    col = K.STATUS["critical"] if asc else K.STATUS["serious"]
    return hbar(d["nom"], d[value], [col] * len(d), theme, lang, height,
                suffix=" %" if asc else " m" if value == "dist_moy" else "",
                dec=1 if asc else 0, name=tr(INDIC[value][0], lang),
                notes=[(str(r["nom"]), N.territoire(r, lang)) for _, r in d.iterrows()])


def donut_distance(agg, theme, lang, height=300):
    """Batiments par classe de distance au point d'eau fonctionnel le plus proche."""
    cles = ["d250", "d500", "d1000", "d2000", "dplus"]
    vals = [float(agg[f"n_{k}"].sum()) for k in cles]
    if not sum(vals):
        return empty(theme, lang)
    cols = [K.CAT[theme][0], K.STATUS["good"], K.STATUS["warning"], K.STATUS["serious"], K.STATUS["critical"]]
    labs = [tr(k, lang) for k in cles]
    return donut(labs, vals, cols, theme, lang, height, center_text=f"<b>{fmt(sum(vals))}</b><br><span style='font-size:11px'>"
                 + tr("c_bat", lang).lower() + "</span>", unit=tr("c_bat", lang).lower(), notes=N.distance(vals, labs, lang))


# ---------------------------------------------------------------------------
# INONDATION
# ---------------------------------------------------------------------------
def pie_risque(pts, theme, lang, height=300):
    p = pts[pts["eau_potable"] & pts["fri"].notna()]["risque"].astype(str).value_counts()
    order = [r for r in ["Faible", "Modéré", "Élevé", "Très élevé"] if r in p.index]
    return donut([mod(r, lang) for r in order], [p[r] for r in order], [K.RISQUE_COULEUR[r] for r in order], theme, lang,
                 height, unit=tr("c_points", lang).lower(), notes=N.risque(p, order, lang))


def bar_risque_region(pts, theme, lang, height=320):
    p = pts[pts["eau_potable"] & pts["expose"]]
    if p.empty:
        return empty(theme, lang)
    t = p.groupby(["region", "risque"], observed=True).size().unstack(fill_value=0)
    t = t.loc[t.sum(axis=1).sort_values(ascending=False).index]
    cl = [r for r in ["Très élevé", "Élevé"] if r in t.columns]
    series = [(mod(r, lang), t[r].values, K.RISQUE_COULEUR[r]) for r in cl]
    total = pts[pts["eau_potable"]].groupby("region", observed=True).size()
    return stacked_bar(t.index, series, theme, lang, height,
                       notes={mod(r, lang): N.risque_region(t, total, r, lang) for r in cl})


def bar_risque_type(pts, theme, lang, height=320):
    p = pts[pts["eau_potable"] & pts["fri"].notna()]
    if p.empty:
        return empty(theme, lang)
    t = p.groupby(p["code"].astype(str)).agg(n=("uid", "size"), e=("expose", "sum"))
    t["pct"] = t["e"] / t["n"] * 100
    t = t.sort_values("pct", ascending=False)
    return hbar([cat(c, lang) for c in t.index], t["pct"], [type_color(c, theme) for c in t.index], theme, lang, height,
                suffix=" %", dec=0, name=tr("c_part", lang))


# ---------------------------------------------------------------------------
# PRIORITES
# ---------------------------------------------------------------------------
PRIO_ORDRE = ["Critique", "Élevée", "Modérée", "Faible"]


def bar_prio_region(prio, theme, lang, height=320):
    if prio.empty:
        return empty(theme, lang)
    t = prio.groupby(["region", "classe"]).size().unstack(fill_value=0)
    key = t.get("Critique", 0) * 1000 + t.get("Élevée", 0)
    t = t.loc[key.sort_values(ascending=False).index]
    cl = [c for c in PRIO_ORDRE if c in t.columns]
    series = [(mod(c, lang), t[c].values, K.PRIORITE_COULEUR[c]) for c in cl]
    return stacked_bar(t.index, series, theme, lang, height,
                       notes={mod(c, lang): N.prio_region(prio, t, c, lang) for c in cl})


def pie_prio(prio, theme, lang, height=300):
    p = prio["classe"].value_counts()
    order = [c for c in PRIO_ORDRE if c in p.index]
    return donut([mod(c, lang) for c in order], [p[c] for c in order], [K.PRIORITE_COULEUR[c] for c in order], theme,
                 lang, height, center_text=f"<b>{len(prio)}</b><br><span style='font-size:11px'>cantons</span>",
                 unit="cantons", notes=N.prio_classes(prio, order, lang))


# ---------------------------------------------------------------------------
# RECOMMANDATIONS
# ---------------------------------------------------------------------------
def pie_invest(sim, theme, lang, height=300):
    f = sim[sim["finance"]]
    tot = [f["cout_rehab"].sum(), f["cout_neufs"].sum(), f["cout_protect"].sum()]
    div, unit = money_unit(sum(tot), lang)
    vals = [v / div for v in tot]
    labels = [tr("rehab", lang), tr("neufs", lang), tr("protect", lang)]
    cols = [K.CAT[theme][2], K.CAT[theme][0], K.CAT[theme][1]]
    keep = [i for i, v in enumerate(vals) if v > 0]
    o = donut([labels[i] for i in keep], [vals[i] for i in keep], [cols[i] for i in keep], theme, lang, height, unit=unit,
              notes=N.invest(f, [["rehab", "neufs", "protect"][i] for i in keep], lang))
    if o["chart"]["type"] == "pie":
        o["tooltip"]["pointFormat"] = "<b>{point.y:,.1f}</b> " + unit + " ({point.percentage:.0f} %)"
    return o


def bar_cout(sim, col, theme, lang, height=300, top=12):
    """Investissement par territoire du niveau inferieur (col : region, prefecture, commune ou canton)."""
    f = sim[sim["finance"]]
    if f.empty or f["cout_total"].sum() == 0:
        return empty(theme, lang)
    t = f.groupby(col)[["cout_rehab", "cout_neufs", "cout_protect"]].sum()
    t = t.loc[t.sum(axis=1).sort_values(ascending=False).index].head(top)
    div, unit = money_unit(t.sum(axis=1).max(), lang)
    t = t / div
    series = [(tr(k, lang), t[c].round(2).values, K.CAT[theme][i]) for c, k, i in
              [("cout_rehab", "rehab", 2), ("cout_neufs", "neufs", 0), ("cout_protect", "protect", 1)] if t[c].sum() > 0]
    seg = {tr("rehab", lang): "cout_rehab", tr("neufs", lang): "cout_neufs", tr("protect", lang): "cout_protect"}
    o = stacked_bar(t.index, series, theme, lang, max(height, 34 * len(t) + 90),
                    notes={nm: [N.cout_territoire(f, col, terr, seg[nm], nm, lang) for terr in t.index] for nm, _, _ in series})
    o["tooltip"]["pointFormat"] = '<span style="color:{series.color}">●</span> {series.name} : <b>{point.y:,.1f}</b> ' \
                                  + unit + "<br/>"
    o["yAxis"]["title"] = {"text": unit, "style": {"color": K.INK[theme]["muted"]}}
    o["yAxis"]["stackLabels"] = {"enabled": True, "format": "{total:,.1f}",
                                 "style": {"color": K.INK[theme]["text"], "textOutline": "none"}}
    return o


# ---------------------------------------------------------------------------
# RECOMMANDATIONS FIGEES
# ---------------------------------------------------------------------------
def pie_reco(sc: dict, theme, lang, height=300):
    keys = [k for k in ("neufs", "rehab", "protect", "entretien") if sc[f"cout_{k}"] > 0]
    if not keys:
        return empty(theme, lang)
    div, unit = money_unit(sc["cout"], lang)
    lab = {"rehab": tr("rehab", lang), "neufs": tr("neufs", lang), "protect": tr("protect", lang), "entretien": tr("r_entretien", lang)}
    col = {"neufs": K.CAT[theme][0], "rehab": K.CAT[theme][2], "protect": K.CAT[theme][1], "entretien": K.CAT[theme][3]}
    o = donut([lab[k] for k in keys], [sc[f"cout_{k}"] / div for k in keys], [col[k] for k in keys], theme, lang, height,
              unit=unit, notes=N.reco_parts(sc, keys, lang))
    if o["chart"]["type"] == "pie":
        o["tooltip"]["pointFormat"] = "<b>{point.y:,.1f}</b> " + unit + " ({point.percentage:.0f} %)"
    return o


def bar_reco_region(sc: dict, theme, lang, height=300):
    pr = sc["par_region"]
    if not pr:
        return empty(theme, lang)
    div, unit = money_unit(max(pr.values()), lang)
    tot = sum(pr.values())
    notes = [(k, (f"{money(v, lang)}, soit {v / tot * 100:.0f} % de l'investissement du scénario." if lang == "fr"
                  else f"{money(v, lang)}, i.e. {v / tot * 100:.0f}% of the scenario investment.")) for k, v in pr.items()]
    o = hbar(list(pr.keys()), [v / div for v in pr.values()], [K.CAT[theme][0]] * len(pr), theme, lang, height,
             dec=1, name=unit, notes=notes)
    o["yAxis"]["title"] = {"text": unit, "style": {"color": K.INK[theme]["muted"]}}
    return o


# ---------------------------------------------------------------------------
# PAGE UNIQUE
# ---------------------------------------------------------------------------
def bar_distance(agg, theme, lang, height=260):
    """Barres verticales : part des batiments par classe de distance au point d'eau fonctionnel."""
    cles = ["d250", "d500", "d1000", "d2000", "dplus"]
    vals = [float(agg[f"n_{k}"].sum()) for k in cles]
    tot = sum(vals)
    if not tot:
        return empty(theme, lang)
    labs = [tr(k, lang) for k in cles]
    cols = [K.CAT[theme][0], K.STATUS["good"], K.STATUS["warning"], K.STATUS["serious"], K.STATUS["critical"]]
    nts = N.distance_bar(vals, labs, lang)
    o = base(theme, "column", height)
    o["xAxis"]["categories"] = labs
    o["yAxis"]["labels"]["format"] = "{value} %"
    o["yAxis"]["max"] = 100
    o["series"] = [{"name": tr("c_bat", lang), "showInLegend": False,
                    "data": [note({"y": round(v / tot * 100, 1), "color": c}, nts[i]) for i, (v, c) in enumerate(zip(vals, cols))],
                    "dataLabels": {"enabled": True, "format": "{point.y:.1f} %",
                                   "style": {"color": K.INK[theme]["text"], "textOutline": "none", "fontWeight": "500"}}}]
    o["tooltip"]["pointFormat"] = "<b>{point.y:.1f} %</b>"
    o["legend"] = {"enabled": False}
    return o


def bar_ouvrages(plan, col, theme, lang, height=300, top=12):
    """Ouvrages a creer (tout le besoin a l'echeance) par territoire : barres empilees en nombre."""
    if plan.empty or plan[["n_rehab", "n_pv", "n_pmh"]].sum().sum() == 0:
        return empty(theme, lang)
    t = plan.groupby(col)[["n_rehab", "n_pv", "n_pmh", "n_protect"]].sum()
    t = t.loc[t[["n_rehab", "n_pv", "n_pmh"]].sum(axis=1).sort_values(ascending=False).index].head(top)
    series = [(tr("s_rehab", lang), t["n_rehab"].values, K.CAT[theme][2]),
              (tr("s_pv", lang), t["n_pv"].values, K.CAT[theme][0]),
              (tr("s_pmh", lang), t["n_pmh"].values, K.CAT[theme][1])]
    nts = N.ouvrages(t, col, lang)
    o = stacked_bar(t.index, series, theme, lang, min(max(height, 21 * len(t) + 95), 340), notes={nm: nts for nm, _, _ in series})
    o["yAxis"]["stackLabels"] = {"enabled": True, "format": "{total:,.0f}", "style": {"color": K.INK[theme]["text"], "textOutline": "none"}}
    return o
