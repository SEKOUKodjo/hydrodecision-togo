"""
Contenu des fenetres « Details » de chaque onglet (FR / EN).
Les constats sont calcules a partir des donnees au moment de l'ouverture.
"""
from __future__ import annotations

import numpy as np

import config as K
import data as D
from i18n import date_label


def f0(v):
    return f"{v:,.0f}".replace(",", " ")


def f1(v):
    return f"{v:,.1f}".replace(",", " ").replace(".", ",")


def section(title, body):
    return f"<h5 class='dt-h'>{title}</h5>{body}"


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def stats(fact=None):
    nat = D.national(fact=fact)
    reg = D.aggregate("region", fact=fact)
    pref = D.aggregate("prefecture", fact=fact)
    pts = D.POINTS
    pea = pts[pts["code"] == "PEA"]
    prio = D.priority(D.DEFAULT_WEIGHTS, fact=fact)
    eau = pts[pts["eau_potable"]]
    return {
        "nat": nat, "reg": reg, "pref": pref,
        "n_pts": len(pts), "n_eau": int(eau.shape[0]),
        "pea_ko": int((pea["fonctionnel"] == "Non").sum()), "pea_n": len(pea),
        "coso_n": len(D.COSO), "coso_ok": int(D.COSO["avancement"].isin(["Réception définitive", "Réception provisoire", "Achevé", "Réception technique"]).sum()),
        "coso_noplan": float((~D.COSO["plan_maintenance"]).mean() * 100),
        "exp": int(eau["expose"].sum()), "exp_pct": float(eau["expose"].mean() * 100),
        "worst_reg": reg.sort_values("taux_couv").iloc[0],
        "best_reg": reg.sort_values("taux_couv").iloc[-1],
        "worst_pref": pref[~pref["pref_key"].isin(K.GRAND_LOME)].sort_values("taux_couv").head(3),
        "prio": prio, "crit": prio[prio["classe"] == "Critique"],
        "exp_reg": eau[eau["expose"]].groupby("region").size().sort_values(ascending=False),
    }


def build(page: str, lang: str, ym: tuple[int, int] | None = None) -> str:
    ym = ym or D.mois_courant()
    s = stats(D.facteur(*ym))
    dl = date_label(*ym, lang)
    fr = lang == "fr"
    nat = s["nat"]
    log = D.META["log"]

    if page == "accueil":
        bm = D.BAT_META
        if fr:
            return (section("Contexte et objectifs", "<p>Ce tableau de bord dresse un diagnostic de l'accès à l'eau potable au Togo "
                    "à partir des données ouvertes sur les infrastructures hydrauliques, le risque d'inondation et le projet COSO, "
                    "complétées par les <b>bâtiments détectés sur images satellite</b>. Il vise à <b>prioriser les futurs aménagements</b> "
                    "et l'<b>entretien du parc</b>.</p>")
                    + section("Portée", f"<p>{f0(s['n_pts'])} ouvrages consolidés et dédoublonnés, dont <b>{f0(s['n_eau'])} points d'eau potable</b> "
                              f"(pompes manuelles, bornes-fontaines, postes d'eau autonomes, châteaux d'eau, forages COSO), et "
                              f"<b>{f0(nat['n_bat'])} bâtiments</b>, sur 5 régions, 39 préfectures et près de 600 cantons et quartiers.</p>")
                    + section("Mesure de l'accès : les bâtiments", ul([
                        "<b>Principe :</b> on ne rapporte plus les ouvrages au nombre d'habitants mais aux <b>bâtiments</b>. Autour de chaque "
                        "point d'eau fonctionnel, on trace une zone ; un bâtiment situé dans cette zone est <b>couvert</b>.",
                        f"<b>Rayon :</b> {K.RAYON_URBAIN} m en ville, {f0(K.RAYON_RURAL)} m en zone rurale (distance à vol d'oiseau au point d'eau "
                        "fonctionnel le plus proche).",
                        f"<b>Ville ou zone rurale :</b> une cellule de 1 km² est dense si elle compte au moins {K.URB_DENSITE} bâtiments ; "
                        f"les cellules denses contiguës forment une agglomération, urbaine si elle totalise au moins {f0(K.URB_TAILLE)} bâtiments "
                        f"({bm['agglomerations']} agglomérations, {f1(bm['part_urbaine'] * 100)} % des bâtiments).",
                        "<b>Taux de couverture</b> = bâtiments couverts ÷ bâtiments recensés.",
                        "<b>Point d'eau fonctionnel :</b> point d'eau potable, hors PEA incomplets ou non équipés.",
                        f"<b>Source externe :</b> {bm['source']} ({bm['url']}), licence {bm['licence']}. Bâtiments retenus : "
                        f"confiance d'au moins 0,70 et surface d'au moins {K.OB_SURFACE_MIN} m² "
                        f"({f0(bm['batiments_retenus'])} sur {f0(bm['batiments_togo'])}).",
                        "<b>Pourquoi les bâtiments :</b> la population se déplace et n'est connue qu'au recensement ; les bâtiments montrent où "
                        "l'on vit aujourd'hui et permettent de mesurer la distance réelle au point d'eau.",
                        f"<b>Population, pour information :</b> estimation pour {dl} à partir du RGPH-5 (novembre 2022) et d'une croissance de "
                        f"{K.TAUX_CROISSANCE*100:.1f}".replace(".", ",") + " %/an (INSEED). Elle est affichée à titre indicatif et "
                        "n'entre plus dans le calcul de l'accès ni des priorités."]))
                    + section("Principaux constats", ul([
                        f"<b>Couverture nationale :</b> {f1(nat['taux_couv'])} % des bâtiments ; <b>{f0(nat['bat_non_couv'])} bâtiments</b> "
                        f"n'ont pas de point d'eau à distance. Distance moyenne : {f0(nat['dist_moy'])} m.",
                        f"<b>Disparités :</b> {s['worst_reg']['nom']} présente la couverture la plus faible ({f1(s['worst_reg']['taux_couv'])} %), "
                        f"{s['best_reg']['nom']} la plus élevée ({f1(s['best_reg']['taux_couv'])} %).",
                        f"<b>Fonctionnalité :</b> {f0(s['pea_ko'])} PEA sur {f0(s['pea_n'])} sont incomplets ou non équipés.",
                        f"<b>Pollution par les crues :</b> {f0(s['exp'])} points d'eau ({f1(s['exp_pct'])} %) se trouvent en zone de risque d'inondation élevé ou très élevé."]))
                    + section("Lecture des graphiques", "<p>Un clic sur une barre, une part d'anneau ou un territoire de la carte "
                              "affiche un court commentaire chiffré. Un clic sur la légende masque une modalité.</p>")
                    + section("À retenir", "<p>Un bâtiment n'est pas toujours un logement (écoles, commerces, entrepôts sont aussi détectés). "
                              "Les branchements privés de la TdE ne figurent pas dans les données : la couverture du Grand Lomé est sous-estimée. "
                              "Dans les quartiers sans contour (Grand Lomé surtout), les bâtiments sont répartis au prorata de la population : "
                              "ces valeurs sont estimées.</p>"))
        return (section("Context and objectives", "<p>This dashboard assesses drinking water access in Togo using open data on water "
                "infrastructure, flood risk and the COSO project, complemented by <b>buildings detected on satellite imagery</b>. It aims to "
                "<b>prioritise future investments</b> and <b>asset maintenance</b>.</p>")
                + section("Scope", f"<p>{f0(s['n_pts'])} consolidated and de-duplicated facilities, including <b>{f0(s['n_eau'])} drinking water points</b> "
                          f"(handpumps, standpipes, stand-alone posts, water towers, COSO boreholes), and <b>{f0(nat['n_bat'])} buildings</b>, "
                          "in 5 regions, 39 prefectures and about 600 cantons and districts.</p>")
                + section("Measuring access: buildings", ul([
                    "<b>Principle:</b> facilities are no longer compared with population but with <b>buildings</b>. A zone is drawn around "
                    "each functional water point; a building inside it is <b>covered</b>.",
                    f"<b>Radius:</b> {K.RAYON_URBAIN} m in towns, {f0(K.RAYON_RURAL)} m in rural areas (straight-line distance to the nearest "
                    "functional water point).",
                    f"<b>Urban or rural:</b> a 1 km² cell is dense with at least {K.URB_DENSITE} buildings; contiguous dense cells form a "
                    f"settlement, urban when it totals at least {f0(K.URB_TAILLE)} buildings ({bm['agglomerations']} settlements, "
                    f"{bm['part_urbaine'] * 100:.1f}% of buildings).",
                    "<b>Coverage rate</b> = covered buildings ÷ mapped buildings.",
                    "<b>Functional water point:</b> drinking water point, excluding incomplete or unequipped stand-alone posts.",
                    f"<b>External source:</b> {bm['source']} ({bm['url']}), licence {bm['licence']}. Buildings kept: confidence of at least "
                    f"0.70 and area of at least {K.OB_SURFACE_MIN} m² ({f0(bm['batiments_retenus'])} of {f0(bm['batiments_togo'])}).",
                    "<b>Why buildings:</b> people move and are only counted at the census; buildings show where people live today and "
                    "allow the actual distance to a water point to be measured.",
                    f"<b>Population, for information:</b> estimate for {dl} from the RGPH-5 census (November 2022) and "
                    f"{K.TAUX_CROISSANCE*100:.1f}%/yr growth (INSEED). It is shown for reference only and no longer enters the access or "
                    "priority calculations."]))
                + section("Key findings", ul([
                    f"<b>National coverage:</b> {nat['taux_couv']:.1f}% of buildings; <b>{f0(nat['bat_non_couv'])} buildings</b> have no water "
                    f"point within reach. Mean distance: {f0(nat['dist_moy'])} m.",
                    f"<b>Disparities:</b> {s['worst_reg']['nom']} has the lowest coverage ({s['worst_reg']['taux_couv']:.1f}%), "
                    f"{s['best_reg']['nom']} the highest ({s['best_reg']['taux_couv']:.1f}%).",
                    f"<b>Functionality:</b> {f0(s['pea_ko'])} of {f0(s['pea_n'])} stand-alone posts are incomplete or not equipped.",
                    f"<b>Flood pollution:</b> {f0(s['exp'])} water points ({s['exp_pct']:.1f}%) lie in high or very high flood risk zones."]))
                + section("Reading the charts", "<p>Clicking a bar, a donut slice or a map area shows a short comment with "
                          "figures. Clicking the legend hides a category.</p>")
                + section("Keep in mind", "<p>A building is not always a dwelling (schools, shops and warehouses are also detected). Private "
                          "TdE connections are not in the data: Greater Lomé coverage is underestimated. In districts without boundaries "
                          "(mainly Greater Lomé), buildings are allocated pro rata to population: these values are estimates.</p>"))

    if page == "parc":
        steps = [f"{e['detail']}" + (f" : <b>{f0(e['n'])}</b>" if e["n"] is not None else "") for e in log
                 if e["etape"] in ("Doublons", "Modalités", "Fichiers redondants", "Coordonnées", "Valeurs aberrantes")
                 and e["n"] != 0]
        if fr:
            return (section("Objectifs 1 et 2", "<p>Cartographier la répartition spatiale et l'état des points d'eau, et analyser leur "
                            "fonctionnalité (pannes, abandons) par région.</p>")
                    + section("Données et traitement", "<p>Inventaires geodata.gouv.tg (PMH, bornes-fontaines, PEA, châteaux d'eau, digues, "
                              "barrages, agences TdE) et projet COSO. Traitements appliqués :</p>" + ul(steps))
                    + section("Mesure de la fonctionnalité", ul([
                        "<b>Limite majeure :</b> les inventaires PMH et bornes-fontaines <b>ne contiennent aucun statut de panne ou d'abandon</b>.",
                        "<b>PEA :</b> l'état d'équipement sert d'indicateur ; un PEA sans pompe ou sans réservoir est <b>à remettre en état</b>. "
                        "Part à remettre en état = PEA à remettre en état ÷ PEA dont l'état est renseigné ou non, par territoire.",
                        "<b>Agences TdE :</b> statut « en service », « inachevé » ou « en construction ».",
                        "<b>COSO :</b> avancement des travaux et existence d'un plan de maintenance.",
                        f"<b>PMH :</b> les inventaires ne donnent <b>aucun état</b> ; la part à remettre en état affichée porte donc <b>uniquement sur les PEA</b>. "
                        f"Pour les PMH, un taux de panne hypothétique (par défaut {K.TAUX_PANNE_DEFAUT} %, revue Foster et al. 2019) est appliqué dans les recommandations."]))
                    + section("Principaux constats", ul([
                        f"{f0(s['pea_ko'])} PEA sur {f0(s['pea_n'])} ({f1(s['pea_ko']/s['pea_n']*100)} %) sont incomplets ou non équipés.",
                        f"{s['coso_ok']} forages COSO sur {s['coso_n']} sont achevés ou réceptionnés, mais <b>{f1(s['coso_noplan'])} % n'ont pas de plan de maintenance</b>.",
                        "Les pompes manuelles constituent l'essentiel du parc rural : leur entretien conditionne la desserte."])))
        return (section("Objectives 1 and 2", "<p>Map the spatial distribution and condition of water points, and analyse their "
                        "functionality (breakdowns, abandonment) by region.</p>")
                + section("Data and processing", "<p>geodata.gouv.tg inventories (handpumps, standpipes, stand-alone posts, water towers, dykes, "
                          "dams, TdE offices) and the COSO project. Processing steps (labels in French):</p>" + ul(steps))
                + section("Measuring functionality", ul([
                    "<b>Major limitation:</b> handpump and standpipe inventories <b>contain no breakdown or abandonment status</b>.",
                    "<b>Stand-alone posts:</b> equipment status is used as a proxy; a post without pump or tank is <b>to be restored</b>. "
                    "Share to restore = posts to restore ÷ all posts, by area.",
                    "<b>TdE offices:</b> status in service, unfinished or under construction.",
                    "<b>COSO:</b> works progress and existence of a maintenance plan.",
                    f"<b>Handpumps:</b> the inventories record <b>no status</b>, so the share to restore shown covers <b>stand-alone posts only</b>. "
                    f"For handpumps, an assumed breakdown rate (default {K.TAUX_PANNE_DEFAUT}%, Foster et al. 2019 review) is applied in the recommendations."]))
                + section("Key findings", ul([
                    f"{f0(s['pea_ko'])} of {f0(s['pea_n'])} stand-alone posts ({s['pea_ko']/s['pea_n']*100:.1f}%) are incomplete or not equipped.",
                    f"{s['coso_ok']} of {s['coso_n']} COSO boreholes are completed or handed over, but <b>{s['coso_noplan']:.1f}% have no maintenance plan</b>.",
                    "Handpumps make up most of the rural asset base: their maintenance drives coverage."])))

    if page == "pression":
        wp = s["worst_pref"]
        lst = ", ".join(f"{r.nom} ({r.taux_couv:.0f} %)" for r in wp.itertuples())
        if fr:
            return (section("Objectif 3", "<p>Mettre en regard les lieux de vie (bâtiments) et les points d'eau existants, de la région au canton.</p>")
                    + section("Méthodologie", ul([
                        f"<b>Bâtiment couvert</b> : point d'eau potable fonctionnel à {K.RAYON_URBAIN} m au plus en ville, {f0(K.RAYON_RURAL)} m en zone rurale.",
                        "<b>Taux de couverture</b> = bâtiments couverts ÷ bâtiments recensés.",
                        "<b>Distance moyenne</b> = moyenne, sur les bâtiments, de la distance au point d'eau fonctionnel le plus proche (à vol d'oiseau).",
                        "<b>Bâtiments par point d'eau</b> = bâtiments ÷ points d'eau potable fonctionnels : la charge de chaque ouvrage.",
                        "<b>Agrégation</b> : les comptes de bâtiments sont additionnés du canton à la commune, à la préfecture et à la région ; "
                        "les taux sont recalculés à chaque niveau (pas de moyenne de taux).",
                        "Source des bâtiments : Google Open Buildings v3 (2023), licence CC BY 4.0 / ODbL."]))
                    + section("Principaux constats", ul([
                        f"Au niveau national, <b>{f1(nat['taux_couv'])} % des bâtiments</b> sont couverts, à {f0(nat['dist_moy'])} m en moyenne "
                        f"d'un point d'eau ; on compte {f0(nat['bat_par_point'])} bâtiments par point d'eau fonctionnel.",
                        f"Préfectures les moins couvertes (hors Grand Lomé) : {lst}.",
                        "Le Grand Lomé apparaît peu couvert car les branchements privés TdE ne figurent pas dans les données : "
                        "son taux est à interpréter avec prudence."])))
        return (section("Objective 3", "<p>Compare where people live (buildings) with existing water points, from region to canton.</p>")
                + section("Methodology", ul([
                    f"<b>Covered building</b>: functional drinking water point within {K.RAYON_URBAIN} m in towns, {f0(K.RAYON_RURAL)} m in rural areas.",
                    "<b>Coverage rate</b> = covered buildings ÷ mapped buildings.",
                    "<b>Mean distance</b> = average over buildings of the straight-line distance to the nearest functional water point.",
                    "<b>Buildings per water point</b> = buildings ÷ functional drinking water points: the load on each facility.",
                    "<b>Aggregation</b>: building counts are summed from canton to commune, prefecture and region; rates are recomputed "
                    "at each level (no averaging of rates).",
                    "Building source: Google Open Buildings v3 (2023), CC BY 4.0 / ODbL licence."]))
                + section("Key findings", ul([
                    f"Nationally, <b>{nat['taux_couv']:.1f}% of buildings</b> are covered, {f0(nat['dist_moy'])} m from a water point on average; "
                    f"there are {f0(nat['bat_par_point'])} buildings per functional water point.",
                    f"Least covered prefectures (excluding Greater Lomé): {lst}.",
                    "Greater Lomé looks poorly covered because private TdE connections are not in the data: interpret with caution."])))

    if page == "inondation":
        top = ", ".join(f"{k} ({f0(v)})" for k, v in s["exp_reg"].head(3).items())
        if fr:
            return (section("Objectif 4", "<p>Croiser le risque d'inondation avec la localisation des ouvrages. L'inondation est traitée comme un "
                                    "<b>facteur de pollution des sources d'eau</b> : lors d'une crue, l'eau de surface chargée de déchets et de matières fécales "
                                    "peut entrer dans les puits et forages et rendre l'eau impropre à la consommation.</p>")
                    + section("Données et méthode", ul([
                        "<b>Indice de risque d'inondation (FRI)</b> sur une grille de 1 km × 1 km couvrant le Togo (57 738 cellules).",
                        "Chaque ouvrage reçoit la valeur de la cellule qui le contient.",
                        "<b>Classes définies par seuils naturels</b> (la distribution est bimodale, avec un groupe distinct au-delà de 0,06) : "
                        "faible < 0,015 ≤ modéré < 0,025 ≤ élevé < 0,06 ≤ très élevé.",
                        "Un ouvrage est dit <b>exposé à la pollution</b> s'il se trouve en classe élevée ou très élevée."]))
                    + section("Principaux constats", ul([
                        f"<b>{f0(s['exp'])} points d'eau</b> ({f1(s['exp_pct'])} %) sont exposés à la pollution par les crues.",
                        f"Régions les plus concernées : {top}.",
                        "Les zones à risque très élevé coïncident avec les fonds de vallée (Oti, Mono, Zio) et les grandes agglomérations."]))
                    + section("Recommandation", "<p>Pour les ouvrages exposés : surélever les têtes de forage, construire des dalles anti-bourbier "
                              "et des drainages, et surveiller la qualité de l'eau après chaque crue. Éviter d'implanter de nouveaux forages dans les cellules à risque très élevé.</p>"))
        return (section("Objective 4", "<p>Overlay flood risk with the location of water facilities. Flooding is treated as a "
                                "<b>source of water pollution</b>: during a flood, surface water carrying waste and faecal matter can enter "
                                "wells and boreholes and make the water unsafe to drink.</p>")
                + section("Data and method", ul([
                    "<b>Flood Risk Index (FRI)</b> on a 1 km × 1 km grid covering Togo (57,738 cells).",
                    "Each facility takes the value of the cell that contains it.",
                    "<b>Classes based on natural breaks</b> (bimodal distribution with a distinct group above 0.06): "
                    "low < 0.015 ≤ moderate < 0.025 ≤ high < 0.06 ≤ very high.",
                    "A facility is <b>exposed to pollution</b> when it lies in the high or very high class."]))
                + section("Key findings", ul([
                    f"<b>{f0(s['exp'])} water points</b> ({s['exp_pct']:.1f}%) are exposed to flood pollution.",
                    f"Most affected regions: {top}.",
                    "Very high risk zones coincide with valley floors (Oti, Mono, Zio) and major towns."]))
                + section("Recommendation", "<p>For exposed facilities: raise wellheads, build aprons and drainage, and monitor water quality "
                          "after each flood. Avoid siting new boreholes in very high risk cells.</p>"))

    if page == "priorites":
        crit = s["crit"]
        cr = crit.groupby("region").size().sort_values(ascending=False)
        rtxt = ", ".join(f"{k} ({v})" for k, v in cr.items())
        t5 = ", ".join(f"{r.canton} ({r.prefecture})" for r in crit.head(5).itertuples())
        w = D.DEFAULT_WEIGHTS
        if fr:
            return (section("Objectif", "<p>Identifier les régions et cantons où intervenir en premier, en combinant plusieurs dimensions du besoin.</p>")
                    + section("Score de priorité (0 à 100)", ul([
                        f"<b>Déficit de couverture des bâtiments ({w['deficit']} %)</b> : 1 − part des bâtiments couverts.",
                        f"<b>Bâtiments non couverts ({w['pop']} %)</b> : rang centile du nombre de bâtiments sans point d'eau à distance.",
                        f"<b>Exposition au risque de pollution ({w['risque']} %)</b> : part des points d'eau exposés à la pollution par les crues, ou part du territoire en zone inondable.",
                        f"<b>Ouvrages non fonctionnels ({w['fonct']} %)</b> : part des PEA incomplets ou non équipés.",
                        f"<b>Absence d'ouvrage motorisé ({w['durable']} %)</b> : canton desservi uniquement par des pompes manuelles.",
                        "Classes : critique ≥ 60, élevée ≥ 45, modérée ≥ 30, faible < 30.",
                        "<b>Réglage des poids :</b> en <b>ajustement automatique</b>, quand on fixe un poids, les quatre autres se "
                        "recalculent en gardant leurs proportions pour que le total reste à 100 % (ex. : déficit à 50 % → 50 / 21 / 13 / 8 / 8). "
                        "En <b>réglage libre</b>, chaque curseur se règle indépendamment, mais le total ne peut pas dépasser 100 % : un curseur "
                        "s'arrête à la valeur restante. Si le total est inférieur à 100 %, le calcul utilise les poids effectifs affichés. "
                        "« Ramener à 100 % » et « Poids par défaut » remettent les curseurs en ordre.",
                        "Le Grand Lomé est exclu par défaut, car il est desservi surtout par les branchements TdE, absents des données."]))
                    + section("Principaux constats (poids par défaut)", ul([
                        f"<b>{len(crit)} cantons en priorité critique</b>, avec {f0(crit['bat_non_couv'].sum())} bâtiments non couverts.",
                        f"Répartition des cantons critiques : {rtxt}.",
                        f"Cinq premiers cantons : {t5}."])))
        return (section("Objective", "<p>Identify the regions and cantons to address first by combining several dimensions of need.</p>")
                + section("Priority score (0 to 100)", ul([
                    f"<b>Building coverage gap ({w['deficit']}%)</b>: 1 − share of covered buildings.",
                    f"<b>Uncovered buildings ({w['pop']}%)</b>: percentile rank of the number of buildings without a water point within reach.",
                    f"<b>Exposure to pollution risk ({w['risque']}%)</b>: share of water points exposed to flood pollution, or share of the area in flood zones.",
                    f"<b>Non-functional facilities ({w['fonct']}%)</b>: share of incomplete or unequipped stand-alone posts.",
                    f"<b>No motorised facility ({w['durable']}%)</b>: canton served by handpumps only.",
                    "Classes: critical ≥ 60, high ≥ 45, moderate ≥ 30, low < 30.",
                    "<b>Setting weights:</b> in <b>automatic balancing</b>, when one weight is set the other four are recalculated, "
                    "keeping their proportions, so the total stays at 100% (e.g. coverage gap at 50% → 50 / 21 / 13 / 8 / 8). "
                    "In <b>free setting</b>, each slider is set independently, but the total cannot exceed 100%: a slider stops at the "
                    "remaining value. If the total is below 100%, the calculation uses the effective weights shown. "
                    "“Scale to 100%” and “Default weights” tidy the sliders.",
                    "Greater Lomé is excluded by default, as it is mainly served by TdE connections that are missing from the data."]))
                + section("Key findings (default weights)", ul([
                    f"<b>{len(crit)} cantons in critical priority</b>, with {f0(crit['bat_non_couv'].sum())} uncovered buildings.",
                    f"Critical cantons by region: {rtxt}.",
                    f"Top five cantons: {t5}."])))

    # recommandations (figees)
    cr = D.META["cost_ref"]
    sc = D.RECO["scenarios"]
    hz = K.RECO_HORIZONS[-1]
    tot = sc[f"{hz}_total"]
    if fr:
        return (section("Objectif 5", "<p>Proposer des recommandations ciblées pour la <b>maintenance</b> et la <b>création de nouveaux "
                        "points d'eau</b>, chiffrées et ordonnées par priorité. Les résultats sont <b>calculés à l'avance</b> pour trois budgets "
                        "(10, 30 et 50 milliards FCFA) et le besoin total, aux échéances 2028 et 2030.</p>")
                + section("Méthode", ul([
                    "<b>Ordre :</b> cantons traités selon le score de priorité (poids par défaut, Grand Lomé exclu). Des cantons qui partagent "
                    "un même contour sur la carte sont traités ensemble.",
                    "<b>1. Réparer :</b> les PEA à remettre en état (pompe et/ou réservoir manquant) ; les bâtiments situés dans leur rayon deviennent couverts.",
                    f"<b>2. Construire :</b> les bâtiments encore non couverts sont regroupés en zones carrées inscrites dans le rayon d'accès "
                    f"({K.RAYON_URBAIN} m en ville, {f0(K.RAYON_RURAL)} m en zone rurale) ; forages solaires en ville ou à partir de "
                    f"{K.SEUIL_PV} bâtiments, sinon pompes manuelles ({K.CAP_BAT['PV']} ou {K.CAP_BAT['PMH']} bâtiments par ouvrage).",
                    "<b>3. Protéger :</b> les points d'eau exposés à la pollution par les crues.",
                    "<b>4. Entretenir :</b> un fonds d'entretien annuel par nouvel ouvrage jusqu'à l'échéance.",
                    "<b>Budget :</b> un canton est financé en entier ou pas du tout ; un canton trop cher pour le reliquat est sauté.",
                    "<b>Croissance :</b> le nombre de bâtiments augmente de 2,3 % par an jusqu'à l'échéance."]))
                + section("Principaux constats", ul([
                    f"<b>Besoin total d'ici {hz} :</b> {f1(tot['cout'] / 1e9)} milliards FCFA pour passer de {f1(tot['couv_avant'])} % à "
                    f"{f1(tot['couv_apres'])} % de bâtiments couverts (hors Grand Lomé ; le reste est de l'habitat isolé).",
                    f"Avec 30 milliards FCFA d'ici {hz} : {f1(sc[f'{hz}_30']['couv_apres'])} % de bâtiments couverts, {sc[f'{hz}_30']['n_cantons']} cantons traités."]))
                + section("Sources des coûts", ul([
                    f"<b>Mesurés :</b> contrats réels du projet COSO ({cr['coso_n']} contrats ; médiane construction {f1(cr['coso_construction_median']/1e6)} M FCFA, "
                    f"fonds d'entretien {f0(cr['coso_entretien'])} FCFA par an).",
                    "<b>Hypothèses :</b> PMH, réparation de PEA et protection. Aucun bordereau de prix officiel n'est publié en données ouvertes ; "
                    "ces valeurs doivent être validées avec la DGEA/DHAB ou les bordereaux des projets (PASSCO, PNDE)."])))
    return (section("Objective 5", "<p>Propose targeted, costed and prioritised recommendations for <b>maintenance</b> and <b>new water "
                    "points</b>. Results are <b>computed in advance</b> for three budgets (FCFA 10, 30 and 50 billion) and the full need, "
                    "for 2028 and 2030.</p>")
            + section("Method", ul([
                "<b>Order:</b> cantons handled by priority score (default weights, Greater Lomé excluded). Cantons sharing one boundary "
                "on the map are handled together.",
                "<b>1. Repair:</b> stand-alone posts to restore (missing pump and/or tank); buildings within their reach become covered.",
                f"<b>2. Build:</b> still-uncovered buildings are grouped into square zones inscribed in the access radius ({K.RAYON_URBAIN} m "
                f"in towns, {f0(K.RAYON_RURAL)} m in rural areas); solar boreholes in towns or from {K.SEUIL_PV} buildings, otherwise "
                f"handpumps ({K.CAP_BAT['PV']} or {K.CAP_BAT['PMH']} buildings per facility).",
                "<b>3. Protect:</b> water points exposed to flood pollution.",
                "<b>4. Maintain:</b> an annual maintenance fund per new facility up to the target year.",
                "<b>Budget:</b> a canton is funded in full or not at all; a canton too costly for the remaining budget is skipped.",
                "<b>Growth:</b> the number of buildings rises by 2.3% a year up to the target year."]))
            + section("Key findings", ul([
                f"<b>Full need by {hz}:</b> FCFA {tot['cout'] / 1e9:.1f} billion to go from {tot['couv_avant']:.1f}% to "
                f"{tot['couv_apres']:.1f}% of buildings covered (excluding Greater Lomé; the rest is scattered housing).",
                f"With FCFA 30 billion by {hz}: {sc[f'{hz}_30']['couv_apres']:.1f}% of buildings covered, {sc[f'{hz}_30']['n_cantons']} cantons."]))
            + section("Cost sources", ul([
                f"<b>Measured:</b> actual COSO contracts ({cr['coso_n']} contracts; median construction FCFA {cr['coso_construction_median']/1e6:.1f} M, "
                f"maintenance fund FCFA {f0(cr['coso_entretien'])} a year).",
                "<b>Assumptions:</b> handpumps, stand-alone post repair and protection. No official price schedule is published as open data; "
                "values should be validated with the water directorate or project schedules (PASSCO, PNDE)."])))
