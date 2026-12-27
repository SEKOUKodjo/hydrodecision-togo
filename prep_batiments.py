"""
Prepare l'indicateur d'acces a l'eau par batiment (a lancer apres data_prep.py).

Donnee externe : Google Open Buildings v3 (Google Research, 2023), version « points »
(centre de chaque batiment detecte sur image satellite, surface, confiance).
Licence CC BY 4.0 et ODbL v1.0 : https://sites.research.google/open-buildings/

Etapes :
  1. telechargement des 4 tuiles qui couvrent le Togo (environ 1,5 Go compresses, lus en flux),
     conservation des seuls batiments situes au Togo, de confiance >= 0,70 et de surface >= 20 m2
     (extrait : data/raw/open_buildings_togo.parquet, 37 Mo, et open_buildings_togo.json pour le compte initial) ;
  2. filtre (deja applique a l'extrait) : confiance >= 0,70 et surface >= 20 m2 ;
  3. milieu urbain ou rural : agglomerations de cellules de 1 km2 contigues d'au moins 300 batiments/km2
     totalisant au moins 3 000 batiments (adaptation du « degre d'urbanisation » des Nations unies) ;
  4. distance de chaque batiment au point d'eau potable fonctionnel le plus proche ;
  5. batiment couvert : a 500 m au plus en ville, a 1 km au plus en zone rurale ;
  6. rattachement au canton (contours) et agregation ; les batiments des cantons sans contour
     (quartiers du Grand Lome surtout) leur sont repartis au prorata de la population ; un canton sans contour
     situe dans le contour d'un voisin (reperes par ses points d'eau) partage les batiments de ce contour au
     prorata de la population (valeurs estimees).
Sorties (data/processed) : batiments_canton.parquet, batiments_hors.parquet, batiments_grille.parquet,
batiments_meta.json
"""
import gzip
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from scipy import ndimage
from scipy.spatial import cKDTree

import config as K

BASE = Path(__file__).resolve().parent
RAW = BASE / "data" / "raw"
OUT = BASE / "data" / "processed"
CACHE = RAW / "open_buildings_togo.parquet"
URL = "https://storage.googleapis.com/open-buildings-data/v3/points_s2_level_4_gzip/{}_buildings.csv.gz"
TUILES = ["0e3", "0fd", "103", "11d"]          # cellules S2 de niveau 4 qui recouvrent le Togo
BBOX = (-0.2, 6.0, 1.9, 11.2)                  # lon min, lat min, lon max, lat max

geo_reg = json.load(open(OUT / "geo_region.json", encoding="utf-8"))
TOGO = shapely.union_all([shapely.from_geojson(json.dumps(f["geometry"])) for f in geo_reg["features"]]).buffer(0.01)


def telecharger() -> pd.DataFrame:
    parts = []
    for t in TUILES:
        print("tuile", t, "...", flush=True)
        with urllib.request.urlopen(URL.format(t)) as r, gzip.open(r, "rt") as f:
            for ch in pd.read_csv(f, chunksize=2_000_000, usecols=["latitude", "longitude", "area_in_meters", "confidence"]):
                ch = ch[ch.longitude.between(BBOX[0], BBOX[2]) & ch.latitude.between(BBOX[1], BBOX[3])]
                ch = ch[shapely.contains_xy(TOGO, ch.longitude.values, ch.latitude.values)]
                parts.append(ch)
    d = pd.concat(parts, ignore_index=True)
    meta = {"batiments_togo": len(d)}
    d = d[(d["confidence"] >= K.OB_CONFIANCE) & (d["area_in_meters"] >= K.OB_SURFACE_MIN)]
    # extrait filtre, coordonnees en simple precision (environ 0,1 m) : 37 Mo
    d = d.astype({"latitude": "float32", "longitude": "float32", "area_in_meters": "float32", "confidence": "float32"})
    d.to_parquet(CACHE, index=False, compression="zstd")
    json.dump(meta, open(CACHE.with_suffix(".json"), "w"))
    return d


b = pd.read_parquet(CACHE) if CACHE.exists() else telecharger()
n_brut = json.load(open(CACHE.with_suffix(".json")))["batiments_togo"]
b = b[(b["confidence"] >= K.OB_CONFIANCE) & (b["area_in_meters"] >= K.OB_SURFACE_MIN)].reset_index(drop=True)
b[["latitude", "longitude"]] = b[["latitude", "longitude"]].astype("float64")
print(f"batiments au Togo : {n_brut:,} ; retenus : {len(b):,}")

utm = Transformer.from_crs(4326, 32631, always_xy=True)
x, y = utm.transform(b["longitude"].values, b["latitude"].values)

# --- milieu urbain / rural
cx, cy = (x // 1000).astype(int), (y // 1000).astype(int)
x0, y0 = cx.min(), cy.min()
G = np.zeros((cx.max() - x0 + 1, cy.max() - y0 + 1), dtype=np.int32)
np.add.at(G, (cx - x0, cy - y0), 1)
lab, n = ndimage.label(G >= K.URB_DENSITE, structure=np.ones((3, 3)))
taille = ndimage.sum(G, lab, index=np.arange(1, n + 1))
agglo_ok = np.zeros(n + 1, bool)
agglo_ok[1:] = taille >= K.URB_TAILLE
U = agglo_ok[lab]
b["urbain"] = U[cx - x0, cy - y0]

# --- distance au point d'eau potable fonctionnel le plus proche
P = pd.read_parquet(OUT / "points.parquet")
pe = P[P["eau_potable"] & (P["fonctionnel"].astype(str) != "Non") & P["lon"].notna()]
px, py = utm.transform(pe["lon"].values, pe["lat"].values)
dist, _ = cKDTree(np.c_[px, py]).query(np.c_[x, y], k=1)
b["dist"] = dist.astype("float32")
b["couvert"] = b["dist"] <= np.where(b["urbain"], K.RAYON_URBAIN, K.RAYON_RURAL)

# --- canton (contours simplifies du tableau de bord) ; repli : polygone le plus proche
geo_c = json.load(open(OUT / "geo_canton.json", encoding="utf-8"))
polys = [shapely.from_geojson(json.dumps(f["geometry"])) for f in geo_c["features"]]
cids = np.array([f["id"] for f in geo_c["features"]])
tree = shapely.STRtree(polys)
pts = shapely.points(b["longitude"].values, b["latitude"].values)
ip, ig = tree.query(pts, predicate="within")
k = np.full(len(b), -1)
k[ip] = ig
manq = np.where(k < 0)[0]
if len(manq):
    k[manq] = tree.nearest(pts[manq])
b["cid"] = cids[k]
b["pref_key"] = b["cid"].str.split("|").str[0]

cant = pd.read_parquet(OUT / "cantons.parquet")[["cid", "pref_key"]]
b["dans_canton"] = b["cid"].isin(set(cant["cid"]))


CLASSES = [("n_d250", 0, 250), ("n_d500", 250, 500), ("n_d1000", 500, 1000), ("n_d2000", 1000, 2000), ("n_dplus", 2000, np.inf)]
for c, a, z in CLASSES:
    b[c] = (b["dist"] > a) & (b["dist"] <= z) if a else b["dist"] <= z


def agr(d, keys):
    return d.groupby(keys).agg(n_bat=("dist", "size"), n_bat_urb=("urbain", "sum"), n_bat_couv=("couvert", "sum"),
                               dist_sum=("dist", "sum"), **{c: (c, "sum") for c, _, _ in CLASSES}).reset_index()


# fichier par batiment (non versionne) pour le calcul des recommandations
b["x"], b["y"] = x.astype("float32"), y.astype("float32")
b[["x", "y", "urbain", "dist", "couvert", "cid"]].astype({"cid": "category"}).to_parquet(RAW / "batiments_calcules.parquet", index=False)

COLS = ["n_bat", "n_bat_urb", "n_bat_couv", "dist_sum"] + [c for c, _, _ in CLASSES]
bc = agr(b[b["dans_canton"]], ["cid"]).assign(bat_estime=False)
bh = agr(b[~b["dans_canton"]], ["pref_key"]).set_index("pref_key")
# Cantons sans contour (quartiers du Grand Lome surtout) : les batiments de leur prefecture situes hors des
# cantons cartographies leur sont repartis au prorata de la population du recensement (valeurs estimees).
cant_all = pd.read_parquet(OUT / "cantons.parquet")
sans = cant_all[~cant_all["cartographie"] & cant_all["pref_key"].isin(bh.index) & (cant_all["pop_2022"] > 0)].copy()
sans["w"] = sans["pop_2022"] / sans.groupby("pref_key")["pop_2022"].transform("sum")
for c in COLS:
    sans[c] = sans["pref_key"].map(bh[c]) * sans["w"]
bc = pd.concat([bc, sans[["cid"] + COLS].assign(bat_estime=True)], ignore_index=True)

# Cantons du recensement sans contour dont les batiments sont tombes dans le contour d'un canton voisin
# (decoupages differents) : on repere ce contour hote grace a leurs points d'eau, puis ses batiments sont
# partages entre le canton hote et les cantons invites au prorata de la population (valeurs estimees).
reste = cant_all[(cant_all["pop_2022"] > 0) & ~cant_all["cid"].isin(set(bc["cid"]))]
if len(reste):
    pts_c = P[P["lon"].notna()].assign(cid=lambda d: d["pref_key"].astype(str) + "|" + d["canton_key"].astype(str))
    pts_c = pts_c[pts_c["cid"].isin(set(reste["cid"]))]
    pp = shapely.points(pts_c["lon"].values, pts_c["lat"].values)
    i_p, i_g = tree.query(pp, predicate="within")
    hote = (pd.DataFrame({"cid": pts_c["cid"].values[i_p], "hote": cids[i_g]})
            .groupby("cid")["hote"].agg(lambda x: x.mode().iat[0]))
    pop = cant_all.set_index("cid")["pop_2022"]
    bc = bc.set_index("cid")
    for h, invites in hote.groupby(hote).groups.items():
        if h not in bc.index:
            continue
        groupe = [h] + list(invites)
        w = pop.reindex(groupe).fillna(0)
        w = w / w.sum()
        base = bc.loc[h, COLS].astype(float)
        for c in groupe:
            bc.loc[c, COLS] = (base * w[c]).values
            bc.loc[c, "bat_estime"] = True
    bc = bc.reset_index()
    print("cantons partages avec un contour voisin :", len(hote), dict(hote))
    HOTES = {h: [h] + list(inv) for h, inv in hote.groupby(hote).groups.items()}
else:
    HOTES = {}

SANS_PAR_PREF = sans.groupby("pref_key")["cid"].apply(list).to_dict()
# Unites de traitement pour les recommandations : un contour = une unite ; un contour partage (hote + invites)
# ou les contours sans canton d'une prefecture (repartis entre ses cantons sans contour) forment une unite commune.
unite_de, membres = {}, {}
for c in np.unique(b["cid"]):
    pk = c.split("|")[0]
    if c in HOTES:
        unite_de[c] = "G:" + c
        membres["G:" + c] = HOTES[c]
    elif c in set(cant["cid"]):
        unite_de[c] = c
        membres[c] = [c]
    elif pk in SANS_PAR_PREF:
        unite_de[c] = "S:" + pk
        membres["S:" + pk] = SANS_PAR_PREF[pk]
json.dump({"unite_de": unite_de, "membres": membres}, open(OUT / "batiments_unites.json", "w", encoding="utf-8"),
          ensure_ascii=False)
bc.to_parquet(OUT / "batiments_canton.parquet", index=False)
bh[~bh.index.isin(sans["pref_key"])].reset_index().to_parquet(OUT / "batiments_hors.parquet", index=False)

# grille de 1 km pour la carte : batiments et batiments non couverts par cellule
lon_c, lat_c = Transformer.from_crs(32631, 4326, always_xy=True).transform((cx + 0.5) * 1000, (cy + 0.5) * 1000)
grille = (pd.DataFrame({"lon": np.round(lon_c, 4), "lat": np.round(lat_c, 4), "couvert": b["couvert"].values,
                        "urbain": b["urbain"].values})
          .groupby(["lon", "lat"]).agg(n_bat=("couvert", "size"), n_non_couv=("couvert", lambda s: int((~s).sum())),
                                       urbain=("urbain", "max")).reset_index())
grille.to_parquet(OUT / "batiments_grille.parquet", index=False)

meta = {
    "source": "Google Open Buildings v3 (Google Research, 2023), version points",
    "url": "https://sites.research.google/open-buildings/",
    "licence": "CC BY 4.0 et ODbL v1.0",
    "batiments_togo": int(n_brut), "batiments_retenus": int(len(b)),
    "confiance_min": K.OB_CONFIANCE, "surface_min_m2": K.OB_SURFACE_MIN,
    "rayon_urbain_m": K.RAYON_URBAIN, "rayon_rural_m": K.RAYON_RURAL,
    "urb_densite": K.URB_DENSITE, "urb_taille": K.URB_TAILLE,
    "agglomerations": int(agglo_ok.sum()), "part_urbaine": float(b["urbain"].mean()),
    "taux_couverture": float(b["couvert"].mean()), "distance_moyenne_m": float(b["dist"].mean()),
    "distance_mediane_m": float(np.median(b["dist"])),
    "hors_canton": int((~b["dans_canton"]).sum()), "cantons_estimes": int(bc["bat_estime"].sum()),
    "points_eau_fonctionnels": int(len(pe)),
}
json.dump(meta, open(OUT / "batiments_meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(meta, ensure_ascii=False, indent=1))
