"""
Enregistre les chiffres affiches par le tableau de bord (memes fonctions que app.py), pour que le
notebook de controle les compare a ses propres calculs. Sortie : data/processed/sorties_affichees.json
Population estimee en decembre 2026 (pour information).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import config as K
import data as D

OUT = Path(__file__).resolve().parent / "data" / "processed" / "sorties_affichees.json"
FACT = D.facteur(2026, 12)


def num(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    return float(v)


def kpis(r=None, p=None):
    """Les 5 indicateurs cles de la colonne de gauche (fonction kpis de app.py)."""
    n = D.national(r, p, fact=FACT)
    pts = D.filt_points(r, p)
    eau = pts[pts["eau_potable"]]
    pea = pts[pts["code"] == "PEA"]
    return {"batiments": num(n["n_bat"]), "batiments_couverts": num(n["n_bat_couv"]), "part_couverts_pct": num(n["taux_couv"]),
            "distance_moyenne_m": num(n["dist_moy"]), "batiments_non_couverts": num(n["bat_non_couv"]),
            "points_eau_potable": num(n["n_eau"]), "pea_a_remettre_en_etat": int((pea["fonctionnel"] == "Non").sum()),
            "points_exposes_pollution": int(eau["expose"].sum())}


out = {"perimetre": "Togo entier (Grand Lomé compris) pour les indicateurs ; hors Grand Lomé pour les priorités et les ouvrages",
       "indicateurs_cles": {"Togo": kpis()}}
for r in D.REGIONS:
    out["indicateurs_cles"][r] = kpis(r)
for pk, lab in D.PREF_LABEL.items():
    out["indicateurs_cles"][f"{lab} (préfecture)"] = kpis(D.PREF_REGION[pk], pk)

# graphique « Couverture des batiments par territoire »
reg = D.aggregate("region", fact=FACT)
pref = D.aggregate("prefecture", fact=FACT)
out["couverture_region"] = {x.nom: num(x.taux_couv) for x in reg.itertuples()}
out["couverture_prefecture"] = {x.nom: num(x.taux_couv) for x in pref.itertuples()}

# graphique « Batiments selon la distance au point d'eau »
cl = D.DIST_CLASSES
c = D.filt_cantons(fact=FACT)
tot = c[cl].sum().sum()
out["distance_togo_pct"] = {k: num(c[k].sum() / tot * 100) for k in cl}
out["distance_region_pct"] = {rg: {k: num(g[k].sum() / g[cl].sum().sum() * 100) for k in cl} for rg, g in c.groupby("region")}

# graphique « Ouvrages a creer d'ici 2030 » et total
out["ouvrages_region"] = {k: {c_: int(v) for c_, v in r_.items()} for k, r_ in D.plan_par("region").iterrows()}
out["ouvrages_prefecture"] = {D.PREF_LABEL.get(k, k): {c_: int(v) for c_, v in r_.items()} for k, r_ in D.plan_par("prefecture").iterrows()}
out["ouvrages_total"] = {c_: int(v) for c_, v in D.PLAN[D.RECO_COLS].sum().items()}

# tableau « Cantons prioritaires et ouvrages a creer » (fonction tab_crit de app.py, sans filtre)
d = D.PLAN[D.PLAN["classe"].isin(["Critique", "Élevée"])].sort_values("rang")
ag = D.aggregate("canton", fact=FACT).set_index("cid")
first = ["|".join(m.split("|")[:2]) for m in d["membres"]]
out["cantons_prioritaires"] = [
    {"rang": i + 1, "canton": x.canton, "prefecture": x.prefecture, "region": x.region, "priorite": x.classe,
     "couverts_pct": num(ag["taux_couv"].get(f, np.nan)),
     "non_couverts": num(sum(ag["bat_non_couv"].get("|".join(x.membres.split("|")[j:j + 2]), 0) for j in range(0, len(x.membres.split("|")), 2))),
     "distance_m": num(ag["dist_moy"].get(f, np.nan)), "pea_a_reparer": int(x.n_rehab), "forages_solaires": int(x.n_pv),
     "pmh_neuves": int(x.n_pmh), "a_proteger": int(x.n_protect)}
    for i, (x, f) in enumerate(zip(d.itertuples(), first))]

# fiche de la carte, par prefecture (vue Togo)
pl = D.plan_par("prefecture")
pr = D.priority(D.DEFAULT_WEIGHTS, True, fact=FACT)
ncrit = pr[pr["classe"] == "Critique"].groupby("pref_key").size()
out["fiches_prefecture"] = {
    x.nom: {"part_couverts_pct": num(x.taux_couv), "batiments": num(x.n_bat), "non_couverts": num(x.bat_non_couv),
            "distance_m": num(x.dist_moy), "points_eau": num(x.n_eau), "pea_a_remettre": num(x.n_pea_nonfonct),
            "points_exposes": num(x.n_exposes), "cantons_critiques": int(ncrit.get(x.pref_key, 0)),
            **{k: int(pl.loc[x.pref_key, k]) if x.pref_key in pl.index else 0 for k in D.RECO_COLS}}
    for x in pref.itertuples()}
out["classes_priorite"] = {k: int(v) for k, v in pr["classe"].value_counts().items()}

json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", OUT, len(out["indicateurs_cles"]), "territoires,", len(out["cantons_prioritaires"]), "cantons prioritaires")
