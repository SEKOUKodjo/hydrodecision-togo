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
         ("bénéficiaires", "bénéficiaire"), ("unités", "unité"), ("flood-exposed water points", "flood-exposed water point"), ("water points exposed", "water point exposed"),
         ("water points", "water point"), ("new water points", "new water point"), ("boreholes", "borehole"),
         ("facilities", "facility"), ("actual contracts", "actual contract"), ("repairs", "repair"), ("units", "unit"),
         ("beneficiaries", "beneficiary")]


def accord(texte: str) -> str:
    import re
    for plur, sing in sorted(_SING, key=lambda x: -len(x[0])):
        texte = re.sub(r"(?<!\d)(?<!\d )\b1 " + re.escape(plur), "1 " + sing, texte)
    return texte


# ---------------------------------------------------------------------------
# Territoires (barres de desserte, classement, cartes)
# ---------------------------------------------------------------------------
def territoire(r, lang, rang=None, total=None) -> str:
    """Commentaire standard d'un territoire (ligne d'agregat)."""
    t, hab, dfc, pop = r["taux_desserte"], r.get("hab_par_epe"), r.get("deficit_epe", 0), r["pop_ref"]
    pos = ((f" ({rang}{'ᵉʳ' if rang == 1 else 'ᵉ'} sur {total})" if fr(lang) else f" ({rang} of {total})")
           if rang else "")
    if fr(lang):
        s = f"Desserte théorique de {pc(t, lang)}{pos}, pour {n0(pop)} habitants. "
        if dfc and dfc > 0:
            s += f"{n0(hab)} habitants par EPE (norme : 250) : il manque {n0(dfc)} EPE."
        else:
            s += "La capacité des points d'eau couvre la norme."
    else:
        s = f"Theoretical coverage of {pc(t, lang)}{pos}, for {n0(pop)} people. "
        if dfc and dfc > 0:
            s += f"{n0(hab)} people per WPE (standard: 250): {n0(dfc)} WPE are missing."
        else:
            s += "Water point capacity meets the standard."
    return s


def territoires(d: pd.DataFrame, lang, par_desserte=True):
    """Liste (titre, texte) alignee sur d ; rang selon la desserte (1 = la plus faible)."""
    rang = d["taux_desserte"].rank(method="min").astype("Int64") if par_desserte else None
    out = []
    for i, (_, r) in enumerate(d.iterrows()):
        out.append((str(r["nom"]), territoire(r, lang, int(rang.iloc[i]) if rang is not None and pd.notna(rang.iloc[i]) else None,
                                              len(d) if rang is not None else None)))
    return out


def priorite(r, lang) -> str:
    if fr(lang):
        return (f"Score {f'{r["score"]:.1f}'.replace('.', ',')} (priorité {r['classe'].lower()}, rang {int(r['rang'])}) : desserte de "
                f"{pc(r['taux_desserte'], lang)}, {n0(r['pop_non_desservie'])} habitants sans accès théorique, "
                f"{n0(r['n_exposes'])} points d'eau exposés à la pollution par les crues.")
    return (f"Score {r['score']:.1f} ({mod(r['classe'], lang).lower()} priority, rank {int(r['rang'])}): coverage "
            f"{pc(r['taux_desserte'], lang)}, {n0(r['pop_non_desservie'])} people without theoretical access, "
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
    pop, nd = n["pop_ref"], n["non_desservie"]
    serv = max(pop - nd, 0)
    if fr(lang):
        return [("Population desservie", f"{n0(serv)} habitants ({pc(serv / pop * 100, lang)}) ont un point d'eau selon la norme."),
                ("Population non desservie", f"{n0(nd)} habitants ({pc(nd / pop * 100, lang)}) n'ont pas d'accès théorique : "
                                             f"il manque {n0(n['deficit'])} EPE.")]
    return [("Served population", f"{n0(serv)} people ({pc(serv / pop * 100, lang)}) have a water point under the standard."),
            ("Unserved population", f"{n0(nd)} people ({pc(nd / pop * 100, lang)}) lack theoretical access: "
                                    f"{n0(n['deficit'])} WPE are missing.")]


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
def norme(a: pd.DataFrame, lang):
    sous = a[a["hab_par_epe"].fillna(np.inf) > 250].sort_values("hab_par_epe", ascending=False)
    pires = ", ".join(sous["nom"].astype(str).head(3))
    ok = len(a) - len(sous)
    if fr(lang):
        return [("Sous la norme", f"{n0(len(sous))} unités sur {n0(len(a))} dépassent 250 habitants par EPE"
                                  + (f" ; les plus chargées : {pires}." if pires else ".")),
                ("Conformes à la norme", f"{n0(ok)} unités ont au moins un EPE pour 250 habitants.")]
    return [("Below standard", f"{n0(len(sous))} of {n0(len(a))} units exceed 250 people per WPE"
                               + (f"; most loaded: {pires}." if pires else ".")),
            ("Meet standard", f"{n0(ok)} units have at least one WPE per 250 people.")]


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
            txt = (f"{n0(len(s))} cantons ({pc(len(s) / tot * 100, lang)}), {n0(s['pop_ref'].sum())} habitants"
                   + (f" ; en tête : {tete}." if c in ("Critique", "Élevée") and tete else "."))
        else:
            txt = (f"{n0(len(s))} cantons ({pc(len(s) / tot * 100, lang)}), {n0(s['pop_ref'].sum())} people"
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
