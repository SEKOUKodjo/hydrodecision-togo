"""
Rapport PDF de la simulation d'investissement (FR / EN), genere a la demande
selon les parametres choisis dans l'onglet Recommandations.
"""
from __future__ import annotations

import io
import os
from datetime import date

import reportlab
from reportlab.graphics.charts.barcharts import HorizontalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

import config as K
from i18n import tr, mod

_FD = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
pdfmetrics.registerFont(TTFont("Vera", os.path.join(_FD, "Vera.ttf")))
pdfmetrics.registerFont(TTFont("VeraBd", os.path.join(_FD, "VeraBd.ttf")))
pdfmetrics.registerFont(TTFont("VeraIt", os.path.join(_FD, "VeraIt.ttf")))
pdfmetrics.registerFont(TTFont("VeraBI", os.path.join(_FD, "VeraBI.ttf")))
from reportlab.pdfbase.pdfmetrics import registerFontFamily  # noqa: E402
registerFontFamily("Vera", normal="Vera", bold="VeraBd", italic="VeraIt", boldItalic="VeraBI")

BLUE = colors.HexColor(K.UI["primary"])
DARK = colors.HexColor("#16232E")
MUTED = colors.HexColor("#5E6E7C")
LIGHT = colors.HexColor("#DCEEFB")
LOGO = os.path.join(os.path.dirname(__file__), "www", "logo_droit.png")

ST = {
    "h1": ParagraphStyle("h1", fontName="VeraBd", fontSize=16, leading=20, textColor=DARK, spaceAfter=2),
    "sub": ParagraphStyle("sub", fontName="Vera", fontSize=9, leading=12, textColor=MUTED),
    "h2": ParagraphStyle("h2", fontName="VeraBd", fontSize=11.5, leading=15, textColor=BLUE, spaceBefore=12, spaceAfter=5),
    "p": ParagraphStyle("p", fontName="Vera", fontSize=9, leading=13, textColor=DARK, alignment=TA_LEFT),
    "key": ParagraphStyle("key", fontName="Vera", fontSize=10.5, leading=15, textColor=DARK, backColor=LIGHT,
                          borderPadding=(8, 8, 8, 8), spaceBefore=4, spaceAfter=10),
    "small": ParagraphStyle("small", fontName="Vera", fontSize=7.5, leading=10, textColor=MUTED),
    "cell": ParagraphStyle("cell", fontName="Vera", fontSize=8, leading=10, textColor=DARK),
}


def n0(v):
    return f"{v:,.0f}".replace(",", " ")


def n1(v, lang):
    s = f"{v:,.1f}".replace(",", " ")
    return s.replace(".", ",") if lang == "fr" else s


def table(data, widths, header=True, align_right_from=1):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [("FONT", (0, 0), (-1, -1), "Vera", 8), ("TEXTCOLOR", (0, 0), (-1, -1), DARK),
             ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#E3EAF0")),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
             ("ALIGN", (align_right_from, 1 if header else 0), (-1, -1), "RIGHT")]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), LIGHT), ("FONT", (0, 0), (-1, 0), "VeraBd", 8),
                  ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0B3B54"))]
    t.setStyle(TableStyle(style))
    return t


def chart_region(sim, lang):
    f = sim[sim["finance"]]
    t = (f.groupby("region")[["cout_rehab", "cout_neufs", "cout_protect"]].sum() / 1e9)
    t = t.loc[t.sum(axis=1).sort_values().index]
    d = Drawing(16 * cm, 5.2 * cm)
    if t.empty:
        return d
    bc = HorizontalBarChart()
    bc.x, bc.y, bc.width, bc.height = 2.4 * cm, 0.9 * cm, 12.5 * cm, 4 * cm
    bc.data = [list(t[c].round(2)) for c in ["cout_rehab", "cout_neufs", "cout_protect"]]
    bc.categoryAxis.categoryNames = list(t.index)
    bc.categoryAxis.style = "stacked"
    bc.categoryAxis.labels.fontName = "Vera"
    bc.categoryAxis.labels.fontSize = 8
    bc.valueAxis.labels.fontName = "Vera"
    bc.valueAxis.labels.fontSize = 7
    bc.valueAxis.valueMin = 0
    bc.barWidth = 10
    for i, c in enumerate([K.CAT["light"][2], K.CAT["light"][0], K.CAT["light"][1]]):
        bc.bars[i].fillColor = colors.HexColor(c)
        bc.bars[i].strokeColor = None
    d.add(bc)
    x = 2.4 * cm
    for lab, c in [(tr("rehab", lang), K.CAT["light"][2]), (tr("neufs", lang), K.CAT["light"][0]),
                   (tr("protect", lang), K.CAT["light"][1])]:
        from reportlab.graphics.shapes import Rect
        d.add(Rect(x, 0.1 * cm, 7, 7, fillColor=colors.HexColor(c), strokeColor=None))
        d.add(String(x + 10, 0.1 * cm + 1, lab, fontName="Vera", fontSize=7.5, fillColor=MUTED))
        x += 4.2 * cm
    d.add(String(15 * cm, 0.1 * cm, "Mds FCFA" if lang == "fr" else "FCFA bn", fontName="Vera", fontSize=7,
                 fillColor=MUTED, textAnchor="end"))
    return d


def _footer(canvas, doc, lang):
    canvas.saveState()
    canvas.setFont("Vera", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(1.8 * cm, 1.1 * cm, f"{K.APP_NAME} · {K.MINISTERE[lang]} ({K.MINISTERE_SIGLE})")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"{doc.page}")
    canvas.restoreState()


def build_pdf(p: dict, s: dict, sim, lang: str, scope: str, couts: dict) -> bytes:
    fr = lang == "fr"
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.5 * cm,
                            bottomMargin=1.8 * cm, title=("Simulation d'investissement" if fr else "Investment simulation"),
                            author=K.APP_NAME)
    W = A4[0] - 3.6 * cm
    el = []

    # --- en-tete
    head = Table([[Image(LOGO, width=1.5 * cm, height=1.6 * cm),
                   [Paragraph(K.APP_NAME, ST["sub"]),
                    Paragraph("Rapport de simulation d'investissement" if fr else "Investment simulation report", ST["h1"]),
                    Paragraph(f"{K.MINISTERE[lang]} ({K.MINISTERE_SIGLE}) · {scope} · {date.today():%d/%m/%Y}", ST["sub"])]]],
                 colWidths=[2 * cm, W - 2 * cm])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, 0), 1.2, BLUE),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    el += [head, Spacer(1, 10)]

    # --- message cle
    techno = tr(f"tech_{p['techno']}", lang)
    msg = key_message(p, s, lang, techno)
    el += [Paragraph(msg, ST["key"])]

    # --- scenario
    el.append(Paragraph("1. Scénario choisi" if fr else "1. Selected scenario", ST["h2"]))
    rows = [[("Paramètre" if fr else "Parameter"), ("Valeur" if fr else "Value")],
            [tr("p_horizon", lang), str(p["horizon"])],
            [tr("p_objectif", lang), f"{p['objectif']} %"],
            [tr("p_techno", lang), techno],
            [tr("p_budget", lang), ("sans limite" if fr else "no limit") if not p["budget"] else f"{n1(p['budget'] / 1e9, lang)}"],
            [tr("p_cap_pmh", lang), n0(p["cap_pmh"])], [tr("p_cap_bf", lang), n0(p["cap_bf"])],
            [tr("p_cap_pea", lang), n0(p["cap_pea"])], [tr("p_panne", lang), f"{p['panne']} %"],
            [tr("p_protect", lang), tr("oui" if p["protect"] else "non", lang)],
            [tr("p_excl_lome", lang), tr("oui" if p["excl_lome"] else "non", lang)]]
    el.append(table(rows, [W * 0.68, W * 0.32]))

    # --- resultats
    el.append(Paragraph("2. Résultats" if fr else "2. Results", ST["h2"]))
    rows = [[("Indicateur" if fr else "Indicator"), ("Valeur" if fr else "Value")],
            [tr("k_invest", lang), f"{n1(s['cout'] / 1e9, lang)} {'Mds FCFA' if fr else 'FCFA bn'}"],
            [tr("k_rehab", lang), n0(s["rehab"])], [tr("k_nouveaux", lang), n0(s["neufs"])],
            [tr("k_gain", lang), n0(s["gain"])],
            [tr("k_apres", lang), f"{s['taux_avant']:.0f} %  >  {s['taux_apres']:.0f} %"],
            [("Cantons concernés" if fr else "Cantons covered"), str(s["n_cantons"])]]
    el.append(table(rows, [W * 0.68, W * 0.32]))
    el.append(Spacer(1, 8))
    el.append(KeepTogether([Paragraph("Investissement par région" if fr else "Investment by region", ST["p"]),
                            chart_region(sim, lang)]))

    f = sim[sim["finance"]]
    reg = f.groupby("region").agg(c=("cout_total", "sum"), r=("n_rehab", "sum"), n=("n_neufs", "sum"),
                                  g=("gain", "sum")).sort_values("c", ascending=False)
    rows = [[tr("c_region", lang), tr("c_rehab", lang), tr("c_neufs", lang), tr("c_gain", lang),
             ("Coût (Mds FCFA)" if fr else "Cost (FCFA bn)")]]
    rows += [[i, n0(r.r), n0(r.n), n0(r.g), n1(r.c / 1e9, lang)] for i, r in reg.iterrows()]
    el.append(KeepTogether(table(rows, [W * 0.28, W * 0.15, W * 0.15, W * 0.2, W * 0.22])))

    # --- plan
    el.append(Paragraph("3. Cantons à traiter en priorité" if fr else "3. Priority cantons", ST["h2"]))
    top = f[f["cout_total"] > 0].head(25)
    rows = [["#", tr("c_canton", lang), tr("c_pref", lang), tr("c_classe", lang), tr("c_rehab", lang),
             tr("c_neufs", lang), ("Coût (M FCFA)" if fr else "Cost (FCFA M)")]]
    for i, r in enumerate(top.itertuples(), 1):
        rows.append([str(i), Paragraph(str(r.canton), ST["cell"]), str(r.prefecture), mod(r.classe, lang),
                     n0(r.n_rehab), n0(r.n_neufs), n1(r.cout_total / 1e6, lang)])
    el.append(table(rows, [W * 0.05, W * 0.27, W * 0.17, W * 0.13, W * 0.1, W * 0.1, W * 0.18], align_right_from=4))
    el.append(Paragraph(("Liste complète : export CSV du tableau de bord." if fr else "Full list: dashboard CSV export."),
                        ST["small"]))

    # --- propositions
    el.append(Paragraph("4. Propositions" if fr else "4. Proposals", ST["h2"]))
    for t in proposals(s, sim, lang):
        el.append(Paragraph("• " + t, ST["p"]))
        el.append(Spacer(1, 3))

    # --- couts
    el.append(Paragraph("5. Coûts unitaires et sources" if fr else "5. Unit costs and sources", ST["h2"]))
    rows = [[tr("c_ouvrage", lang), "FCFA", tr("c_statut", lang), tr("c_source", lang)]]
    for k, (v, rng, st, sfr, sen) in K.COUTS.items():
        rows.append([Paragraph(COST_NAMES[k][0 if fr else 1], ST["cell"]), n0(couts.get(k, v)), tr(st, lang),
                     Paragraph(sfr if fr else sen, ST["cell"])])
    t = table(rows, [W * 0.3, W * 0.14, W * 0.13, W * 0.43])
    t.setStyle(TableStyle([("ALIGN", (2, 1), (-1, -1), "LEFT")]))
    el.append(t)
    el.append(Spacer(1, 6))
    el.append(Paragraph(
        ("Hypothèses : norme nationale 1 EPE = 250 habitants ; population RGPH-5 (novembre 2022) estimée à la fin de l'année cible avec une croissance de 2,4 %/an ; maintenance "
         "réalisée avant toute construction ; desserte théorique (capacité normative / population), hors branchements privés TdE. "
         "Taux de panne des PMH : revue Foster et al. (2019). Coûts « hypothèse » à valider avec les bordereaux officiels.")
        if fr else
        ("Assumptions: national standard 1 WPE = 250 people; RGPH-5 census (November 2022) population estimated at the end of the target year with 2.4%/yr growth; maintenance done before any "
         "construction; theoretical coverage (normative capacity / population), excluding private TdE connections. "
         "Handpump breakdown rate: Foster et al. (2019). Assumed costs to be validated with official price schedules."),
        ST["small"]))

    doc.build(el, onFirstPage=lambda c, d: _footer(c, d, lang), onLaterPages=lambda c, d: _footer(c, d, lang))
    return buf.getvalue()


COST_NAMES = {
    "PV": ("Forage photovoltaïque (construction)", "Solar borehole (construction)"),
    "PV_REHAB": ("Réhabilitation forage solaire + château", "Solar borehole + tower rehabilitation"),
    "PMH": ("Forage neuf équipé PMH", "New handpump borehole"),
    "PMH_REHAB": ("Réhabilitation d'une PMH", "Handpump rehabilitation"),
    "PEA": ("Poste d'eau autonome (mini-AEP solaire)", "Stand-alone water post (solar mini-system)"),
    "PEA_REHAB": ("Remise en service d'un PEA incomplet", "Restoring an incomplete stand-alone post"),
    "BF": ("Borne-fontaine (extension réseau TdE)", "Standpipe (TdE network extension)"),
    "PROTECT": ("Protection anti-inondation d'un ouvrage", "Flood protection of a facility"),
    "ENTRETIEN": ("Fonds d'entretien annuel / ouvrage", "Annual maintenance fund / facility"),
}


def proposals(s, sim, lang) -> list[str]:
    """Propositions concises, communes au tableau de bord et au PDF."""
    import data as D
    fr = lang == "fr"
    f = sim[sim["finance"]]
    crit = sim[sim["classe"] == "Critique"]
    reg = f.groupby("region")["cout_total"].sum().sort_values(ascending=False)
    top3 = ", ".join(crit["canton"].head(3)) or "–"
    regs = ", ".join(reg.index[:2]) if len(reg) else "–"
    noplan = (~D.COSO["plan_maintenance"]).mean() * 100
    ex = int(sim["n_exposes"].sum())
    if fr:
        return [f"<b>Réparer d'abord</b> : {n0(s['rehab'])} ouvrages à remettre en service.",
                f"<b>Construire</b> : {n0(s['neufs'])} nouveaux points d'eau, en priorité à {top3}.",
                f"<b>Régions à financer en premier</b> : {regs}.",
                f"<b>Protéger</b> {n0(ex)} points d'eau exposés aux inondations.",
                f"<b>Entretenir</b> : un plan de maintenance pour chaque ouvrage ({noplan:.0f} % des forages COSO n'en ont pas)."]
    return [f"<b>Repair first</b>: {n0(s['rehab'])} facilities to restore.",
            f"<b>Build</b>: {n0(s['neufs'])} new water points, starting with {top3}.",
            f"<b>Regions to fund first</b>: {regs}.",
            f"<b>Protect</b> {n0(ex)} flood-exposed water points.",
            f"<b>Maintain</b>: a maintenance plan for every facility ({noplan:.0f}% of COSO boreholes have none)."]


def key_message(p, s, lang, techno=None) -> str:
    """Phrase-cle du rapport (aussi reprise en version courte dans le tableau de bord)."""
    techno = techno or tr(f"tech_{p['techno']}", lang)
    if lang == "fr":
        msg = (f"Pour porter la desserte théorique de <b>{s['taux_avant']:.0f} %</b> à <b>{s['taux_apres']:.0f} %</b> "
               f"d'ici <b>{p['horizon']}</b> (objectif {p['objectif']} %), il faut investir environ "
               f"<b>{n1(s['cout'] / 1e9, lang)} milliards FCFA</b> ({n0(s['cout'] / K.PARITE_EUR / 1e6)} M€) : "
               f"<b>{n0(s['rehab'])}</b> réhabilitations et <b>{n0(s['neufs'])}</b> nouveaux ouvrages ({techno.lower()}), "
               f"au bénéfice de <b>{n0(s['gain'])}</b> habitants dans {s['n_cantons']} cantons.")
        if p["budget"] and s["cout_total_besoin"] > s["cout"] + 1:
            msg += (f" Le budget de {n1(p['budget'] / 1e9, lang)} Mds FCFA couvre une partie du besoin total "
                    f"({n1(s['cout_total_besoin'] / 1e9, lang)} Mds FCFA).")
        return msg
    msg = (f"To raise theoretical coverage from <b>{s['taux_avant']:.0f}%</b> to <b>{s['taux_apres']:.0f}%</b> "
           f"by <b>{p['horizon']}</b> (target {p['objectif']}%), an investment of about "
           f"<b>FCFA {n1(s['cout'] / 1e9, lang)} billion</b> (EUR {n0(s['cout'] / K.PARITE_EUR / 1e6)} M) is needed: "
           f"<b>{n0(s['rehab'])}</b> rehabilitations and <b>{n0(s['neufs'])}</b> new facilities ({techno.lower()}), "
           f"benefiting <b>{n0(s['gain'])}</b> people in {s['n_cantons']} cantons.")
    if p["budget"] and s["cout_total_besoin"] > s["cout"] + 1:
        msg += (f" The FCFA {n1(p['budget'] / 1e9, lang)} bn budget covers part of the total need "
                f"(FCFA {n1(s['cout_total_besoin'] / 1e9, lang)} bn).")
    return msg


def signal_message(p, s, sim, lang) -> str:
    """Recommandation courte affichee dans l'encadre signal du tableau de bord."""
    f = sim[sim["finance"] & (sim["cout_total"] > 0)]
    top = [str(c) for c in f["canton"].head(3)]
    if lang == "fr":
        lieux = ", ".join(top[:-1]) + (" et " + top[-1] if len(top) > 1 else (top[0] if top else ""))
        return (f"Investir <b>{n1(s['cout'] / 1e9, lang)} milliards FCFA</b> pour porter la desserte de "
                f"<b>{s['taux_avant']:.0f} %</b> à <b>{s['taux_apres']:.0f} %</b> d'ici <b>{p['horizon']}</b> : "
                f"réparer <b>{n0(s['rehab'])}</b> ouvrages et construire <b>{n0(s['neufs'])}</b> points d'eau, "
                f"en commençant par {lieux}.")
    lieux = ", ".join(top[:-1]) + (" and " + top[-1] if len(top) > 1 else (top[0] if top else ""))
    return (f"Invest <b>FCFA {n1(s['cout'] / 1e9, lang)} billion</b> to raise coverage from "
            f"<b>{s['taux_avant']:.0f}%</b> to <b>{s['taux_apres']:.0f}%</b> by <b>{p['horizon']}</b>: "
            f"repair <b>{n0(s['rehab'])}</b> facilities and build <b>{n0(s['neufs'])}</b> water points, "
            f"starting with {lieux}.")
