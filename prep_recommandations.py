"""
Recommandations figees (a lancer apres prep_batiments.py).

Pour chaque scenario (budget de 10, 30 ou 50 milliards FCFA, ou besoin total ; echeance 2028 ou 2030), les cantons
sont traites dans l'ordre du score de priorite (poids par defaut, Grand Lome exclu) :
  1. reparer les PEA a remettre en etat du canton (pompe et/ou reservoir manquant) ;
  2. couvrir les batiments restes sans point d'eau : les batiments non couverts sont regroupes en zones carrees
     inscrites dans le rayon d'acces (707 m de cote en ville, 1 414 m en zone rurale) ; chaque zone recoit
     des forages solaires (100 batiments non couverts ou plus, ou en ville) ou des pompes manuelles,
     a raison de 150 ou 75 batiments par ouvrage ; les zones de moins de 10 batiments (habitat isole) sont signalees ;
  3. proteger contre la pollution par les crues les points d'eau exposes du canton ;
  4. prevoir le fonds d'entretien annuel de chaque nouvel ouvrage jusqu'a l'echeance.
Des cantons qui partagent un meme contour (decoupages differents entre recensement et carte) sont traites
ensemble, au rang du mieux classe. Le nombre de batiments croit de 2,3 % par an (comme la population) entre la date des images et l'echeance.
Un canton est finance en entier ou pas du tout ; un canton trop cher pour le reliquat est saute.
Sorties : data/processed/recommandations.json, data/processed/recommandations_cantons.parquet
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree

import config as K
import data as D

BASE = Path(__file__).resolve().parent
OUT = BASE / "data" / "processed"
B = pd.read_parquet(BASE / "data" / "raw" / "batiments_calcules.parquet")
B["cid"] = B["cid"].astype(str)
COUT = {k: v[0] for k, v in K.COUTS.items()}

# Unites de traitement : un canton, ou plusieurs cantons qui partagent un meme contour (batiments_unites.json)
U = json.load(open(OUT / "batiments_unites.json", encoding="utf-8"))
B["cid"] = B["cid"].map(U["unite_de"])            # B["cid"] designe desormais l'unite
membre_unite = {m: u for u, ms in U["membres"].items() for m in ms}

prio = D.priority(D.DEFAULT_WEIGHTS, True, fact=D.facteur(K.RECO_ANNEE_DEPART, 12))
prio = prio[prio["n_bat"] > 0].copy()
prio["unite"] = prio["cid"].map(membre_unite)
prio = prio.dropna(subset=["unite"])
ordre = list(dict.fromkeys(prio["unite"]))         # rang de l'unite = meilleur rang de ses cantons
CL = {"Critique": 4, "Élevée": 3, "Modérée": 2, "Faible": 1}
info = (prio.groupby("unite", sort=False)
        .agg(canton=("canton", lambda x: " + ".join(x)), prefecture=("prefecture", "first"), region=("region", "first"),
             classe=("classe", lambda x: max(x, key=lambda c: CL.get(c, 0))), score=("score", "max"), rang=("rang", "min"),
             membres=("cid", lambda x: "|".join(x))))

# PEA a remettre en etat, par canton
P = D.POINTS
utm = Transformer.from_crs(4326, 32631, always_xy=True)
pea = P[(P["code"] == "PEA") & (P["fonctionnel"].astype(str) == "Non")].copy()
pea["cid"] = (pea["pref_key"].astype(str) + "|" + pea["canton_key"].astype(str)).map(membre_unite)
pea_xy = pea[pea["lon"].notna()]
px, py = utm.transform(pea_xy["lon"].values, pea_xy["lat"].values)
pea_xy = pea_xy.assign(x=px, y=py)
n_pea_ko = pea.groupby("cid").size()

# Batiments couverts par les seules reparations (PEA repare du meme canton dans le rayon)
B["rayon"] = np.where(B["urbain"], K.RAYON_URBAIN, K.RAYON_RURAL)
B["couv_rep"] = B["couvert"].values.copy()
for cid, g in pea_xy.groupby("cid"):
    m = (B["cid"].values == cid) & ~B["couvert"].values
    if not m.any():
        continue
    d, _ = cKDTree(g[["x", "y"]].values).query(B.loc[m, ["x", "y"]].values, k=1)
    B.loc[m, "couv_rep"] = d <= B.loc[m, "rayon"].values

# Zones des batiments encore non couverts
nc = B[~B["couv_rep"]].copy()
cote = np.where(nc["urbain"], K.RAYON_URBAIN * math.sqrt(2), K.RAYON_RURAL * math.sqrt(2))
nc["zone"] = (nc["urbain"].astype(int).astype(str) + "_" + (nc["x"] // cote).astype(int).astype(str) + "_"
              + (nc["y"] // cote).astype(int).astype(str))
Z = nc.groupby(["cid", "zone"]).agg(n=("x", "size"), urbain=("urbain", "max")).reset_index()

base = B.groupby("cid").agg(n_bat=("x", "size"), couv=("couvert", "sum"), couv_rep=("couv_rep", "sum"))
expo = D.CANTONS.assign(unite=D.CANTONS["cid"].map(membre_unite)).groupby("unite")["n_exposes"].sum()


def plan_canton(horizon):
    g = (1 + K.TAUX_CROISSANCE) ** (horizon - K.OB_ANNEE_IMAGES)
    ans = horizon - K.RECO_ANNEE_DEPART
    z = Z.copy()
    z["n_h"] = z["n"] * g
    z["isole"] = z["n"] < K.SEUIL_ISOLE
    z["pv"] = ~z["isole"] & (z["urbain"] | (z["n"] >= K.SEUIL_PV))
    z["pmh"] = ~z["isole"] & ~z["pv"]
    z["n_pv"] = np.where(z["pv"], np.ceil(z["n_h"] / K.CAP_BAT["PV"]), 0)
    z["n_pmh"] = np.where(z["pmh"], np.ceil(z["n_h"] / K.CAP_BAT["PMH"]), 0)
    z["gain"] = np.where(z["isole"], 0, z["n_h"])
    z["isoles"] = np.where(z["isole"], z["n_h"], 0)
    c = z.groupby("cid")[["n_pv", "n_pmh", "gain", "isoles"]].sum()
    d = base.join(c, how="left").fillna(0)
    d["n_rehab"] = n_pea_ko.reindex(d.index).fillna(0)
    d["n_protect"] = expo.reindex(d.index).fillna(0)
    d["gain_rep"] = (d["couv_rep"] - d["couv"]) * g
    d["cout_rehab"] = d["n_rehab"] * COUT["PEA_REHAB"]
    d["cout_neufs"] = d["n_pv"] * COUT["PV"] + d["n_pmh"] * COUT["PMH"]
    d["cout_entretien"] = (d["n_pv"] + d["n_pmh"]) * COUT["ENTRETIEN"] * ans
    d["cout_protect"] = d["n_protect"] * COUT["PROTECT"]
    d["cout_total"] = d[["cout_rehab", "cout_neufs", "cout_entretien", "cout_protect"]].sum(axis=1)
    d["n_bat_h"] = d["n_bat"] * g
    d["couv_h"] = d["couv"] * g
    d["gain_total"] = d["gain_rep"] + d["gain"]
    return d.reindex(ordre).dropna(subset=["n_bat"])


def scenario(d, budget):
    a = d[d["cout_total"] > 0]
    fin, reste = [], budget
    for cid, r in a.iterrows():
        if budget is None or r["cout_total"] <= reste:
            fin.append(cid)
            if budget is not None:
                reste -= r["cout_total"]
    f = d.loc[fin]
    tot_bat, couv0 = d["n_bat_h"].sum(), d["couv_h"].sum()
    reg = info["region"]
    par_reg = f.groupby(reg.reindex(f.index))["cout_total"].sum().sort_values(ascending=False)
    return {
        "budget": budget, "cout": float(f["cout_total"].sum()), "n_cantons": len(f),
        "rehab": int(f["n_rehab"].sum()), "neufs_pv": int(f["n_pv"].sum()), "neufs_pmh": int(f["n_pmh"].sum()),
        "protect": int(f["n_protect"].sum()), "gain": float(f["gain_total"].sum()),
        "couv_avant": float(couv0 / tot_bat * 100), "couv_apres": float((couv0 + f["gain_total"].sum()) / tot_bat * 100),
        "isoles": float(f["isoles"].sum()),
        "cout_rehab": float(f["cout_rehab"].sum()), "cout_neufs": float(f["cout_neufs"].sum()),
        "cout_entretien": float(f["cout_entretien"].sum()), "cout_protect": float(f["cout_protect"].sum()),
        "par_region": {k: float(v) for k, v in par_reg.items()},
        "cantons": fin,
    }


res, tabs = {}, []
for h in K.RECO_HORIZONS:
    d = plan_canton(h)
    tabs.append(d.assign(horizon=h).reset_index())
    for bdg in K.RECO_BUDGETS + [None]:
        res[f"{h}_{'total' if bdg is None else int(bdg / 1e9)}"] = scenario(d, bdg)
        r = res[f"{h}_{'total' if bdg is None else int(bdg / 1e9)}"]
        print(h, bdg, f"{r['cout']/1e9:.1f} Mds", r["n_cantons"], "cantons", r["rehab"], "rep.", r["neufs_pv"], "PV",
              r["neufs_pmh"], "PMH", f"{r['couv_avant']:.1f} -> {r['couv_apres']:.1f} %")

t = pd.concat(tabs, ignore_index=True)
t = t.join(info, on="cid")
t.to_parquet(OUT / "recommandations_cantons.parquet", index=False)
meta = {"scenarios": res, "hypotheses": {
    "annee_depart": K.RECO_ANNEE_DEPART, "annee_images": K.OB_ANNEE_IMAGES, "croissance": K.TAUX_CROISSANCE,
    "cap_bat": K.CAP_BAT, "seuil_pv": K.SEUIL_PV, "seuil_isole": K.SEUIL_ISOLE,
    "rayon_urbain": K.RAYON_URBAIN, "rayon_rural": K.RAYON_RURAL, "couts": COUT}}
json.dump(meta, open(OUT / "recommandations.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
