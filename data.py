"""
Chargement des donnees pre-traitees et calculs (agregations, score de
priorite, simulation d'investissement). Tout est vectorise : < 50 ms.
"""
from __future__ import annotations

import json
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

import config as K

DIR = Path(__file__).resolve().parent / "data" / "processed"

POINTS = pd.read_parquet(DIR / "points.parquet")
CANTONS = pd.read_parquet(DIR / "cantons.parquet")
HORS = pd.read_parquet(DIR / "hors_canton_pref.parquet")
COSO = pd.read_parquet(DIR / "coso.parquet")
FRI_HI = pd.read_parquet(DIR / "fri_cells_hi.parquet")
META = json.load(open(DIR / "meta.json", encoding="utf-8"))
GEO = {lvl: json.load(open(DIR / f"geo_{lvl}.json", encoding="utf-8"))
       for lvl in ("region", "prefecture", "canton")}

# Couts mesures (COSO) : valeurs calculees a partir des contrats reels
_cr = META["cost_ref"]
K.COUTS["PV"] = (round(_cr["coso_construction_median"], -5), f"{_cr['coso_min']/1e6:.1f} – {_cr['coso_max']/1e6:.1f} M".replace(".", ","),
                 *K.COUTS["PV"][2:])
K.COUTS["PV_REHAB"] = (round(_cr["coso_rehab_median"], -5), *K.COUTS["PV_REHAB"][1:])

REGIONS = sorted(CANTONS["region"].dropna().unique())
PREF_LABEL = CANTONS.groupby("pref_key")["prefecture"].first().to_dict()
PREF_REGION = CANTONS.groupby("pref_key")["region"].first().to_dict()
# ---------------------------------------------------------------------------
# Estimation de la population au mois pres
#   Reference : RGPH-5, novembre 2022. Population estimee a une date donnee =
#   population 2022 x (1 + taux)^(mois ecoules / 12). Par defaut : mois en cours.
# ---------------------------------------------------------------------------
REF_MOIS = K.ANNEE_RECENSEMENT * 12 + (K.MOIS_RECENSEMENT - 1)


def mois_ecoules(y: int, m: int) -> int:
    return y * 12 + (m - 1) - REF_MOIS


def facteur(y: int, m: int) -> float:
    return (1 + K.TAUX_CROISSANCE) ** (mois_ecoules(y, m) / 12)


def mois_courant() -> tuple[int, int]:
    t = date.today()
    return t.year, t.month


def facteur_courant() -> float:
    return facteur(*mois_courant())


def dates_estimation() -> list[tuple[int, int]]:
    """Mois disponibles, du recensement (novembre 2022) au mois en cours."""
    y, m = mois_courant()
    out, cy, cm = [], K.ANNEE_RECENSEMENT, K.MOIS_RECENSEMENT
    while (cy, cm) <= (y, m):
        out.append((cy, cm))
        cm += 1
        if cm > 12:
            cy, cm = cy + 1, 1
    return out[::-1]

CANTONS["n_pea_fonct"] = CANTONS["n_pea"] - CANTONS["n_pea_nonfonct"]
# Acces par batiment (Google Open Buildings v3, prep_batiments.py)
DIST_CLASSES = ["n_d250", "n_d500", "n_d1000", "n_d2000", "n_dplus"]
BAT_COLS = ["n_bat", "n_bat_urb", "n_bat_couv", "dist_sum"] + DIST_CLASSES
BAT_META = json.load(open(DIR / "batiments_meta.json", encoding="utf-8"))
_bat = pd.read_parquet(DIR / "batiments_canton.parquet")
CANTONS = CANTONS.merge(_bat, on="cid", how="left")
CANTONS[BAT_COLS] = CANTONS[BAT_COLS].fillna(0.0)
CANTONS["bat_estime"] = CANTONS["bat_estime"].fillna(False).astype(bool)
BATI_GRILLE = pd.read_parquet(DIR / "batiments_grille.parquet")
# Recommandations figees (prep_recommandations.py)
RECO = json.load(open(DIR / "recommandations.json", encoding="utf-8"))
RECO_CANTONS = pd.read_parquet(DIR / "recommandations_cantons.parquet")
RECO_HORIZON = max(K.RECO_HORIZONS)
_U = json.load(open(DIR / "batiments_unites.json", encoding="utf-8"))
UNITE_DE_CANTON = {m: u for u, ms in _U["membres"].items() for m in ms}
RECO_COLS = ["n_rehab", "n_pv", "n_pmh", "n_protect"]
# plan complet (tout le besoin a l'echeance), une ligne par unite de traitement
PLAN = RECO_CANTONS[RECO_CANTONS["horizon"] == RECO_HORIZON].copy()
PLAN["pref_key"] = PLAN["membres"].str.split("|").str[0]
PLAN["partage"] = PLAN["membres"].str.count(r"\|") > 1


def plan_filtre(region=None, pref=None, commune=None) -> pd.DataFrame:
    d = PLAN
    if region:
        d = d[d["region"] == region]
    if pref:
        d = d[d["pref_key"] == pref]
    if commune:
        cids = set(CANTONS.loc[CANTONS["commune_key"] == commune, "cid"])
        d = d[d["membres"].map(lambda m: any(f"{a}|{b}" in cids for a, b in zip(m.split("|")[::2], m.split("|")[1::2])))]
    return d


def plan_par(level: str) -> pd.DataFrame:
    """Ouvrages a creer (tout le besoin a l'echeance) par territoire ; level in region|prefecture|canton.
    Au niveau canton, un canton qui partage son contour recoit les valeurs de son unite (signalees)."""
    if level == "canton":
        u = pd.Series(UNITE_DE_CANTON)
        d = PLAN.set_index("cid")[RECO_COLS + ["canton", "partage"]].rename(columns={"canton": "unite_nom"})
        out = pd.DataFrame({"cid": u.index, "unite": u.values}).join(d, on="unite")
        return out.set_index("cid")
    key = "region" if level == "region" else "pref_key"
    return PLAN.groupby(key)[RECO_COLS].sum()
# commune de chaque ouvrage (via son canton) et libelles des communes
_c2com = CANTONS.set_index(["pref_key", "canton_key"])["commune_key"].to_dict()
POINTS["commune_key"] = [_c2com.get((p, c)) for p, c in zip(POINTS["pref_key"], POINTS["canton_key"])]
_PREF_LAB = CANTONS.groupby("pref_key")["prefecture"].first().to_dict()
COMMUNE_LABEL = {}
for _k, _pk in CANTONS.dropna(subset=["commune_key"]).groupby("commune_key")["pref_key"].first().items():
    _num = re.search(r"(\d+)$", _k)
    COMMUNE_LABEL[_k] = f"{_PREF_LAB.get(_pk, _pk.title())} {_num.group(1)}" if _num else _k.title()
CANTONS["commune"] = CANTONS["commune_key"].map(COMMUNE_LABEL)
CANTONS["grand_lome"] = CANTONS["pref_key"].isin(K.GRAND_LOME)
POINTS["grand_lome"] = POINTS["pref_key"].isin(K.GRAND_LOME)


def prefectures(region: str | None) -> list[tuple[str, str]]:
    d = CANTONS if not region else CANTONS[CANTONS["region"] == region]
    return sorted({(k, PREF_LABEL[k]) for k in d["pref_key"].unique()}, key=lambda x: x[1])


# ---------------------------------------------------------------------------
# Filtres
# ---------------------------------------------------------------------------
def communes(region=None, pref=None) -> list[tuple[str, str]]:
    d = CANTONS.dropna(subset=["commune_key"])
    if region:
        d = d[d["region"] == region]
    if pref:
        d = d[d["pref_key"] == pref]
    keys = d["commune_key"].unique()
    return sorted(((k, COMMUNE_LABEL.get(k, k.title())) for k in keys), key=lambda x: x[1])


def commune_pref(commune):
    d = CANTONS[CANTONS["commune_key"] == commune]
    return d["pref_key"].iat[0] if len(d) else None


def filt_cantons(region=None, pref=None, fact=None, commune=None) -> pd.DataFrame:
    d = CANTONS.assign(pop_ref=CANTONS["pop_2022"] * (fact or facteur_courant()))
    if commune:
        d = d[d["commune_key"] == commune]
    if region:
        d = d[d["region"] == region]
    if pref:
        d = d[d["pref_key"] == pref]
    return d


def filt_points(region=None, pref=None, commune=None) -> pd.DataFrame:
    d = POINTS
    if commune:
        d = d[d["commune_key"] == commune]
    if region:
        d = d[d["region"] == region]
    if pref:
        d = d[d["pref_key"] == pref]
    return d


# ---------------------------------------------------------------------------
# Indicateurs
# ---------------------------------------------------------------------------
SUM_COLS = ["pop_2022", "pop_ref", "n_ouvrages", "n_eau", "capacite", "capacite_fonct", "n_exposes",
            "n_pea", "n_pea_nonfonct", "n_PMH", "n_BF", "n_PEA", "n_CHATEAU", "n_COSO"] + BAT_COLS


def indicators(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    cap = d["capacite_fonct"].clip(lower=0)
    d["taux_desserte"] = np.where(d["pop_ref"] > 0, np.minimum(cap / d["pop_ref"], 1) * 100, np.nan)
    d["hab_par_epe"] = np.where(cap > 0, d["pop_ref"] / (cap / K.EPE_HAB), np.nan)
    d["pop_non_desservie"] = (d["pop_ref"] - cap).clip(lower=0)
    d["deficit_epe"] = np.ceil(d["pop_non_desservie"] / K.EPE_HAB)
    d["part_exposes"] = np.where(d["n_eau"] > 0, d["n_exposes"] / d["n_eau"] * 100, 0)
    # acces par batiment : couvert = a 500 m (ville) ou 1 km (rural) d'un point d'eau fonctionnel
    nb = d["n_bat"]
    d["taux_couv"] = np.where(nb > 0, d["n_bat_couv"] / nb.where(nb > 0) * 100, np.nan)
    d["bat_non_couv"] = (nb - d["n_bat_couv"]).clip(lower=0)
    d["dist_moy"] = np.where(nb > 0, d["dist_sum"] / nb.where(nb > 0), np.nan)
    n_fonct = d["n_eau"] - d.get("n_pea_nonfonct", 0)
    d["bat_par_point"] = np.where(n_fonct > 0, nb / n_fonct.where(n_fonct > 0), np.nan)
    return d


def aggregate(level: str, region=None, pref=None, fact=None, commune=None) -> pd.DataFrame:
    """level in region|prefecture|commune|canton. Ajoute les ouvrages non
    rattaches a un canton aux niveaux prefecture et region."""
    c = filt_cantons(region, pref, fact, commune)
    if level == "canton":
        d = c.copy()
        d["nom"] = d["canton"]
        d["geo_id"] = d["cid"]
        return indicators(d)
    keys = {"region": ["region"], "prefecture": ["region", "pref_key"],
            "commune": ["region", "pref_key", "commune_key"]}[level]
    agg = {k: "sum" for k in SUM_COLS}
    agg["fri_moy"] = "mean"
    d = c.groupby(keys, as_index=False).agg(agg)
    if level in ("region", "prefecture") and not commune:
        h = HORS.copy()
        h["region"] = h["pref_key"].map(PREF_REGION)
        if region:
            h = h[h["region"] == region]
        if pref:
            h = h[h["pref_key"] == pref]
        h = h.groupby(keys, as_index=False)[["capacite", "capacite_fonct", "n_eau", "n_ouvrages"]].sum()
        d = d.merge(h, on=keys, how="left", suffixes=("", "_h"))
        for col in ["capacite", "capacite_fonct", "n_eau", "n_ouvrages"]:
            d[col] = d[col] + d[f"{col}_h"].fillna(0)
            d = d.drop(columns=f"{col}_h")
    if level == "region":
        d["nom"] = d["region"]
        d["geo_id"] = d["region"]
    elif level == "prefecture":
        d["nom"] = d["pref_key"].map(PREF_LABEL)
        d["geo_id"] = d["pref_key"]
    else:
        d["nom"] = d["commune_key"].map(COMMUNE_LABEL)
        d["prefecture"] = d["pref_key"].map(PREF_LABEL)
        d["geo_id"] = d["commune_key"]
    return indicators(d)


def national(region=None, pref=None, fact=None, commune=None) -> dict:
    d = aggregate("region", region, pref, fact, commune)
    s = d[SUM_COLS].sum()
    cap = s["capacite_fonct"]
    return {
        "pop_ref": s["pop_ref"], "n_eau": s["n_eau"], "capacite": cap,
        "taux": min(cap / s["pop_ref"], 1) * 100 if s["pop_ref"] else np.nan,
        "deficit": float(indicators(d)["deficit_epe"].sum()),
        "non_desservie": float(indicators(d)["pop_non_desservie"].sum()),
        "hab_epe": s["pop_ref"] / (cap / K.EPE_HAB) if cap else np.nan,
        "n_bat": s["n_bat"], "n_bat_couv": s["n_bat_couv"], "bat_non_couv": max(s["n_bat"] - s["n_bat_couv"], 0),
        "taux_couv": s["n_bat_couv"] / s["n_bat"] * 100 if s["n_bat"] else np.nan,
        "dist_moy": s["dist_sum"] / s["n_bat"] if s["n_bat"] else np.nan,
        "bat_par_point": s["n_bat"] / (s["n_eau"] - s["n_pea_nonfonct"]) if s["n_eau"] - s["n_pea_nonfonct"] > 0 else np.nan,
    }


# ---------------------------------------------------------------------------
# Score de priorite (canton)
# ---------------------------------------------------------------------------
def pct_rank(s: pd.Series) -> pd.Series:
    return s.rank(pct=True, method="average").fillna(0)


def priority(weights: dict, excl_lome: bool = True, region=None, pref=None, fact=None, commune=None) -> pd.DataFrame:
    d = aggregate("canton", fact=fact)  # score calcule a l'echelle nationale, puis filtre
    if excl_lome:
        d = d[~d["grand_lome"]]
    comp = pd.DataFrame(index=d.index)
    # acces par batiment : deficit de couverture et nombre de batiments non couverts
    comp["deficit"] = 1 - d["taux_couv"].fillna(100) / 100
    comp["pop"] = pct_rank(d["bat_non_couv"])
    expo_pts = d["part_exposes"] / 100
    expo_zone = d["part_cellules_risque"].fillna(0)
    comp["risque"] = np.maximum(pct_rank(expo_pts.where(expo_pts > 0)).where(expo_pts > 0, 0),
                                np.clip(expo_zone * 5, 0, 1))
    comp["fonct"] = np.where(d["n_pea"] > 0, d["n_pea_nonfonct"] / d["n_pea"].replace(0, np.nan), 0)
    comp["durable"] = ((d["n_PEA"] + d["n_COSO"] + d["n_CHATEAU"] + d["n_BF"]) == 0).astype(float)
    comp = comp.fillna(0)
    w = pd.Series(weights, dtype=float)
    tot = w.sum() or 1
    d = d.copy()
    d["score"] = (comp[w.index] * w).sum(axis=1) / tot * 100
    for c in comp.columns:
        d[f"comp_{c}"] = comp[c] * 100
    d["classe"] = pd.cut(d["score"], [-1, 30, 45, 60, 101], labels=["Faible", "Modérée", "Élevée", "Critique"]).astype(str)
    d["rang"] = d["score"].rank(ascending=False, method="first").astype(int)
    if region:
        d = d[d["region"] == region]
    if pref:
        d = d[d["pref_key"] == pref]
    if commune:
        d = d[d["commune_key"] == commune]
    return d.sort_values("score", ascending=False)


DEFAULT_WEIGHTS = {"deficit": 40, "pop": 25, "risque": 15, "fonct": 10, "durable": 10}


# ---------------------------------------------------------------------------
# Simulation d'investissement
# ---------------------------------------------------------------------------
def simulate(p: dict, prio: pd.DataFrame) -> pd.DataFrame:
    """p : horizon, objectif, cap_pmh, cap_bf, cap_pea, panne, techno, budget (FCFA),
    protect (bool), couts (dict). prio : sortie de priority() (ordre = priorite)."""
    d = prio.copy()
    fact = facteur(p["horizon"], 12)  # population estimee a la fin de l'annee cible
    d["pop_h"] = d["pop_2022"] * fact
    panne = p["panne"] / 100
    capP, capB, capE = p["cap_pmh"], p["cap_bf"], p["cap_pea"]
    cap_fonct = (d["n_PMH"] * capP * (1 - panne) + d["n_BF"] * capB + d["n_pea_fonct"] * capE
                 + d["n_CHATEAU"] * K.CAPACITE_DEFAUT["CHATEAU"] + d["n_COSO"] * capE)
    d["cap_avant"] = cap_fonct
    cible = d["pop_h"] * p["objectif"] / 100
    # 1) maintenance : remise en service des PMH en panne et des PEA incomplets,
    #    dans la limite du besoin du canton
    besoin = (cible - cap_fonct).clip(lower=0)
    n_pmh_ko = np.round(d["n_PMH"] * panne)
    r_pmh = np.minimum(n_pmh_ko, np.ceil(besoin / capP))
    besoin2 = (besoin - r_pmh * capP).clip(lower=0)
    r_pea = np.minimum(d["n_pea_nonfonct"], np.ceil(besoin2 / capE))
    cap_rehab = r_pmh * capP + r_pea * capE
    gap = (besoin - cap_rehab).clip(lower=0)
    # 2) nouveaux ouvrages
    c = p["couts"]
    tech = p["techno"]
    if tech == "pmh":
        n_new = np.ceil(gap / capP); cost_new = n_new * c["PMH"]; cap_new = n_new * capP
    elif tech == "pv":
        n_new = np.ceil(gap / capE); cost_new = n_new * c["PV"]; cap_new = n_new * capE
    elif tech == "pea":
        n_new = np.ceil(gap / capE); cost_new = n_new * c["PEA"]; cap_new = n_new * capE
    else:
        n_pv = np.ceil(gap / 2 / capE); n_pm = np.ceil(gap / 2 / capP)
        n_new = n_pv + n_pm; cost_new = n_pv * c["PV"] + n_pm * c["PMH"]; cap_new = n_pv * capE + n_pm * capP
    d["n_rehab"] = r_pmh + r_pea
    d["cout_rehab"] = r_pmh * c["PMH_REHAB"] + r_pea * c["PEA_REHAB"]
    d["n_neufs"] = n_new
    d["cout_neufs"] = cost_new + n_new * c["ENTRETIEN"]
    d["n_protect"] = d["n_exposes"] if p["protect"] else 0
    d["cout_protect"] = d["n_protect"] * c["PROTECT"]
    d["cout_total"] = d["cout_rehab"] + d["cout_neufs"] + d["cout_protect"]
    d["cap_apres"] = cap_fonct + cap_rehab + cap_new
    d["gain"] = (np.minimum(d["cap_apres"], d["pop_h"]) - np.minimum(cap_fonct, d["pop_h"])).clip(lower=0)
    d = d.sort_values("score", ascending=False)
    d["cumul"] = d["cout_total"].cumsum()
    budget = p["budget"]
    if not budget:
        d["finance"] = True
    else:
        # financement dans l'ordre de priorite ; un canton trop cher est saute au profit des suivants
        reste, fin = budget, []
        for c in d["cout_total"].values:
            ok = c <= reste
            fin.append(bool(ok))
            reste -= c if ok else 0
        d["finance"] = fin
    return d


def sim_summary(d: pd.DataFrame) -> dict:
    f = d[d["finance"]]
    pop = d["pop_h"].sum()
    avant = np.minimum(d["cap_avant"], d["pop_h"]).sum()
    apres = avant + f["gain"].sum()
    return {
        "cout": f["cout_total"].sum(), "neufs": f["n_neufs"].sum(), "rehab": f["n_rehab"].sum(),
        "gain": f["gain"].sum(), "taux_avant": avant / pop * 100 if pop else 0,
        "taux_apres": apres / pop * 100 if pop else 0, "n_cantons": int((f["cout_total"] > 0).sum()),
        "cout_total_besoin": d["cout_total"].sum(),
        "rehab_besoin": d["n_rehab"].sum(), "neufs_besoin": d["n_neufs"].sum(),
    }
