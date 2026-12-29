"""
Commentaires affiches au clic sur un element de graphique ou de carte.
Chaque fonction renvoie, pour chaque element, un couple (titre, texte) calcule
a partir des donnees : les commentaires suivent donc les filtres et la date.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from i18n import cat, mod, money


def n0(v) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    return f"{v:,.0f}".replace(",", " ")


def pc(v, lang, dec=0) -> str:
    s = f"{v:.{dec}f}"
    return s.replace(".", ",") + " %" if lang == "fr" else s + "%"


def fr(lang):
    return lang == "fr"


# accord au singulier quand le nombre vaut 1 (« 1 point d'eau exposé »)
_SING = [("points d'eau exposés", "point d'eau exposé"), ("points d'eau sur", "point d'eau sur"), ("points d'eau", "point d'eau"), ("nouveaux points d'eau", "nouveau point d'eau"),
         ("forages", "forage"), ("cantons", "canton"), ("ouvrages réparés", "ouvrage réparé"), ("ouvrages protégés", "ouvrage protégé"),
         ("ouvrages", "ouvrage"), ("contrats réels", "contrat réel"), ("réparations", "réparation"), ("habitants", "habitant"),
         ("bénéficiaires", "bénéficiaire"), ("bâtiments", "bâtiment"), ("unités", "unité"), ("flood-exposed water points", "flood-exposed water point"), ("water points exposed", "water point exposed"),
         ("water points", "water point"), ("new water points", "new water point"), ("boreholes", "borehole"),
         ("facilities", "facility"), ("actual contracts", "actual contract"), ("repairs", "repair"), ("units", "unit"),
         ("beneficiaries", "beneficiary"), ("buildings", "building")]


def accord(texte: str) -> str:
    import re
    for plur, sing in sorted(_SING, key=lambda x: -len(x[0])):
        texte = re.sub(r"(?<!\d)(?<!\d )\b1 " + re.escape(plur), "1 " + sing, texte)
    return texte


# ---------------------------------------------------------------------------
# Territoires (barres de desserte, classement, cartes)
# ---------------------------------------------------------------------------
def territoire(r, lang, rang=None, total=None) -> str:
    """Commentaire standard d'un territoire (acces par batiment)."""
    t, nb, nc = r.get("taux_couv"), r.get("n_bat", 0), r.get("bat_non_couv", 0)
    dm, bp = r.get("dist_moy"), r.get("bat_par_point")
    pos = ((f" ({rang}{'ᵉʳ' if rang == 1 else 'ᵉ'} sur {total})" if fr(lang) else f" ({rang} of {total})")
           if rang else "")
    if t is None or pd.isna(t):
        return "Aucun bâtiment recensé." if fr(lang) else "No mapped building."
    est = bool(r.get("bat_estime", False) or False)
    if fr(lang):
        s = f"{pc(t, lang)} des {n0(nb)} bâtiments sont couverts{pos}. "
        s += (f"{n0(nc)} bâtiments n'ont pas de point d'eau fonctionnel à distance. " if nc >= 1
              else "Tous les bâtiments ont un point d'eau à distance. ")
        if dm is not None and pd.notna(dm):
            s += f"Distance moyenne : {n0(dm)} m"
            s += f" ; {n0(bp)} bâtiments par point d'eau." if bp is not None and pd.notna(bp) else "."
        if est:
            s += " Valeurs estimées (quartier sans contour)."
    else:
        s = f"{pc(t, lang)} of the {n0(nb)} buildings are covered{pos}. "
        s += (f"{n0(nc)} buildings have no functional water point within reach. " if nc >= 1
              else "All buildings have a water point within reach. ")
        if dm is not None and pd.notna(dm):
            s += f"Mean distance: {n0(dm)} m"
            s += f"; {n0(bp)} buildings per water point." if bp is not None and pd.notna(bp) else "."
        if est:
            s += " Estimated values (area without boundary)."
    return s


def territoires(d: pd.DataFrame, lang, par_desserte=True):
    """Liste (titre, texte) alignee sur d ; rang selon la desserte (1 = la plus faible)."""
    rang = d["taux_couv"].rank(method="min").astype("Int64") if par_desserte else None
    out = []
    for i, (_, r) in enumerate(d.iterrows()):
        out.append((str(r["nom"]), territoire(r, lang, int(rang.iloc[i]) if rang is not None and pd.notna(rang.iloc[i]) else None,
                                              len(d) if rang is not None else None)))
    return out


def priorite(r, lang) -> str:
    if fr(lang):
        return (f"Score {f'{r["score"]:.1f}'.replace('.', ',')} (priorité {r['classe'].lower()}, rang {int(r['rang'])}) : "
                f"{pc(r['taux_couv'], lang)} des bâtiments couverts, {n0(r['bat_non_couv'])} bâtiments sans point d'eau à distance, "
                f"{n0(r['n_exposes'])} points d'eau exposés à la pollution par les crues.")
    return (f"Score {r['score']:.1f} ({mod(r['classe'], lang).lower()} priority, rank {int(r['rang'])}): "
            f"{pc(r['taux_couv'], lang)} of buildings covered, {n0(r['bat_non_couv'])} buildings without a water point within reach, "
            f"{n0(r['n_exposes'])} water points exposed to flood pollution.")


def risque_canton(r, lang) -> str:
    fri = r.get("fri_moy")
    fri_s = "–" if fri is None or pd.isna(fri) else f"{fri:.3f}".replace(".", "," if fr(lang) else ".")
    if fr(lang):
        return (f"Indice de risque d'inondation moyen {fri_s} ; {n0(r['n_exposes'])} points d'eau sur {n0(r['n_eau'])} "
                "exposés à la pollution par les crues.")
    return f"Mean flood risk index {fri_s}; {n0(r['n_exposes'])} of {n0(r['n_eau'])} water points exposed to flood pollution."


# ---------------------------------------------------------------------------
# Accueil
# ---------------------------------------------------------------------------
def acces(n: dict, lang):
    nb, nc = n["n_bat"], n["bat_non_couv"]
    cv = max(nb - nc, 0)
    if fr(lang):
        return [("Bâtiments couverts", f"{n0(cv)} bâtiments ({pc(cv / nb * 100, lang)}) ont un point d'eau fonctionnel "
                                       "à moins de 500 m en ville ou de 1 km en zone rurale."),
                ("Bâtiments non couverts", f"{n0(nc)} bâtiments ({pc(nc / nb * 100, lang)}) sont plus loin : "
                                           "c'est là qu'il faut de nouveaux points d'eau.")]
    return [("Covered buildings", f"{n0(cv)} buildings ({pc(cv / nb * 100, lang)}) have a functional water point "
                                  "within 500 m (urban) or 1 km (rural)."),
            ("Uncovered buildings", f"{n0(nc)} buildings ({pc(nc / nb * 100, lang)}) are further away: "
                                    "this is where new water points are needed.")]


def composition(eau: pd.DataFrame, codes, lang):
    tot, cap = len(eau), eau["capacite"].sum()
    out = []
    for c in codes:
        s = eau[eau["code"].astype(str) == c]
        if fr(lang):
            txt = (f"{n0(len(s))} ouvrages ({pc(len(s) / tot * 100, lang)} des points d'eau), qui peuvent desservir "
                   f"{n0(s['capacite'].sum())} habitants ({pc(s['capacite'].sum() / cap * 100, lang)} de la capacité).")
        else:
            txt = (f"{n0(len(s))} facilities ({pc(len(s) / tot * 100, lang)} of water points), able to serve "
                   f"{n0(s['capacite'].sum())} people ({pc(s['capacite'].sum() / cap * 100, lang)} of capacity).")
        out.append((cat(c, lang), txt))
    return out


# ---------------------------------------------------------------------------
# Etat du parc
# ---------------------------------------------------------------------------
def types_region(t: pd.DataFrame, code, lang):
    out = []
    for reg, v in t[code].items():
        tot = t.loc[reg].sum()
        if fr(lang):
            out.append((f"{reg} · {cat(code, lang)}", f"{n0(v)} ouvrages, soit {pc(v / tot * 100, lang)} des "
                                                      f"{n0(tot)} points d'eau de la région."))
        else:
            out.append((f"{reg} · {cat(code, lang)}", f"{n0(v)} facilities, {pc(v / tot * 100, lang)} of the "
                                                      f"region's {n0(tot)} water points."))
    return out


PEA_CONSEIL = {
    "Complet (pompe + réservoir)": ("ils peuvent fonctionner normalement.", "they can operate normally."),
    "Incomplet : réservoir sans pompe": ("une pompe, souvent solaire, suffirait à les remettre en service.",
                                         "a pump, often solar, would be enough to restore them."),
    "Incomplet : pompe sans réservoir": ("un réservoir est à installer pour assurer le stockage.",
                                         "a tank must be installed for storage."),
    "Non équipé (ni pompe ni réservoir)": ("un équipement complet est à prévoir.", "full equipment is required."),
    "Non renseigné": ("leur état est à vérifier sur le terrain.", "their condition must be checked on site."),
}


def pea_etat(t: pd.DataFrame, g, lang):
    out = []
    for terr, r in t.iterrows():
        tot = r.sum()
        v = r[g]
        if fr(lang):
            txt = {"ko": f"{n0(v)} PEA sur {n0(tot)} ({pc(v / tot * 100 if tot else 0, lang)}) sont à remettre en état : "
                         "il leur manque la pompe, le réservoir ou les deux.",
                   "fonct": f"{n0(v)} PEA sur {n0(tot)} ({pc(v / tot * 100 if tot else 0, lang)}) sont complets (pompe et réservoir).",
                   "inconnu": f"{n0(v)} PEA sur {n0(tot)} n'ont pas d'état renseigné : à vérifier sur le terrain."}[g]
        else:
            txt = {"ko": f"{n0(v)} of {n0(tot)} posts ({pc(v / tot * 100 if tot else 0, lang)}) need restoring: "
                         "pump, tank or both are missing.",
                   "fonct": f"{n0(v)} of {n0(tot)} posts ({pc(v / tot * 100 if tot else 0, lang)}) are complete (pump and tank).",
                   "inconnu": f"{n0(v)} of {n0(tot)} posts have no recorded status: to be checked on site."}[g]
        out.append((str(terr), txt))
    return out


def pea_manque(vals, labels, lang):
    tot = sum(vals)
    conseils = [("une pompe, souvent solaire, suffit à les remettre en service.", "a pump, often solar, is enough to restore them."),
                ("un réservoir est à installer pour assurer le stockage.", "a tank must be installed for storage."),
                ("un équipement complet est à prévoir.", "full equipment is required.")]
    return [(lab, (f"{n0(v)} PEA ({pc(v / tot * 100, lang)} des PEA à remettre en état) : " if fr(lang)
                   else f"{n0(v)} posts ({pc(v / tot * 100, lang)} of posts to restore): ") + conseils[i][0 if fr(lang) else 1])
            for i, (v, lab) in enumerate(zip(vals, labels))]


def organisme(d: pd.Series, lang):
    tot = d.sum()
    out = []
    for org, v in d.items():
        if fr(lang):
            txt = f"{n0(v)} points d'eau ({pc(v / tot * 100, lang)})"
            txt += " sans gestionnaire renseigné : information à compléter." if org == "Non renseigné" else f" gérés par : {org}."
        else:
            txt = f"{n0(v)} water points ({pc(v / tot * 100, lang)})"
            txt += " with no recorded manager: to be completed." if org == "Non renseigné" else f" managed by: {mod(org, lang)}."
        out.append((mod(org, lang), txt))
    return out


def coso_usage(coso: pd.DataFrame, usages, lang):
    tot = len(coso)
    out = []
    for u in usages:
        s = coso[coso["type_court"] == u]
        noplan = (~s["plan_maintenance"]).mean() * 100 if len(s) else 0
        if fr(lang):
            txt = (f"{n0(len(s))} forages ({pc(len(s) / tot * 100, lang)}), environ {n0(s['population'].sum())} bénéficiaires ; "
                   f"{pc(noplan, lang)} sans plan de maintenance.")
        else:
            txt = (f"{n0(len(s))} boreholes ({pc(len(s) / tot * 100, lang)}), about {n0(s['population'].sum())} beneficiaries; "
                   f"{pc(noplan, lang)} without a maintenance plan.")
        out.append((mod(u, lang), txt))
    return out


def coso_cout(coso: pd.DataFrame, usages, lang):
    out = []
    for u in usages:
        s = coso[coso["type_court"] == u]["contract_amount_work_companies"].dropna()
        if fr(lang):
            txt = (f"Coût médian {money(s.median(), lang)} sur {len(s)} contrats réels "
                   f"(de {money(s.min(), lang)} à {money(s.max(), lang)}).")
        else:
            txt = (f"Median cost {money(s.median(), lang)} over {len(s)} actual contracts "
                   f"(from {money(s.min(), lang)} to {money(s.max(), lang)}).")
        out.append((mod(u, lang), txt))
    return out


# ---------------------------------------------------------------------------
# Pression
# ---------------------------------------------------------------------------
def distance(vals, labels, lang):
    tot = sum(vals) or 1
    out = []
    for i, (v, lab) in enumerate(zip(vals, labels)):
        cumul = sum(vals[:i + 1]) / tot * 100
        if fr(lang):
            out.append((lab, f"{n0(v)} bâtiments ({pc(v / tot * 100, lang)}) ; au total, {pc(cumul, lang)} des bâtiments "
                             f"sont à cette distance ou moins du point d'eau fonctionnel le plus proche."))
        else:
            out.append((lab, f"{n0(v)} buildings ({pc(v / tot * 100, lang)}); in all, {pc(cumul, lang)} of buildings "
                             f"are this close or closer to the nearest functional water point."))
    return out


# ---------------------------------------------------------------------------
# Inondation
# ---------------------------------------------------------------------------
RISQUE_CONSEIL = {
    "Faible": ("risque négligeable.", "negligible risk."),
    "Modéré": ("risque à surveiller.", "risk to monitor."),
    "Élevé": ("risque de pollution de l'eau lors des crues : protéger la tête de forage (surélévation, dalle, drainage) et contrôler la qualité de l'eau.",
              "risk of water contamination during floods: protect the wellhead (raised, apron, drainage) and test water quality."),
    "Très élevé": ("zone inondable : forte probabilité de contamination ; protéger les ouvrages, contrôler l'eau après chaque crue et ne pas y implanter de nouveaux forages.",
                   "flood zone: high likelihood of contamination; protect facilities, test water after each flood and avoid new boreholes there."),
}


def risque(p: pd.Series, classes, lang):
    tot = p.sum()
    return [(mod(k, lang), (f"{n0(p.get(k, 0))} points d'eau ({pc(p.get(k, 0) / tot * 100, lang)}) : " if fr(lang)
                            else f"{n0(p.get(k, 0))} water points ({pc(p.get(k, 0) / tot * 100, lang)}): ")
             + RISQUE_CONSEIL[k][0 if fr(lang) else 1]) for k in classes]


def risque_region(t: pd.DataFrame, total_eau: pd.Series, classe, lang):
    out = []
    for reg, v in t[classe].items():
        tot_ex, tot = t.loc[reg].sum(), total_eau.get(reg, 0)
        if fr(lang):
            txt = (f"{n0(v)} points d'eau en risque {classe.lower()} ; {n0(tot_ex)} exposés au total à la pollution par les crues, soit "
                   f"{pc(tot_ex / tot * 100 if tot else 0, lang)} des points d'eau de la région.")
        else:
            txt = (f"{n0(v)} water points at {mod(classe, lang).lower()} risk; {n0(tot_ex)} exposed to flood pollution in total, "
                   f"{pc(tot_ex / tot * 100 if tot else 0, lang)} of the region's water points.")
        out.append((f"{reg} · {mod(classe, lang)}", txt))
    return out


# ---------------------------------------------------------------------------
# Priorites
# ---------------------------------------------------------------------------
def prio_classes(prio: pd.DataFrame, classes, lang):
    tot = len(prio)
    out = []
    for c in classes:
        s = prio[prio["classe"] == c]
        tete = ", ".join(s["canton"].head(3))
        if fr(lang):
            txt = (f"{n0(len(s))} cantons ({pc(len(s) / tot * 100, lang)}), {n0(s['bat_non_couv'].sum())} bâtiments non couverts"
                   + (f" ; en tête : {tete}." if c in ("Critique", "Élevée") and tete else "."))
        else:
            txt = (f"{n0(len(s))} cantons ({pc(len(s) / tot * 100, lang)}), {n0(s['bat_non_couv'].sum())} uncovered buildings"
                   + (f"; top: {tete}." if c in ("Critique", "Élevée") and tete else "."))
        out.append((mod(c, lang), txt))
    return out


def prio_region(prio: pd.DataFrame, t: pd.DataFrame, classe, lang):
    out = []
    for reg, v in t[classe].items():
        s = prio[(prio["region"] == reg)]
        top = s.iloc[0] if len(s) else None
        if fr(lang):
            txt = (f"{n0(v)} cantons en priorité {classe.lower()} sur {n0(len(s))}."
                   + (f" Le plus prioritaire : {top['canton']} (score {n0(top['score'])})." if top is not None else ""))
        else:
            txt = (f"{n0(v)} of {n0(len(s))} cantons in {mod(classe, lang).lower()} priority."
                   + (f" Top priority: {top['canton']} (score {n0(top['score'])})." if top is not None else ""))
        out.append((f"{reg} · {mod(classe, lang)}", txt))
    return out


# ---------------------------------------------------------------------------
# Recommandations
# ---------------------------------------------------------------------------
def invest(f: pd.DataFrame, keys, lang):
    tot = f["cout_total"].sum()
    lab = {"rehab": ("Réhabilitations", "Rehabilitations"), "neufs": ("Nouveaux ouvrages", "New facilities"),
           "protect": ("Protection contre la pollution", "Pollution protection")}
    col = {"rehab": "cout_rehab", "neufs": "cout_neufs", "protect": "cout_protect"}
    nb = {"rehab": f["n_rehab"].sum(), "neufs": f["n_neufs"].sum(),
          "protect": f["n_protect"].sum() if "n_protect" in f else 0}
    out = []
    for k in keys:
        v = f[col[k]].sum()
        if fr(lang):
            unite = {"rehab": "ouvrages réparés", "neufs": "points d'eau construits", "protect": "ouvrages protégés"}[k]
            txt = f"{money(v, lang)} ({pc(v / tot * 100, lang)} de l'investissement) : {n0(nb[k])} {unite}."
        else:
            unite = {"rehab": "facilities repaired", "neufs": "water points built", "protect": "facilities protected"}[k]
            txt = f"{money(v, lang)} ({pc(v / tot * 100, lang)} of the investment): {n0(nb[k])} {unite}."
        out.append((lab[k][0 if fr(lang) else 1], txt))
    return out


def cout_territoire(f: pd.DataFrame, col, terr, seg_col, seg_lab, lang):
    s = f[f[col] == terr]
    tot, seg = s["cout_total"].sum(), s[seg_col].sum()
    if fr(lang):
        return (f"{terr} · {seg_lab}", f"{money(seg, lang)} sur {money(tot, lang)} au total : {n0(s['n_neufs'].sum())} "
                                       f"nouveaux points d'eau, {n0(s['n_rehab'].sum())} réparations, "
                                       f"{n0(s['gain'].sum())} habitants gagnés.")
    return (f"{terr} · {seg_lab}", f"{money(seg, lang)} of {money(tot, lang)} in total: {n0(s['n_neufs'].sum())} new "
                                   f"water points, {n0(s['n_rehab'].sum())} repairs, {n0(s['gain'].sum())} people gained.")


# ---------------------------------------------------------------------------
# Recommandations figees
# ---------------------------------------------------------------------------
def reco_parts(sc: dict, keys, lang):
    tot = sc["cout"] or 1
    txt = {
        "rehab": (f"réparer {n0(sc['rehab'])} PEA (pompe ou réservoir manquant)", f"repair {n0(sc['rehab'])} stand-alone posts (missing pump or tank)"),
        "neufs": (f"construire {n0(sc['neufs_pv'])} forages solaires et {n0(sc['neufs_pmh'])} pompes manuelles",
                  f"build {n0(sc['neufs_pv'])} solar boreholes and {n0(sc['neufs_pmh'])} handpumps"),
        "entretien": ("fonds d'entretien annuel des nouveaux ouvrages jusqu'à l'échéance", "annual maintenance fund for new facilities up to the target year"),
        "protect": (f"protéger {n0(sc['protect'])} points d'eau exposés à la pollution par les crues",
                    f"protect {n0(sc['protect'])} water points exposed to flood pollution"),
    }
    lab = {"rehab": ("Réparations", "Repairs"), "neufs": ("Nouveaux ouvrages", "New facilities"),
           "entretien": ("Entretien", "Maintenance"), "protect": ("Protection contre la pollution", "Pollution protection")}
    out = []
    for k in keys:
        v = sc[f"cout_{k}"]
        out.append((lab[k][0 if fr(lang) else 1],
                    f"{money(v, lang)} ({pc(v / tot * 100, lang)} du total) : {txt[k][0]}." if fr(lang)
                    else f"{money(v, lang)} ({pc(v / tot * 100, lang)} of total): {txt[k][1]}."))
    return out


# ---------------------------------------------------------------------------
# Page unique : fiche complete d'un territoire (carte) et definitions des sigles
# ---------------------------------------------------------------------------
def _v(r, k, d=0):
    v = r.get(k, d)
    return d if v is None or (isinstance(v, float) and np.isnan(v)) else v


def fiche(r, lang) -> str:
    """Tous les indicateurs cles d'un territoire, en une fiche (HTML court)."""
    if pd.isna(r.get("taux_couv")):
        return "Aucun bâtiment recensé." if fr(lang) else "No mapped building."
    F = fr(lang)
    L = []
    L.append((f"<b>{pc(r['taux_couv'], lang)}</b> des {n0(r['n_bat'])} bâtiments couverts ; " if F else
              f"<b>{pc(r['taux_couv'], lang)}</b> of the {n0(r['n_bat'])} buildings covered; ")
             + (f"{n0(_v(r, 'bat_non_couv'))} sans point d'eau à distance." if F else f"{n0(_v(r, 'bat_non_couv'))} without a water point within reach."))
    L.append((f"Distance moyenne au point d'eau : <b>{n0(_v(r, 'dist_moy'))} m</b> ; {n0(_v(r, 'n_eau'))} points d'eau potable." if F else
              f"Mean distance to a water point: <b>{n0(_v(r, 'dist_moy'))} m</b>; {n0(_v(r, 'n_eau'))} drinking water points."))
    L.append((f"PEA à remettre en état : {n0(_v(r, 'n_pea_nonfonct'))} ; points d'eau exposés à la pollution : {n0(_v(r, 'n_exposes'))}." if F else
              f"Stand-alone posts to restore: {n0(_v(r, 'n_pea_nonfonct'))}; water points exposed to pollution: {n0(_v(r, 'n_exposes'))}."))
    if "classe" in r and isinstance(r.get("classe"), str) and r.get("classe") not in ("", "nan"):
        L.append((f"Priorité <b>{r['classe'].lower()}</b> (rang {int(r['rang'])}, score {f'{r["score"]:.0f}'})." if F else
                  f"<b>{mod(r['classe'], lang).lower()}</b> priority (rank {int(r['rang'])}, score {r['score']:.0f})."))
    elif _v(r, "n_crit", None) is not None:
        L.append((f"Cantons critiques : <b>{n0(_v(r, 'n_crit'))}</b>." if F else f"Critical cantons: <b>{n0(_v(r, 'n_crit'))}</b>."))
    ouv = [_v(r, k) for k in ("n_rehab", "n_pv", "n_pmh", "n_protect")]
    if sum(ouv) > 0:
        L.append((f"À créer d'ici 2030 : {n0(ouv[0])} PEA à réparer, {n0(ouv[1])} forages solaires, {n0(ouv[2])} PMH, "
                  f"{n0(ouv[3])} points à protéger" if F else
                  f"To create by 2030: {n0(ouv[0])} posts to repair, {n0(ouv[1])} solar boreholes, {n0(ouv[2])} handpumps, "
                  f"{n0(ouv[3])} points to protect")
                 + ((f" (ensemble « {r['unite_nom']} », contour commun)." if F else f" (group “{r['unite_nom']}”, shared boundary).")
                    if bool(_v(r, "partage", False)) else "."))
    elif r.get("grand_lome") or r.get("pref_key") in ("GOLFE", "AGOE NYIVE"):
        L.append("Grand Lomé : hors recommandations (branchements TdE absents des données)." if F else
                 "Greater Lomé: outside recommendations (TdE connections missing from the data).")
    if _v(r, "pop_ref", None):
        L.append((f"Pour information : {n0(r['pop_ref'])} habitants estimés." if F else f"For information: {n0(r['pop_ref'])} estimated inhabitants."))
    if bool(_v(r, "bat_estime", False)):
        L.append("Bâtiments estimés (contour partagé ou absent)." if F else "Estimated buildings (shared or missing boundary).")
    return "<br>".join(L)


def distance_bar(vals, labels, lang):
    tot = sum(vals) or 1
    out = []
    for i, (v, lab) in enumerate(zip(vals, labels)):
        cum = sum(vals[:i + 1]) / tot * 100
        out.append((lab, (f"{n0(v)} bâtiments ({pc(v / tot * 100, lang)}). Au total, {pc(cum, lang)} des bâtiments sont à cette "
                          f"distance ou moins d'un point d'eau fonctionnel." if fr(lang) else
                          f"{n0(v)} buildings ({pc(v / tot * 100, lang)}). In all, {pc(cum, lang)} of buildings are this close "
                          f"or closer to a functional water point.")))
    return out


def ouvrages(t: pd.DataFrame, col, lang):
    out = []
    for terr, r in t.iterrows():
        txt = (f"{n0(r['n_rehab'])} PEA à réparer, {n0(r['n_pv'])} forages solaires, {n0(r['n_pmh'])} PMH neuves et "
               f"{n0(r['n_protect'])} points d'eau à protéger d'ici 2030." if fr(lang) else
               f"{n0(r['n_rehab'])} posts to repair, {n0(r['n_pv'])} solar boreholes, {n0(r['n_pmh'])} new handpumps and "
               f"{n0(r['n_protect'])} water points to protect by 2030.")
        out.append((str(terr), txt))
    return out
