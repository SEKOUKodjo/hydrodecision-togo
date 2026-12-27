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
from i18n import tr, mod, money, money_unit, NIVEAU_LABEL, NIVEAU_PLURIEL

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


def chart_level(sim, lang, col="region", top=10):
    f = sim[sim["finance"]]
    t = f.groupby(col)[["cout_rehab", "cout_neufs", "cout_protect"]].sum()
    t = t.loc[t.sum(axis=1).sort_values(ascending=False).index].head(top).iloc[::-1]
    n = max(len(t), 1)
    h = 1.3 * cm + n * 0.55 * cm
    d = Drawing(16 * cm, h)
    if t.empty or t.values.sum() == 0:
        return d
    div, unit = money_unit(t.sum(axis=1).max(), lang)
    t = t / div
    bc = HorizontalBarChart()
    bc.x, bc.y, bc.width, bc.height = 3.6 * cm, 0.9 * cm, 11.3 * cm, n * 0.55 * cm
    bc.data = [list(t[c].round(3)) for c in ["cout_rehab", "cout_neufs", "cout_protect"]]
    bc.categoryAxis.categoryNames = [str(i)[:24] for i in t.index]
    bc.categoryAxis.style = "stacked"
    bc.categoryAxis.labels.fontName = "Vera"
    bc.categoryAxis.labels.fontSize = 7.5
    bc.valueAxis.labels.fontName = "Vera"
    bc.valueAxis.labels.fontSize = 7
    bc.valueAxis.valueMin = 0
    bc.barWidth = 8
    for i, c in enumerate([K.CAT["light"][2], K.CAT["light"][0], K.CAT["light"][1]]):
        bc.bars[i].fillColor = colors.HexColor(c)
        bc.bars[i].strokeColor = None
    d.add(bc)
    from reportlab.graphics.shapes import Rect
    x = 3.6 * cm
    for lab, c in [(tr("rehab", lang), K.CAT["light"][2]), (tr("neufs", lang), K.CAT["light"][0]),
                   (tr("protect", lang), K.CAT["light"][1])]:
        d.add(Rect(x, 0.1 * cm, 7, 7, fillColor=colors.HexColor(c), strokeColor=None))
        d.add(String(x + 10, 0.1 * cm + 1, lab, fontName="Vera", fontSize=7.5, fillColor=MUTED))
        x += 3.8 * cm
    d.add(String(14.9 * cm, h - 0.25 * cm, unit, fontName="Vera", fontSize=7, fillColor=MUTED, textAnchor="end"))
    return d


def _footer(canvas, doc, lang):
    canvas.saveState()
    canvas.setFont("Vera", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(1.8 * cm, 1.1 * cm, K.MINISTERE[lang] + (f" ({K.MINISTERE_SIGLE})" if K.MINISTERE_SIGLE else ""))
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"{doc.page}")
    canvas.restoreState()


def build_pdf(p: dict, s: dict, sim, lang: str, scope: str, couts: dict, col: str = "region",
              note: str | None = None) -> bytes:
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
                    Paragraph(f"{K.MINISTERE[lang]}{f' ({K.MINISTERE_SIGLE})' if K.MINISTERE_SIGLE else ''} · {scope} · {date.today():%d/%m/%Y}", ST["sub"])]]],
                 colWidths=[2 * cm, W - 2 * cm])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, 0), 1.2, BLUE),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    el += [head, Spacer(1, 10)]

    # --- message cle
    techno = tr(f"tech_{p['techno']}", lang)
    msg = key_message(p, s, lang, techno)
    el += [Paragraph(msg, ST["key"])]
    if note:
        el += [Paragraph(note, ST["small"]), Spacer(1, 6)]

    # --- scenario
    el.append(Paragraph("1. Scénario choisi" if fr else "1. Selected scenario", ST["h2"]))
    rows = [[("Paramètre" if fr else "Parameter"), ("Valeur" if fr else "Value")],
            [tr("p_horizon", lang), str(p["horizon"])],
            [tr("p_objectif", lang), f"{p['objectif']} %"],
            [tr("p_techno", lang), techno],
            [tr("p_budget", lang), ("sans limite" if fr else "no limit") if not p["budget"] else money(p["budget"], lang)],
            [tr("p_cap_pmh", lang), n0(p["cap_pmh"])], [tr("p_cap_bf", lang), n0(p["cap_bf"])],
            [tr("p_cap_pea", lang), n0(p["cap_pea"])], [tr("p_panne", lang), f"{p['panne']} %"],
            [tr("p_protect", lang), tr("oui" if p["protect"] else "non", lang)],
            [tr("p_excl_lome", lang), tr("oui" if p["excl_lome"] else "non", lang)]]
    el.append(table(rows, [W * 0.68, W * 0.32]))

    # --- resultats
    el.append(Paragraph("2. Résultats" if fr else "2. Results", ST["h2"]))
    rows = [[("Indicateur" if fr else "Indicator"), ("Valeur" if fr else "Value")],
            [tr("k_invest", lang), money(s["cout"], lang)],
            [tr("k_rehab", lang), n0(s["rehab"])], [tr("k_nouveaux", lang), n0(s["neufs"])],
            [tr("k_gain", lang), n0(s["gain"])],
            [tr("k_apres", lang), f"{s['taux_avant']:.0f} %  >  {s['taux_apres']:.0f} %"],
            [("Cantons concernés" if fr else "Cantons covered"), str(s["n_cantons"])]]
    el.append(table(rows, [W * 0.68, W * 0.32]))
    el.append(Spacer(1, 8))
    niv = NIVEAU_LABEL[col][0 if fr else 1]
    el.append(KeepTogether([Paragraph((f"Investissement par {niv.lower()}" if fr else f"Investment by {niv.lower()}")
                                      + (" (10 premiers)" if fr else " (top 10)") * (sim[col].nunique() > 10), ST["p"]),
                            chart_level(sim, lang, col)]))

    f = sim[sim["finance"]]
    reg = f.groupby(col).agg(c=("cout_total", "sum"), r=("n_rehab", "sum"), n=("n_neufs", "sum"),
                             g=("gain", "sum")).sort_values("c", ascending=False)
    reg = reg[reg["c"] > 0].head(30)
    rows = [[niv, tr("c_rehab", lang), tr("c_neufs", lang), tr("c_gain", lang), ("Coût" if fr else "Cost")]]
    rows += [[Paragraph(str(i), ST["cell"]), n0(r.r), n0(r.n), n0(r.g), money(r.c, lang)] for i, r in reg.iterrows()]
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

    # --- propositions
    el.append(Paragraph("4. Propositions" if fr else "4. Proposals", ST["h2"]))
    for t in proposals(s, sim, lang, col):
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
        ("Hypothèses : norme nationale 1 EPE = 250 habitants ; population RGPH-5 (novembre 2022) estimée à la fin de l'année cible avec une croissance de 2,3 %/an (INSEED, RGPH-5) ; maintenance "
         "réalisée avant toute construction ; desserte théorique (capacité normative / population), hors branchements privés TdE. "
         "Taux de panne des PMH : revue Foster et al. (2019). Coûts « hypothèse » à valider avec les bordereaux officiels.")
        if fr else
        ("Assumptions: national standard 1 WPE = 250 people; RGPH-5 census (November 2022) population estimated at the end of the target year with 2.3%/yr growth (INSEED, RGPH-5); maintenance done before any "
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
    "PROTECT": ("Protection d'un ouvrage contre la pollution par les crues", "Protection of a facility against flood pollution"),
    "ENTRETIEN": ("Fonds d'entretien annuel / ouvrage", "Annual maintenance fund / facility"),
}


def proposals(s, sim, lang, col="region") -> list[str]:
    """Propositions concises, communes au tableau de bord et au PDF."""
    import data as D
    fr = lang == "fr"
    f = sim[sim["finance"]]
    crit = f[f["cout_total"] > 0]
    reg = f.groupby(col)["cout_total"].sum().sort_values(ascending=False)
    reg = reg[reg > 0]
    top3 = ", ".join(crit["canton"].head(3)) or "–"
    regs = ", ".join(str(i) for i in reg.index[:3]) if len(reg) else "–"
    niv = NIVEAU_PLURIEL[col][0 if fr else 1]
    noplan = (~D.COSO["plan_maintenance"]).mean() * 100
    ex = int(sim["n_exposes"].sum())
    n_eau = int(sim["n_eau"].sum())
    if fr:
        out = [f"<b>Réparer d'abord</b> : {n0(s['rehab'])} ouvrages à remettre en service."
               if s["rehab"] else f"<b>Entretenir</b> les {n0(n_eau)} points d'eau existants : aucune réparation prioritaire.",
               f"<b>Construire</b> : {n0(s['neufs'])} nouveaux points d'eau, en priorité à {top3}."
               if s["neufs"] else "<b>Construire</b> : aucun nouvel ouvrage nécessaire pour l'objectif fixé.",
               f"<b>{niv} à financer en premier</b> : {regs}.",
               f"<b>Protéger</b> {n0(ex)} points d'eau exposés à la pollution par les crues.",
               f"<b>Entretenir</b> : un plan de maintenance pour chaque ouvrage ({noplan:.0f} % des forages COSO n'en ont pas)."]
    else:
        out = [f"<b>Repair first</b>: {n0(s['rehab'])} facilities to restore."
               if s["rehab"] else f"<b>Maintain</b> the {n0(n_eau)} existing water points: no priority repair.",
               f"<b>Build</b>: {n0(s['neufs'])} new water points, starting with {top3}."
               if s["neufs"] else "<b>Build</b>: no new facility needed for the target.",
               f"<b>{niv} to fund first</b>: {regs}.",
               f"<b>Protect</b> {n0(ex)} water points exposed to flood pollution.",
               f"<b>Maintain</b>: a maintenance plan for every facility ({noplan:.0f}% of COSO boreholes have none)."]
    if not len(reg):
        out.pop(2)
    return out


def key_message(p, s, lang, techno=None) -> str:
    """Phrase-cle du rapport PDF."""
    techno = techno or tr(f"tech_{p['techno']}", lang)
    eur = money(s["cout"] / K.PARITE_EUR, "fr").replace("FCFA", "€") if lang == "fr" else \
        money(s["cout"] / K.PARITE_EUR, "en").replace("FCFA", "EUR")
    if lang == "fr":
        if s["cout"] == 0 and p["budget"] and s["cout_total_besoin"] > 0:
            return (f"Le budget de <b>{money(p['budget'], lang)}</b> ne suffit pour aucun canton prioritaire. Besoin "
                    f"total pour l'objectif de {p['objectif']} % d'ici {p['horizon']} : <b>{money(s['cout_total_besoin'], lang)}</b>.")
        if s["cout"] == 0:
            return (f"Aucun investissement nécessaire : la capacité existante couvre déjà l'objectif de "
                    f"<b>{p['objectif']} %</b> d'ici <b>{p['horizon']}</b>. Priorité : l'entretien des ouvrages existants.")
        msg = (f"Pour porter la desserte théorique de <b>{s['taux_avant']:.0f} %</b> à <b>{s['taux_apres']:.0f} %</b> "
               f"d'ici <b>{p['horizon']}</b> (objectif {p['objectif']} %), il faut investir environ "
               f"<b>{money(s['cout'], lang)}</b> ({eur}) : "
               f"<b>{n0(s['rehab'])}</b> réhabilitations et <b>{n0(s['neufs'])}</b> nouveaux ouvrages ({techno.lower()}), "
               f"au bénéfice de <b>{n0(s['gain'])}</b> habitants dans {s['n_cantons']} cantons.")
        if p["budget"] and s["cout_total_besoin"] > s["cout"] + 1:
            msg += (f" Le budget de {money(p['budget'], lang)} couvre une partie du besoin total "
                    f"({money(s['cout_total_besoin'], lang)}).")
        return msg
    if s["cout"] == 0 and p["budget"] and s["cout_total_besoin"] > 0:
        return (f"The <b>{money(p['budget'], lang)}</b> budget is not enough for any priority canton. Total need for the "
                f"{p['objectif']}% target by {p['horizon']}: <b>{money(s['cout_total_besoin'], lang)}</b>.")
    if s["cout"] == 0:
        return (f"No investment needed: existing capacity already meets the <b>{p['objectif']}%</b> target by "
                f"<b>{p['horizon']}</b>. Priority: maintaining existing facilities.")
    msg = (f"To raise theoretical coverage from <b>{s['taux_avant']:.0f}%</b> to <b>{s['taux_apres']:.0f}%</b> "
           f"by <b>{p['horizon']}</b> (target {p['objectif']}%), an investment of about "
           f"<b>{money(s['cout'], lang)}</b> ({eur}) is needed: "
           f"<b>{n0(s['rehab'])}</b> rehabilitations and <b>{n0(s['neufs'])}</b> new facilities ({techno.lower()}), "
           f"benefiting <b>{n0(s['gain'])}</b> people in {s['n_cantons']} cantons.")
    if p["budget"] and s["cout_total_besoin"] > s["cout"] + 1:
        msg += (f" The {money(p['budget'], lang)} budget covers part of the total need "
                f"({money(s['cout_total_besoin'], lang)}).")
    return msg


def _liste(items, lang):
    items = [str(i) for i in items]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + (" et " if lang == "fr" else " and ") + items[-1]


def signal_message(p, s, sim, lang, territoire="") -> tuple[str, bool]:
    """Recommandation courte de l'encadre signal. Renvoie (texte, besoin_couvert)."""
    f = sim[sim["finance"] & (sim["cout_total"] > 0)]
    lieux = _liste(f["canton"].head(3), lang)
    n_eau = int(sim["n_eau"].sum())
    pre = (f"<b>{territoire}</b>" + (" : " if lang == "fr" else ": ")) if territoire else ""
    besoin_couvert = s.get("rehab_besoin", s["rehab"]) == 0 and s.get("neufs_besoin", s["neufs"]) == 0
    if besoin_couvert:
        if lang == "fr":
            txt = (f"{pre}aucun nouvel ouvrage ni réhabilitation nécessaire : la capacité existante couvre déjà "
                   f"l'objectif de <b>{p['objectif']} %</b> d'ici <b>{p['horizon']}</b>. "
                   f"Priorité : l'entretien des <b>{n0(n_eau)}</b> points d'eau existants.")
            if s["cout"] > 0:
                txt += f" Prévoir <b>{money(s['cout'], lang)}</b> pour protéger les ouvrages exposés à la pollution par les crues."
        else:
            txt = (f"{pre}no new facility or rehabilitation needed: existing capacity already meets the "
                   f"<b>{p['objectif']}%</b> target by <b>{p['horizon']}</b>. "
                   f"Priority: maintaining the <b>{n0(n_eau)}</b> existing water points.")
            if s["cout"] > 0:
                txt += f" Plan <b>{money(s['cout'], lang)}</b> to protect facilities exposed to flood pollution."
        return txt, True
    if p["budget"] and s["cout"] == 0:
        first = sim[sim["cout_total"] > 0].sort_values("cout_total").head(1)
        c1 = f"{first['canton'].iat[0]} : {money(first['cout_total'].iat[0], lang)}" if len(first) else ""
        if lang == "fr":
            return (f"{pre}le budget de <b>{money(p['budget'], lang)}</b> ne suffit pour aucun canton prioritaire "
                    f"(le moins coûteux, {c1}). Besoin total pour l'objectif de {p['objectif']} % d'ici {p['horizon']} : "
                    f"<b>{money(s['cout_total_besoin'], lang)}</b>."), False
        return (f"{pre}the <b>{money(p['budget'], lang)}</b> budget is not enough for any priority canton "
                f"(cheapest: {c1}). Total need for the {p['objectif']}% target by {p['horizon']}: "
                f"<b>{money(s['cout_total_besoin'], lang)}</b>."), False
    partiel = p["budget"] and s["cout_total_besoin"] > s["cout"] + 1
    if lang == "fr":
        actions = _liste(([f"réparer <b>{n0(s['rehab'])}</b> ouvrages"] if s["rehab"] else [])
                         + ([f"construire <b>{n0(s['neufs'])}</b> points d'eau"] if s["neufs"] else []), lang)
        txt = (f"{pre}investir <b>{money(s['cout'], lang)}</b> pour porter la desserte de "
               f"<b>{s['taux_avant']:.0f} %</b> à <b>{s['taux_apres']:.0f} %</b> d'ici <b>{p['horizon']}</b> : "
               f"{actions}" + (f", en commençant par {lieux}." if lieux else "."))
        if partiel:
            txt += f" Besoin total pour l'objectif de {p['objectif']} % : <b>{money(s['cout_total_besoin'], lang)}</b>."
        return txt, False
    actions = _liste(([f"repair <b>{n0(s['rehab'])}</b> facilities"] if s["rehab"] else [])
                     + ([f"build <b>{n0(s['neufs'])}</b> water points"] if s["neufs"] else []), lang)
    txt = (f"{pre}invest <b>{money(s['cout'], lang)}</b> to raise coverage from "
           f"<b>{s['taux_avant']:.0f}%</b> to <b>{s['taux_apres']:.0f}%</b> by <b>{p['horizon']}</b>: "
           f"{actions}" + (f", starting with {lieux}." if lieux else "."))
    if partiel:
        txt += f" Total need for the {p['objectif']}% target: <b>{money(s['cout_total_besoin'], lang)}</b>."
    return txt, False
