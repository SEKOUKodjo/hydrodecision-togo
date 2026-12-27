"""
Parametres de l'application : identite, palette, normes, couts unitaires.
Toutes les valeurs ajustables sont regroupees ici.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Identite (bandeau fige)
# ---------------------------------------------------------------------------
import os

APP_NAME = "HydroDecision Togo"
FOND_DEFAUT = os.environ.get("HYDRO_FOND", "clair")  # clair | sombre | sat | osm | aucun
MINISTERE = {
    "fr": "Ministère de l'Environnement, des Ressources forestières, de la Protection côtière et du Changement climatique",
    "en": "Ministry of Environment, Forest Resources, Coastal Protection and Climate Change",
}
MINISTERE_SIGLE = ""  # sigle officiel a renseigner ; vide = non affiche

# ---------------------------------------------------------------------------
# Normes (capacite = habitants desservis par ouvrage)
#   Norme nationale : 1 Equivalent Point d'Eau (EPE) = 250 habitants.
#   PMH = 1 EPE ; une borne-fontaine / un robinet de PEA = 2 EPE (500 hab.).
#   Sphere : 250 pers./robinet, 500 pers./pompe manuelle, <= 500 m.
# ---------------------------------------------------------------------------
EPE_HAB = 250
CAPACITE_DEFAUT = {"PMH": 250, "BF": 500, "PEA": 500, "CHATEAU": 500, "COSO": 500}
CAP_MIN, CAP_MAX = 250, 500
# Taux d'accroissement annuel moyen 2010-2022 : 2,3 % (INSEED, RGPH-5, Resultats definitifs,
# depliant du 2 avril 2023). Controle : (8 095 498 / 6 191 155) ^ (1/12) - 1 = 2,26 %.
TAUX_CROISSANCE = 0.023
ANNEE_RECENSEMENT = 2022
MOIS_RECENSEMENT = 11     # RGPH-5 : novembre 2022
TAUX_PANNE_DEFAUT = 25   # % de PMH hors service (Foster et al., 2019 : ~1 sur 4 en Afrique subsaharienne)
PARITE_EUR = 655.957

GRAND_LOME = {"GOLFE", "AGOE NYIVE"}

# ---------------------------------------------------------------------------
# Acces a l'eau par batiment (donnee externe : Google Open Buildings v3)
#   Source : Google Research, Open Buildings v3 (2023), https://sites.research.google/open-buildings/
#   Licence : CC BY 4.0 et ODbL v1.0. Batiments detectes sur images satellite (centre, surface, confiance).
# ---------------------------------------------------------------------------
OB_CONFIANCE = 0.70      # confiance minimale (environ 85 % de detections justes au Togo)
OB_SURFACE_MIN = 20      # m2 : ecarte cuisines, latrines et greniers
RAYON_URBAIN = 500       # m : distance maximale a un point d'eau fonctionnel en ville
RAYON_RURAL = 1000       # m : idem en zone rurale
URB_DENSITE = 300        # batiments par km2 pour qu'une cellule de 1 km2 soit dense
URB_TAILLE = 3000        # batiments minimum d'une agglomeration de cellules denses contigues

# Recommandations figees (prep_recommandations.py)
RECO_BUDGETS = [10e9, 30e9, 50e9]   # FCFA ; None = besoin total
RECO_HORIZONS = [2028, 2030]
RECO_ANNEE_DEPART = 2026            # annee de reference des recommandations
OB_ANNEE_IMAGES = 2023.4            # date moyenne des images Open Buildings v3 (mai 2023)
# batiments servis par un nouvel ouvrage : norme de 250 habitants (PMH) ou 500 (forage solaire) convertie avec
# la moyenne nationale de 3,3 habitants par batiment (8,9 M d'habitants estimes / 2,7 M de batiments)
CAP_BAT = {"PMH": 75, "PV": 150}
SEUIL_PV = 100                      # zone de 100 batiments non couverts ou plus : forage solaire, sinon PMH
SEUIL_ISOLE = 10                    # moins de 10 batiments non couverts dans la zone : habitat isole

# ---------------------------------------------------------------------------
# Couts unitaires (FCFA) - "mesure" = issu des contrats reels du projet COSO
# ---------------------------------------------------------------------------
COUTS = {
    # cle: (FCFA, fourchette, statut, source_fr, source_en)
    "PV": (16_600_000, "4,5 – 24,4 M", "mesure",
           "Médiane de 215 contrats de travaux du projet COSO (Banque mondiale, 2023-2025)",
           "Median of 215 COSO works contracts (World Bank, 2023-2025)"),
    "PV_REHAB": (14_500_000, "13,9 – 14,5 M", "mesure",
                 "Médiane des contrats COSO de réhabilitation forage + château d'eau",
                 "Median of COSO borehole + water tower rehabilitation contracts"),
    "PMH": (10_000_000, "8 – 14 M", "hypothese",
            "Hypothèse à valider (prix moyen régional d'un forage équipé de PMH)",
            "Assumption to validate (regional average for a handpump borehole)"),
    "PMH_REHAB": (2_000_000, "1,5 – 3 M", "hypothese",
                  "Hypothèse à valider (remplacement pompe, colonne, margelle)",
                  "Assumption to validate (pump, rising main and apron replacement)"),
    "PEA": (45_000_000, "35 – 60 M", "hypothese",
            "Hypothèse à valider (mini-AEP solaire : forage, réservoir, 2 robinets ou plus)",
            "Assumption to validate (solar mini water system: borehole, tank, 2+ taps)"),
    "PEA_REHAB": (10_000_000, "6 – 14 M", "hypothese",
                  "Hypothèse à valider (pompe solaire et/ou réservoir manquant)",
                  "Assumption to validate (missing solar pump and/or tank)"),
    "BF": (2_500_000, "2 – 5 M", "hypothese",
           "Hypothèse à valider (extension de réseau TdE + borne-fontaine)",
           "Assumption to validate (TdE network extension + standpipe)"),
    "PROTECT": (1_500_000, "1 – 2,5 M", "hypothese",
                "Hypothèse à valider (surélévation tête de forage, dalle, drainage)",
                "Assumption to validate (raised wellhead, apron, drainage)"),
    "ENTRETIEN": (250_000, "250 – 393 k", "mesure",
                  "Fonds d'entretien annuel prévu par ouvrage (projet COSO)",
                  "Annual maintenance fund per facility (COSO project)"),
}

# ---------------------------------------------------------------------------
# Palette
#   Interface : tons eau. Graphiques : ordre categoriel valide (skill dataviz),
#   palette de statut reservee aux classes (risque, priorite, etat).
# ---------------------------------------------------------------------------
UI = {
    "primary": "#0B6E99", "primary_dark": "#08506F", "accent": "#18A0C4", "teal": "#14857A",
}
CAT = {"light": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
       "dark": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]}
STATUS = {"good": "#0aac23", "warning": "#fbb315", "serious": "#f18a59", "critical": "#dc3c3d"}
NEUTRAL = {"light": "#c2c2c2", "dark": "#474747"}
SEQ_BLUE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
DIVERGE = {"light": ["#dc3c3d", "#f18a59", "#efefef", "#6aabf1", "#1757ac"],
           "dark": ["#dc3c3d", "#f18a59", "#383838", "#519ced", "#84b9f3"]}
INK = {"light": {"text": "#191919", "muted": "#666666", "grid": "#e7e7e7", "axis": "#c2c2c2"},
       "dark": {"text": "#efefef", "muted": "#9c9c9c", "grid": "#303030", "axis": "#474747"}}

# Groupes de couleur pour la carte (<= 3 couleurs simultanees : regle "all-pairs")
TYPE_GROUPE = {"PMH": 0, "BF": 1, "CHATEAU": 1, "PEA": 2, "COSO": 2}
# Couleur fixe par type (graphiques en barres : paires adjacentes)
TYPE_ORDRE = ["PMH", "BF", "PEA", "CHATEAU", "COSO", "DIGUE", "BARRAGE", "AGENCE"]
RISQUE_COULEUR = {"Faible": "#9dc8f7", "Modéré": "#fbb315", "Élevé": "#f18a59", "Très élevé": "#dc3c3d",
                  "Non localisé": "#c2c2c2"}
PRIORITE_COULEUR = {"Critique": "#dc3c3d", "Élevée": "#f18a59", "Modérée": "#fbb315", "Faible": "#0aac23"}
