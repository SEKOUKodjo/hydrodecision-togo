"""
=============================================================================
 HYDRODECISION TOGO  |  Pipeline de traitement des donnees
-----------------------------------------------------------------------------
 Lit les donnees brutes (data/raw), les nettoie, les harmonise, les croise
 (population, risque d'inondation, projet COSO) et exporte des fichiers
 .parquet / .json compacts dans data/processed. L'application ne fait plus
 aucun calcul lourd au demarrage.

 Usage :  python data_prep.py
=============================================================================
"""
from __future__ import annotations

import difflib
import json
import re
import sqlite3
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely.geometry import Point, shape, mapping
from unidecode import unidecode

warnings.filterwarnings("ignore")

BASE = Path(__file__).resolve().parent
RAW = BASE / "data" / "raw"
OUT = BASE / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# PARAMETRES (modifiables)
# ---------------------------------------------------------------------------
ANNEE_RECENSEMENT = 2022
ANNEE_REFERENCE = 2026
TAUX_CROISSANCE = 0.023  # accroissement annuel moyen 2010-2022 (INSEED, RGPH-5, resultats definitifs 2023)

# Capacite normative d'un ouvrage = nombre d'habitants desservis (norme EPE
# Togo : 1 EPE = 250 hab. ; un robinet de borne-fontaine / PEA = 2 EPE).
CAPACITE = {
    "PMH": 250,
    "BF": 500,
    "PEA": 500,
    "CHATEAU": 500,
    "COSO": 500,
}
CATEGORIES = {
    "PMH": "Pompe à motricité humaine (PMH)",
    "BF": "Borne-fontaine",
    "PEA": "Poste d'eau autonome (PEA)",
    "CHATEAU": "Château d'eau / forage",
    "COSO": "Forage photovoltaïque COSO",
    "DIGUE": "Digue / petit barrage",
    "BARRAGE": "Barrage (AEP / irrigation)",
    "AGENCE": "Agence TdE",
}
EAU_POTABLE = ["PMH", "BF", "PEA", "CHATEAU", "COSO"]

# Types COSO destines a l'eau de boisson communautaire (comptes comme EPE)
COSO_TYPES_COMMUNAUTAIRES = {
    "Forages photovoltaïques dans les communautés pour eau de boisson",
    "Forages photovoltaïques dans les marchés pour eau de boisson",
    "Forage Photovoltaïque (Centre communautaire)",
    "Forage Photovoltaïque (Salle de réunion)",
}

LOG: list[dict] = []  # journal de nettoyage (affiche dans l'application)


def log(etape: str, detail: str, n: int | float | None = None):
    LOG.append({"etape": etape, "detail": detail, "n": None if n is None else float(n)})
    print(f"  - [{etape}] {detail}" + ("" if n is None else f" : {n:,.0f}"))


# ---------------------------------------------------------------------------
# UTILITAIRES
# ---------------------------------------------------------------------------
def key(s) -> str:
    """Cle de jointure : sans accent, majuscules, ponctuation unifiee."""
    if s is None or (isinstance(s, float) and np.isnan(s)) or pd.isna(s):
        return ""
    s = unidecode(str(s)).upper().strip()
    s = re.sub(r"[_/'’`\.]", " ", s)
    s = re.sub(r"-", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def pretty(s) -> str:
    if pd.isna(s) or str(s).strip() == "":
        return "Non renseigné"
    return re.sub(r"\s+", " ", str(s)).strip()


NR_VALUES = {"", "NSP", "N/A", "NA", "NAN", "NONE", "NEANT", "NULL", "-"}


def clean_modalite(val) -> str:
    """Harmonise les modalites : accolades, casse, valeurs manquantes."""
    if val is None or pd.isna(val):
        return "Non renseigné"
    v = re.sub(r"[{}]", "", str(val)).strip()
    if unidecode(v).upper().strip() in NR_VALUES:
        return "Non renseigné"
    return v


ORGANISME_MAP = {
    "TDE": "TdE (Togolaise des Eaux)",
    "HYDRAULIQUE VILLAGEOISE": "Hydraulique villageoise",
    "AUTRE": "Autre",
    "MIXTE": "Mixte",
}


def clean_organisme(val) -> str:
    v = clean_modalite(val)
    return ORGANISME_MAP.get(unidecode(v).upper(), v)


def parse_point(val):
    """'[lon,lat]' ou multiligne -> (lon, lat) du centroide. NaN si hors Togo."""
    if pd.isna(val):
        return (np.nan, np.nan)
    nums = [float(x) for x in re.findall(r"-?\d+\.?\d*", str(val))]
    if len(nums) < 2:
        return (np.nan, np.nan)
    lon, lat = np.mean(nums[0::2]), np.mean(nums[1::2])
    if not (-0.3 < lon < 2.0 and 5.9 < lat < 11.2):
        return (np.nan, np.nan)
    return (round(lon, 6), round(lat, 6))


# ---------------------------------------------------------------------------
# 1. INVENTAIRE HYDRAULIQUE
# ---------------------------------------------------------------------------
print("\n1. Inventaire hydraulique")


def load_inventory(fname: str, code: str, org_col: str | None = None) -> pd.DataFrame:
    df = pd.read_excel(RAW / fname)
    n0 = len(df)
    ll = df["coordonnees"].map(parse_point)
    out = pd.DataFrame({
        "uid": df["id"].astype(str),
        "code": code,
        "categorie": CATEGORIES[code],
        "region": df["region_nom_bdd"].map(pretty),
        "prefecture": df["prefecture_nom_bdd"].map(pretty),
        "commune": df["commune_nom_bdd"].map(pretty),
        "canton": df["canton_nom_bdd"].map(pretty),
        "localite": df["nom_localite"].map(pretty) if "nom_localite" in df else "Non renseigné",
        "lon": [p[0] for p in ll],
        "lat": [p[1] for p in ll],
    })
    out["organisme"] = df[org_col].map(clean_organisme) if org_col else "Non renseigné"
    # doublons : meme identifiant, ou memes coordonnees + meme localite
    d1 = out.duplicated("uid")
    d2 = out.duplicated(["lon", "lat", "localite", "canton"]) & out["lon"].notna()
    out = out[~(d1 | d2)].copy()
    log("Doublons", f"{CATEGORIES[code]} : lignes supprimées (même point, même localité)", n0 - len(out))
    nb = out["lon"].isna().sum()
    if nb:
        log("Coordonnées", f"{CATEGORIES[code]} : coordonnées absentes ou hors Togo", nb)
    return out, df.loc[out.index]


pmh, _ = load_inventory("pmh.xlsx", "PMH", "organisme")
bf, _ = load_inventory("bornes_fontaines.xlsx", "BF", "borne_fontaine_organisme")
pea, pea_raw = load_inventory("pea.xlsx", "PEA")
cht, _ = load_inventory("chateaux_forages.xlsx", "CHATEAU", "organisme")
dig, _ = load_inventory("digues.xlsx", "DIGUE")
bar, bar_raw = load_inventory("barrages.xlsx", "BARRAGE")
age, age_raw = load_inventory("agences_tde.xlsx", "AGENCE")

# Etat d'equipement des PEA (seule information de fonctionnalite disponible)
PEA_ETAT = {
    "Avec pompe et tank": "Complet (pompe + réservoir)",
    "Avec tank sans pompe": "Incomplet : réservoir sans pompe",
    "Avec pompe sans tank": "Incomplet : pompe sans réservoir",
    "Sans pompe ni tank": "Non équipé (ni pompe ni réservoir)",
}
pea["etat"] = pea_raw["forage_type"].map(clean_modalite).map(lambda v: PEA_ETAT.get(v, "Non renseigné")).values
pea["fonctionnel"] = np.where(pea["etat"].str.startswith("Complet"), "Oui",
                              np.where(pea["etat"] == "Non renseigné", "Inconnu", "Non"))
log("Modalités", "PEA : 'forage_type' recodé en état d'équipement (5 modalités harmonisées)")

age["etat"] = age_raw["activite_statut"].map(clean_modalite).replace(
    {"Utilise": "En service", "Inacheve": "Inachevé"}).values
age["fonctionnel"] = np.where(age["etat"] == "En service", "Oui",
                              np.where(age["etat"] == "Non renseigné", "Inconnu", "Non"))
age["organisme"] = "TdE (Togolaise des Eaux)"
log("Modalités", "Agences TdE : '{Utilise}', 'Nsp', 'Nsp ', 'N/a' harmonisés")

for d in (pmh, bf, cht, dig, bar):
    d["etat"] = "Non renseigné"
    d["fonctionnel"] = "Inconnu"
log("Modalités", "Organismes : 'TDE'/'TdE', 'Nsp', 'autre' harmonisés")

# Fichiers redondants ecartes
log("Fichiers redondants", "PMH (2 exports identiques), digues (2), bornes TdE/HV et châteaux TdE "
    "(sous-ensembles des fichiers globaux) : un seul fichier conservé par type", None)

# ---------------------------------------------------------------------------
# 2. PROJET COSO
# ---------------------------------------------------------------------------
print("\n2. Projet COSO")
cj = json.load(open(RAW / "coso_eau.geojson", encoding="utf-8"))
coso = pd.DataFrame([f["properties"] for f in cj["features"]])
num_cols = ["estimated_cost", "contract_amount_work_companies", "total_contract_amount_paid",
            "population", "direct_beneficiaries_men", "direct_beneficiaries_women",
            "depth_of_drilling", "drilling_flow_rate", "latitude", "longitude",
            "care_and_maintenance_amount_on_village_account",
            "amount_of_the_care_and_maintenance_fund_expected", "beneficiary_villages_count"]
for c in num_cols:
    coso[c] = pd.to_numeric(coso[c].replace({"None": np.nan}), errors="coerce")
hier = coso["hierarchy"].fillna("").str.split(">").map(lambda l: [x.strip() for x in l])
coso["localite"] = hier.map(lambda l: l[0] if len(l) > 0 else "").map(pretty)
coso["canton_raw"] = hier.map(lambda l: l[1] if len(l) > 1 else "")
coso["commune_raw"] = hier.map(lambda l: l[2] if len(l) > 2 else "")
coso["prefecture_raw"] = hier.map(lambda l: l[3] if len(l) > 3 else "")
coso["region_raw"] = hier.map(lambda l: l[4] if len(l) > 4 else "")
# valeurs aberrantes techniques
bad_depth = (coso["depth_of_drilling"] > 300) | (coso["depth_of_drilling"] < 10)
bad_flow = coso["drilling_flow_rate"] > 50
log("Valeurs aberrantes", "COSO : profondeurs de forage < 10 m ou > 300 m écartées", bad_depth.sum())
log("Valeurs aberrantes", "COSO : débits > 50 m³/h écartés", bad_flow.sum())
coso.loc[bad_depth, "depth_of_drilling"] = np.nan
coso.loc[bad_flow, "drilling_flow_rate"] = np.nan
coso["avancement"] = coso["current_status_of_the_site"].map(pretty)
coso["plan_maintenance"] = coso["existence_of_maintenance_plan"].astype(str).str.lower().eq("true")
coso["communautaire"] = coso["type"].isin(COSO_TYPES_COMMUNAUTAIRES)
coso["type_court"] = coso["type"].replace({
    "Forages photovoltaïques dans les communautés pour eau de boisson": "Communautés (eau de boisson)",
    "Forages photovoltaïques pour les activités maraîchères": "Activités maraîchères",
    "Forages photovoltaïques dans les établissements scolaires": "Établissements scolaires",
    "Forage Photovoltaïque (Centre communautaire)": "Centre communautaire",
    "Forages photovoltaïques dans les marchés pour eau de boisson": "Marchés (eau de boisson)",
    "Forage Photovoltaïque (Salle de réunion)": "Centre communautaire",  # 1 seul forage : regroupe
})
coso["works_type"] = coso["works_type"].map(pretty)

# ---------------------------------------------------------------------------
# 3. POPULATION (RGPH-5 2022) : parseur hierarchique region > prefecture >
#    commune > canton avec corrections explicites
# ---------------------------------------------------------------------------
print("\n3. Population")
pop = pd.read_excel(RAW / "population_2022.xlsx", header=None, skiprows=7)
pop.columns = ["nom", "total", "hommes", "femmes"]
pop = pop.dropna(subset=["nom"])
pop["nom"] = pop["nom"].astype(str).str.strip()
REGIONS = {"SAVANES": "Savanes", "KARA": "Kara", "CENTRALE": "Centrale",
           "PLATEAUX": "Plateaux", "MARITIME": "Maritime"}
PREF_ALIAS = {"TOTOAL AVE": "AVE"}  # libelle errone dans la source


def commune_base(n):
    m = re.match(r"^(.*?)\s*(\d+)(\s*\+.*)?$", n)
    return (key(m.group(1)), int(m.group(2))) if m else (None, None)


rows, reg, pref, com = [], None, None, None
names = pop["nom"].tolist()
seen_com: dict[str, int] = {}
for i, r in enumerate(pop.itertuples(index=False)):
    n = r.nom
    k = key(n)
    if k == "TOGO" or k == "DAGL":
        continue  # DAGL = District autonome du Grand Lome (agregat redondant)
    if k in REGIONS:
        reg, lvl = REGIONS[k], "region"
    else:
        b, num = commune_base(n)
        nxt = names[i + 1] if i + 1 < len(names) else ""
        nb, _ = commune_base(nxt)
        k_alias = PREF_ALIAS.get(k, k)
        if b is not None and pref is not None and b == key(pref):
            # commune ; correction des numeros dupliques (AMOU 2 x2, EST-MONO 1 x2)
            cname = f"{pref} {num}"
            if cname in seen_com:
                num = max(v for kk, v in seen_com.items() if kk.startswith(pref + " ")) + 1
                cname = f"{pref} {num}"
                log("Population", f"Numéro de commune dupliqué corrigé -> {cname}")
            seen_com[cname] = num
            com, lvl = cname, "commune"
        elif nb is not None and nb == k_alias:
            pref, com, lvl = k_alias, None, "prefecture"
        else:
            lvl = "canton"
    rows.append({"niveau": lvl, "region": reg, "pref_key": key(pref) if pref else None,
                 "commune_key": key(com) if com else None, "nom": n,
                 "pop_2022": float(r.total), "hommes": float(r.hommes), "femmes": float(r.femmes)})
P = pd.DataFrame(rows)
cant = P[P["niveau"] == "canton"].copy()
cant["canton_key"] = cant["nom"].map(key)
cant = cant.groupby(["region", "pref_key", "canton_key"], as_index=False).agg(
    nom=("nom", "first"), commune_key=("commune_key", "first"),
    pop_2022=("pop_2022", "sum"), hommes=("hommes", "sum"), femmes=("femmes", "sum"))
tot_pop = cant["pop_2022"].sum()
log("Population", f"{len(cant)} cantons/quartiers extraits ; population totale", tot_pop)
FACT = (1 + TAUX_CROISSANCE) ** (ANNEE_REFERENCE - ANNEE_RECENSEMENT)
cant["pop_ref"] = cant["pop_2022"] * FACT

# ---------------------------------------------------------------------------
# 4. CLES TERRITORIALES (harmonisation inventaire <-> population)
# ---------------------------------------------------------------------------
print("\n4. Harmonisation territoriale")
inv = pd.concat([pmh, bf, pea, cht, dig, bar, age], ignore_index=True)
inv["pref_key"] = inv["prefecture"].map(key)
inv["canton_key_raw"] = inv["canton"].map(key)

# COSO -> memes colonnes
coso_inv = pd.DataFrame({
    "uid": "COSO-" + coso["id"].astype(str), "code": "COSO", "categorie": CATEGORIES["COSO"],
    "region": coso["region_raw"].str.title(), "prefecture": coso["prefecture_raw"].str.title(),
    "commune": coso["commune_raw"].str.title(), "canton": coso["canton_raw"].str.title(),
    "localite": coso["localite"],
    "lon": np.where(coso["longitude"].abs() > 0.01, coso["longitude"], np.nan),
    "lat": np.where(coso["latitude"].abs() > 0.01, coso["latitude"], np.nan),
    "organisme": "Projet COSO (Banque mondiale)", "etat": coso["avancement"],
    "fonctionnel": np.where(coso["avancement"].isin(["Réception définitive", "Réception provisoire",
                                                     "Achevé", "Réception technique"]), "Oui", "Inconnu"),
})
coso_inv["pref_key"] = coso["prefecture_raw"].map(key)
coso_inv["canton_key_raw"] = coso["canton_raw"].map(key)
coso_inv["communautaire"] = coso["communautaire"].values
inv["communautaire"] = True

# Prefectures : alignement des cles inventaire / population
pop_prefs = set(cant["pref_key"])
PREF_FIX = {"PLAINE DU MO": "MO", "PLAINE DE MO": "MO", "NAKI OUEST": "KPENDJAL OUEST",
            "LOME COMMUNE": "GOLFE"}


def match_pref(k):
    if k in pop_prefs:
        return k
    if k in PREF_FIX and PREF_FIX[k] in pop_prefs:
        return PREF_FIX[k]
    m = difflib.get_close_matches(k, list(pop_prefs), n=1, cutoff=0.8)
    return m[0] if m else k


for d in (inv, coso_inv):
    d["pref_key"] = d["pref_key"].map(match_pref)
miss = set(inv["pref_key"]) - pop_prefs
log("Territoires", f"Préfectures inventaire sans population : {sorted(miss) or 'aucune'}")

# Cantons : correspondance exacte puis approximative dans la meme prefecture
cmap: dict[tuple, str] = {}
pop_by_pref = cant.groupby("pref_key")["canton_key"].apply(list).to_dict()


def match_canton(pk, ck):
    if (pk, ck) in cmap:
        return cmap[(pk, ck)]
    cands = pop_by_pref.get(pk, [])
    res = None
    if ck in cands:
        res = ck
    elif ck:
        # variantes : "A B" vs "A", tokens communs
        m = difflib.get_close_matches(ck, cands, n=1, cutoff=0.82)
        if m:
            res = m[0]
        else:
            for c in cands:
                toks = set(c.split())
                if ck in c.split(" ") or (set(ck.split()) & toks and (ck.startswith(c) or c.startswith(ck))):
                    res = c
                    break
    cmap[(pk, ck)] = res
    return res


for d in (inv, coso_inv):
    d["canton_key"] = [match_canton(p, c) for p, c in zip(d["pref_key"], d["canton_key_raw"])]
ok = inv["canton_key"].notna().mean()
log("Territoires", f"Ouvrages rattachés à un canton du recensement : {ok:.1%}")

# ---------------------------------------------------------------------------
# 5. GEOMETRIES (simplifiees) + rattachement spatial des cantons
# ---------------------------------------------------------------------------
print("\n5. Géométries")


def load_geo(level):
    g = json.load(open(RAW / "geo" / f"tgo_admin{level}.geojson", encoding="utf-8"))
    feats = []
    for f in g["features"]:
        geom = shape(f["geometry"]).simplify(0.002 if level == 3 else 0.003, preserve_topology=True)
        feats.append({"props": f["properties"], "geom": geom})
    return feats


G1, G2, G3 = load_geo(1), load_geo(2), load_geo(3)


def fc(feats, idkey):
    out = {"type": "FeatureCollection", "features": []}
    for f in feats:
        gj = json.loads(shapely.to_geojson(shapely.set_precision(f["geom"], 0.0001)))
        out["features"].append({"type": "Feature", "id": f["props"][idkey],
                                "properties": {"id": f["props"][idkey]}, "geometry": gj})
    return out


# Region
for f in G1:
    f["props"]["rid"] = f["props"]["adm1_name"]
json.dump(fc(G1, "rid"), open(OUT / "geo_region.json", "w"))
# Prefecture : cle = pref_key population
g2map = {}
for f in G2:
    k = match_pref(key(f["props"]["adm2_name"]))
    f["props"]["pid"] = k
    g2map[key(f["props"]["adm2_name"])] = k
json.dump(fc(G2, "pid"), open(OUT / "geo_prefecture.json", "w"))
log("Territoires", f"Préfectures cartographiées : {len(set(f['props']['pid'] for f in G2) & pop_prefs)}/{len(pop_prefs)}")

# Canton : cle = pref_key|canton_key (rattachement par nom) ; repli spatial
c3 = []
for f in G3:
    pk = match_pref(key(f["props"]["adm2_name"]))
    ck = match_canton(pk, key(f["props"]["adm3_name"]))
    f["props"]["cid"] = f"{pk}|{ck}" if ck else f"{pk}|?{key(f['props']['adm3_name'])}"
    c3.append(f)
matched3 = sum(1 for f in c3 if "|?" not in f["props"]["cid"])
log("Territoires", f"Polygones de cantons associés à la population : {matched3}/{len(c3)}")
json.dump(fc(c3, "cid"), open(OUT / "geo_canton.json", "w"))

# Repli spatial : ouvrages sans canton apparie mais avec coordonnees
tree3 = shapely.STRtree([f["geom"] for f in c3])
cids = np.array([f["props"]["cid"] for f in c3])


def spatial_canton(df):
    m = df["canton_key"].isna() & df["lon"].notna()
    if m.sum() == 0:
        return 0
    pts = shapely.points(df.loc[m, "lon"].values, df.loc[m, "lat"].values)
    idx_pt, idx_poly = tree3.query(pts, predicate="within")
    assign = pd.Series(cids[idx_poly], index=df.index[m][idx_pt])
    assign = assign[~assign.str.contains(r"\|\?")]
    assign = assign[~assign.index.duplicated()]
    df.loc[assign.index, "canton_key"] = assign.str.split("|").str[1]
    df.loc[assign.index, "pref_key"] = assign.str.split("|").str[0]
    return len(assign)


n_sp = spatial_canton(inv) + spatial_canton(coso_inv)
log("Territoires", "Ouvrages rattachés à leur canton par localisation GPS (repli)", n_sp)
log("Territoires", f"Taux final de rattachement au canton : {inv['canton_key'].notna().mean():.1%}")

# COSO sans coordonnees -> centre du canton (moyenne des ouvrages du canton)
cent = inv.dropna(subset=["lon", "canton_key"]).groupby(["pref_key", "canton_key"])[["lon", "lat"]].median()
m = coso_inv["lon"].isna()
for i in coso_inv.index[m]:
    k = (coso_inv.at[i, "pref_key"], coso_inv.at[i, "canton_key"])
    if k in cent.index:
        coso_inv.at[i, "lon"], coso_inv.at[i, "lat"] = cent.loc[k, "lon"], cent.loc[k, "lat"]
        coso_inv.at[i, "geo_approx"] = True
log("Coordonnées", "COSO : coordonnées nulles (0,0) remplacées par le centre du canton",
    int(coso_inv.get("geo_approx", pd.Series(dtype=bool)).fillna(False).sum()))

# Doublon potentiel COSO / PEA (meme ouvrage recense deux fois ?)
pea_xy = inv.loc[(inv["code"] == "PEA") & inv["lon"].notna(), ["lon", "lat"]].values
tr = cKDTree(pea_xy)
coso_xy = coso_inv[["lon", "lat"]].fillna(0).values
dist, _ = tr.query(coso_xy)
coso_inv["deja_recense_pea"] = (dist * 111_000 < 50) & coso_inv["lon"].notna() & ~coso_inv.get("geo_approx", False).fillna(False)
log("Doublons", "COSO : forages déjà présents dans l'inventaire PEA (< 50 m), non recomptés",
    int(coso_inv["deja_recense_pea"].sum()))

inv["deja_recense_pea"] = False
inv["geo_approx"] = False
coso_inv["geo_approx"] = coso_inv["geo_approx"].fillna(False).astype(bool)
points = pd.concat([inv, coso_inv], ignore_index=True)

# region harmonisee a partir de la prefecture (reference population)
pref_region = cant.groupby("pref_key")["region"].first().to_dict()
points["region"] = points["pref_key"].map(pref_region).fillna(points["region"].str.title())
pref_label = {}
for k in pop_prefs:
    lab = inv.loc[inv["pref_key"] == k, "prefecture"]
    pref_label[k] = lab.mode().iat[0] if len(lab) else k.title()
cant_label = cant.set_index(["pref_key", "canton_key"])["nom"].str.title().to_dict()
points["prefecture"] = points["pref_key"].map(pref_label).fillna(points["prefecture"])

# ---------------------------------------------------------------------------
# 6. RISQUE D'INONDATION (Flood Risk Index, grille 1 km)
# ---------------------------------------------------------------------------
print("\n6. Risque d'inondation")
con = sqlite3.connect(RAW / "fri_grid_1km.gpkg")
blobs = con.execute("select geom, FRI from fri_grid_1km").fetchall()
xs, ys, fri = [], [], []
for b, v in blobs:
    env = (b[3] >> 1) & 7
    hl = 8 + [0, 32, 48, 48, 64][env]
    c = shapely.from_wkb(bytes(b[hl:])).centroid
    xs.append(c.x); ys.append(c.y); fri.append(v)
xs, ys, fri = np.array(xs), np.array(ys), np.array(fri)
# Seuils naturels : la distribution est bimodale (groupe distinct >= 0,06,
# vide entre 0,04 et 0,06) -> Faible < 0,015 <= Modere < 0,025 <= Eleve < 0,06 <= Tres eleve
q50, q90, q99 = 0.015, 0.025, 0.06
log("Inondation", f"Grille FRI 1 km : {len(fri):,} cellules ; seuils naturels 0,015 / 0,025 / 0,06 ; "
    f"part des cellules en risque élevé ou très élevé : {(fri >= q90).mean():.1%}")
to_utm = Transformer.from_crs(4326, 32631, always_xy=True)
to_wgs = Transformer.from_crs(32631, 4326, always_xy=True)
gtree = cKDTree(np.c_[xs, ys])


def fri_class(v):
    if np.isnan(v):
        return "Non localisé"
    if v >= q99:
        return "Très élevé"
    if v >= q90:
        return "Élevé"
    if v >= q50:
        return "Modéré"
    return "Faible"


m = points["lon"].notna()
px, py = to_utm.transform(points.loc[m, "lon"].values, points.loc[m, "lat"].values)
dist, idx = gtree.query(np.c_[px, py])
vals = np.where(dist < 1000, fri[idx], np.nan)
points["fri"] = np.nan
points.loc[m, "fri"] = vals
points["risque"] = points["fri"].map(fri_class)
points["expose"] = points["risque"].isin(["Élevé", "Très élevé"])
log("Inondation", "Ouvrages en zone de risque élevé ou très élevé ",
    int(points["expose"].sum()))

# FRI moyen par canton (cellules dont le centre est dans le polygone)
lon_c, lat_c = to_wgs.transform(xs, ys)
cell_pts = shapely.points(lon_c, lat_c)
ip, ipoly = tree3.query(cell_pts, predicate="within")
cf = pd.DataFrame({"cid": cids[ipoly], "fri": fri[ip]})
fri_canton = cf.groupby("cid")["fri"].agg(fri_moy="mean", fri_max="max",
                                          part_cellules_risque=lambda s: (s >= q90).mean())
fri_canton.to_parquet(OUT / "fri_canton.parquet")
# cellules a risque eleve pour la carte (centres)
hi = fri >= q90
pd.DataFrame({"lon": np.round(lon_c[hi], 4), "lat": np.round(lat_c[hi], 4), "fri": fri[hi],
              "classe": np.where(fri[hi] >= q99, "Très élevé", "Élevé")}).to_parquet(OUT / "fri_cells_hi.parquet")

# ---------------------------------------------------------------------------
# 7. CAPACITE NORMATIVE (EPE) ET INDICATEURS
# ---------------------------------------------------------------------------
print("\n7. Indicateurs")
points["eau_potable"] = points["code"].isin(EAU_POTABLE) & points["communautaire"].fillna(True) \
    & ~points["deja_recense_pea"]
points["capacite"] = np.where(points["eau_potable"], points["code"].map(CAPACITE).fillna(0), 0)
# capacite fonctionnelle : PEA incomplets / non equipes ne desservent pas
points["capacite_fonct"] = np.where(points["fonctionnel"] == "Non", 0, points["capacite"])
points["epe"] = points["capacite"] / 250.0
points["canton_label"] = [cant_label.get((p, c), c.title() if isinstance(c, str) else "Non rattaché") for p, c in zip(points["pref_key"], points["canton_key"])]

pts_cols = ["uid", "code", "categorie", "region", "prefecture", "pref_key", "commune", "canton_label",
            "canton_key", "localite", "lon", "lat", "organisme", "etat", "fonctionnel",
            "eau_potable", "capacite", "capacite_fonct", "fri", "risque", "expose", "geo_approx"]
P_OUT = points[pts_cols].copy()
for c in ["code", "categorie", "region", "prefecture", "organisme", "etat", "fonctionnel", "risque"]:
    P_OUT[c] = P_OUT[c].astype("category")
P_OUT.to_parquet(OUT / "points.parquet", index=False)

# ---- agregation canton (unite de base)
pts_c = points.dropna(subset=["canton_key"])
g = pts_c.groupby(["pref_key", "canton_key"])
agg = pd.DataFrame({
    "n_ouvrages": g.size(),
    "n_eau": g["eau_potable"].sum(),
    "capacite": g["capacite"].sum(),
    "capacite_fonct": g["capacite_fonct"].sum(),
    "n_exposes": g.apply(lambda d: (d["expose"] & d["eau_potable"]).sum()),
    "n_pea_nonfonct": g.apply(lambda d: ((d["code"] == "PEA") & (d["fonctionnel"] == "Non")).sum()),
    "n_pea": g.apply(lambda d: (d["code"] == "PEA").sum()),
})
for code in CATEGORIES:
    agg[f"n_{code}"] = g.apply(lambda d, c=code: ((d["code"] == c) & ((c != "COSO") | d["eau_potable"])).sum())
agg = agg.reset_index()
C = cant.merge(agg, on=["pref_key", "canton_key"], how="left")
num = [c for c in agg.columns if c not in ("pref_key", "canton_key")]
C[num] = C[num].fillna(0)
C["cid"] = C["pref_key"] + "|" + C["canton_key"]
C = C.merge(fri_canton, left_on="cid", right_index=True, how="left")
C["prefecture"] = C["pref_key"].map(pref_label)
C["commune"] = C["commune_key"].str.title()
C["canton"] = C["nom"].str.title()
C["cartographie"] = C["cid"].isin(set(cids))
C.to_parquet(OUT / "cantons.parquet", index=False)
log("Indicateurs", f"Table canton : {len(C)} unités, {int(C['cartographie'].sum())} cartographiées")

# ouvrages hors canton apparie : conserves pour les agregats region / prefecture
hors = points[points["canton_key"].isna()]
hp = hors.groupby("pref_key").agg(capacite=("capacite", "sum"), capacite_fonct=("capacite_fonct", "sum"),
                                  n_eau=("eau_potable", "sum"), n_ouvrages=("uid", "size")).reset_index()
hp.to_parquet(OUT / "hors_canton_pref.parquet", index=False)
log("Territoires", "Ouvrages non rattachés à un canton (comptés au niveau préfecture)", len(hors))

# ---------------------------------------------------------------------------
# 8. COSO (table detaillee) + references de couts
# ---------------------------------------------------------------------------
coso_out = coso[["id", "title", "type", "type_court", "works_type", "avancement", "status",
                 "estimated_cost", "contract_amount_work_companies", "total_contract_amount_paid",
                 "population", "direct_beneficiaries_men", "direct_beneficiaries_women",
                 "depth_of_drilling", "drilling_flow_rate", "plan_maintenance",
                 "care_and_maintenance_amount_on_village_account", "beneficiary_villages_count",
                 "communautaire", "localite", "projects", "launch_date", "work_completion_date"]].copy()
coso_out["region"] = coso["region_raw"].str.title()
coso_out["prefecture"] = coso["prefecture_raw"].str.title()
coso_out["canton"] = coso["canton_raw"].str.title()
coso_out["lon"] = coso_inv["lon"].values
coso_out["lat"] = coso_inv["lat"].values
coso_out["geo_approx"] = coso_inv["geo_approx"].values
coso_out["expose"] = points.loc[points["code"] == "COSO", "expose"].values
coso_out.to_parquet(OUT / "coso.parquet", index=False)
cm = coso_out["contract_amount_work_companies"]
cost_ref = {
    "coso_construction_median": float(cm[coso_out["works_type"] == "Construction"].median()),
    "coso_rehab_median": float(cm[coso_out["works_type"].str.startswith("Réhabilitation")].median()),
    "coso_min": float(cm.min()), "coso_max": float(cm.max()), "coso_n": int(cm.notna().sum()),
    "coso_entretien": float(coso_out["care_and_maintenance_amount_on_village_account"].median()),
}

# Consommation TdE (contexte)
tde = pd.read_csv(RAW / "tde_consommation.csv")
tde.to_parquet(OUT / "tde_consommation.parquet", index=False)

meta = {
    "annee_recensement": ANNEE_RECENSEMENT, "annee_reference": ANNEE_REFERENCE,
    "taux_croissance": TAUX_CROISSANCE, "capacite": CAPACITE, "categories": CATEGORIES,
    "fri_seuils": {"p50": q50, "p90": q90, "p99": q99},
    "pop_2022": float(tot_pop), "pop_ref": float(cant["pop_ref"].sum()),
    "cost_ref": cost_ref, "log": LOG,
    "n_points": int(len(points)), "n_eau": int(points["eau_potable"].sum()),
}
json.dump(meta, open(OUT / "meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nTermine. Fichiers dans", OUT)
