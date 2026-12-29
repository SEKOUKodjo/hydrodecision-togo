"""
Fenetre « Details » de la page unique : methodologie de A a Z (FR / EN).
Les chiffres sont calcules a partir des donnees au moment de l'ouverture.
"""
from __future__ import annotations

import config as K
import data as D
from i18n import GLOSSAIRE


def f0(v):
    return f"{v:,.0f}".replace(",", " ")


def f1(v, fr=True):
    s = f"{v:,.1f}".replace(",", " ")
    return s.replace(".", ",") if fr else s


def sec(title, body):
    return f"<h5 class='dt-h'>{title}</h5>{body}"


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def table(head, rows):
    th = "".join(f"<th>{h}</th>" for h in head)
    tr_ = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<div class='tbl-wrap'><table class='tbl tbl-methodo'><thead><tr>{th}</tr></thead><tbody>{tr_}</tbody></table></div>"


def build(lang: str) -> str:
    fr = lang == "fr"
    n = D.national(fact=D.facteur_courant())
    bm = D.BAT_META
    P = D.POINTS
    pea = P[P["code"] == "PEA"]["etat"].astype(str).value_counts()
    eau = P[P["eau_potable"]]
    expo = int(eau["expose"].sum())
    pr = D.priority(D.DEFAULT_WEIGHTS, True)
    ncrit = int((pr["classe"] == "Critique").sum())
    plan = D.PLAN[D.RECO_COLS].sum()
    cr = D.META["cost_ref"]
    gl = "".join(f"<tr><td><b>{k}</b></td><td>{v[0 if fr else 1]}</td></tr>" for k, v in GLOSSAIRE.items())
    gloss = f"<div class='tbl-wrap'><table class='tbl tbl-methodo'><tbody>{gl}</tbody></table></div>"

    if fr:
        return (
            sec("1. Objet", "<p>Ce tableau de bord mesure l'accès à l'eau potable au Togo <b>par bâtiment</b>, repère les cantons à traiter "
                "en premier et dit combien d'ouvrages il faut réparer, construire et protéger. Tout tient sur une page ; cette fenêtre "
                "décrit la méthode de A à Z.</p>")
            + sec("2. Données utilisées", table(["Donnée", "Contenu", "Source"], [
                ["Inventaire des ouvrages", "PMH, bornes-fontaines (BF), postes d'eau autonomes (PEA), châteaux d'eau et forages, digues, barrages, agences TdE", "geodata.gouv.tg, opendata.gouv.tg"],
                ["Projet COSO", "218 forages photovoltaïques : usage, avancement, montant des contrats, plan de maintenance", "Banque mondiale"],
                ["Bâtiments (donnée externe)", f"{f0(bm['batiments_togo'])} bâtiments détectés au Togo sur images satellite : centre, surface, confiance", "Google Research, Open Buildings v3 (2023), licence CC BY 4.0 et ODbL, sites.research.google/open-buildings"],
                ["Risque d'inondation", "Indice FRI sur une grille de 1 km × 1 km (57 738 cellules)", "Données du défi"],
                ["Population (pour information)", "RGPH-5, novembre 2022, par canton", "INSEED"],
                ["Limites administratives", "Régions, préfectures, cantons", "OCHA / HDX"]]))
            + sec("3. Transformations des données", ul([
                "<b>Fichiers redondants :</b> les exports en double (PMH, digues) et les sous-ensembles (bornes TdE et Hydraulique villageoise, châteaux TdE) sont écartés : un fichier par type d'ouvrage.",
                "<b>Doublons :</b> un ouvrage saisi deux fois (même point GPS, même localité) est supprimé : 429 PMH, 36 PEA, 2 bornes.",
                "<b>Modalités :</b> « Nsp », « N/a », « Néant » deviennent « Non renseigné » ; « {Utilise} » devient « En service » ; « TDE » devient « TdE ».",
                "<b>État des PEA :</b> la colonne du type de forage est recodée : « avec pompe et tank » = complet (fonctionnel) ; « tank sans pompe », « pompe sans tank », « sans pompe ni tank » = à remettre en état ; « Nsp » = non renseigné.",
                "<b>Projet COSO :</b> l'unique forage « salle de réunion » est regroupé avec les centres communautaires ; les forages sans coordonnées sont placés au centre de leur canton ; seuls les forages d'eau de boisson (communautés, marchés, centres) comptent comme points d'eau potable.",
                "<b>Rattachement :</b> noms de lieux simplifiés (sans accent, majuscules), puis appariement exact, approché, puis par GPS : 98,8 % des ouvrages sont rattachés à leur canton.",
                f"<b>Bâtiments :</b> on garde ceux de confiance d'au moins {f1(K.OB_CONFIANCE)} (environ 85 % de détections justes) et de surface d'au moins {K.OB_SURFACE_MIN} m² : {f0(bm['batiments_retenus'])} bâtiments.",
                "<b>Cantons sans contour</b> (Grand Lomé surtout, et cantons inclus dans le contour d'un voisin) : leurs bâtiments sont répartis au prorata de la population ; ces valeurs sont estimées."]))
            + sec("4. Calcul des indicateurs", table(["Indicateur", "Calcul"], [
                ["Point d'eau fonctionnel", "Point d'eau potable, sauf PEA à remettre en état (les PMH n'ont pas d'état : elles sont comptées fonctionnelles)"],
                ["Ville ou zone rurale", f"Cellule de 1 km² dense si au moins {K.URB_DENSITE} bâtiments ; des cellules denses contiguës totalisant au moins {f0(K.URB_TAILLE)} bâtiments forment une ville ({bm['agglomerations']} villes, {f1(bm['part_urbaine'] * 100)} % des bâtiments)"],
                ["Distance", "Distance à vol d'oiseau (mètres, projection UTM 31 N) de chaque bâtiment au point d'eau fonctionnel le plus proche"],
                ["Bâtiment couvert", f"Distance ≤ {K.RAYON_URBAIN} m en ville, ≤ {f0(K.RAYON_RURAL)} m en zone rurale"],
                ["Part des bâtiments couverts", "Bâtiments couverts ÷ bâtiments × 100"],
                ["Distance moyenne", "Somme des distances ÷ bâtiments"],
                ["Bâtiments par distance", "Part des bâtiments à moins de 250 m, 250-500 m, 500 m-1 km, 1-2 km, plus de 2 km"],
                ["PEA à remettre en état", "Nombre de PEA incomplets ou non équipés"],
                ["Point d'eau exposé à la pollution", "Point d'eau dont la cellule a un indice FRI ≥ 0,025 (risque élevé ou très élevé) : l'eau peut être contaminée lors des crues"],
                ["Agrégation", "Les comptes sont additionnés du canton à la commune, à la préfecture, à la région et au Togo ; les taux sont recalculés à chaque niveau (jamais de moyenne de taux)"]]))
            + sec("5. Seuils du risque d'inondation", "<p>Mêmes seuils pour toutes les régions, placés dans les creux de la distribution de l'indice (bimodale) :</p>"
                  + table(["Niveau", "Indice FRI", "Exposé à la pollution"], [
                      ["Faible", "< 0,015", "non"], ["Modéré", "0,015 à 0,025", "non"], ["Élevé", "0,025 à 0,06", "oui"], ["Très élevé", "≥ 0,06", "oui"]]))
            + sec("6. Indice de priorité (poids figés)", table(["Critère", "Poids", "Note de 0 à 100"], [
                ["Déficit de couverture des bâtiments", "40 %", "100 − part des bâtiments couverts"],
                ["Bâtiments non couverts", "25 %", "Rang centile du nombre de bâtiments non couverts"],
                ["Exposition au risque de pollution", "15 %", "Rang centile de la part des points exposés, ou part du canton en zone inondable × 5"],
                ["Ouvrages non fonctionnels", "10 %", "Part des PEA à remettre en état"],
                ["Absence d'ouvrage motorisé", "10 %", "100 si le canton n'a que des PMH ou aucun ouvrage"]])
                + "<p>Score = moyenne pondérée des cinq notes. Classes : <b>critique</b> ≥ 60, élevée ≥ 45, modérée ≥ 30, faible &lt; 30. "
                  f"Le Grand Lomé est exclu (branchements TdE absents des données). Aujourd'hui : <b>{ncrit} cantons critiques</b>.</p>")
            + sec("7. Ouvrages à créer d'ici 2030", ul([
                "Tout le besoin, canton par canton, dans l'ordre de priorité ; les cantons qui partagent un contour sont traités ensemble.",
                "1. Réparer les PEA à remettre en état ; les bâtiments situés dans leur rayon deviennent couverts.",
                f"2. Regrouper les bâtiments restés non couverts en zones carrées inscrites dans le rayon (707 m de côté en ville, 1 414 m en zone rurale) ; "
                f"chaque zone reçoit des forages solaires (en ville, ou à partir de {K.SEUIL_PV} bâtiments) à raison de {K.CAP_BAT['PV']} bâtiments par ouvrage, "
                f"sinon des PMH à raison de {K.CAP_BAT['PMH']} bâtiments (norme de 500 et 250 habitants, 3,3 habitants par bâtiment en moyenne). "
                f"Les zones de moins de {K.SEUIL_ISOLE} bâtiments (habitat isolé) ne sont pas équipées.",
                "3. Protéger les points d'eau exposés à la pollution (tête de forage surélevée, dalle, drainage, contrôle de l'eau après chaque crue).",
                "Le nombre de bâtiments croît de 2,3 % par an jusqu'en 2030.",
                f"<b>Résultat :</b> {f0(plan['n_rehab'])} PEA à réparer, {f0(plan['n_pv'])} forages solaires, {f0(plan['n_pmh'])} PMH neuves, "
                f"{f0(plan['n_protect'])} points d'eau à protéger.",
                f"Pour information, coût de référence d'un forage solaire : {f1(cr['coso_construction_median'] / 1e6)} millions FCFA (médiane de {cr['coso_n']} contrats COSO)."]))
            + sec("8. Résultats nationaux", ul([
                f"{f0(n['n_bat'])} bâtiments, {f0(n['n_eau'])} points d'eau potable ; <b>{f1(n['taux_couv'])} %</b> des bâtiments couverts ; "
                f"distance moyenne {f0(n['dist_moy'])} m ; {f0(n['bat_non_couv'])} bâtiments sans point d'eau à distance.",
                f"PEA : {f0(pea.get('Complet (pompe + réservoir)', 0))} complets, {f0(sum(pea.get(k, 0) for k in pea.index if k.startswith(('Incomplet', 'Non équipé'))))} à remettre en état, "
                f"{f0(pea.get('Non renseigné', 0))} non renseignés.",
                f"{f0(expo)} points d'eau exposés à la pollution par les crues ({f1(expo / eau['fri'].notna().sum() * 100)} %).",
                f"Pour information : {f0(n['pop_ref'])} habitants estimés (RGPH-5 × 1,023 ^ (mois écoulés ÷ 12), INSEED)."]))
            + sec("9. Limites", ul([
                "Un bâtiment n'est pas toujours un logement ; la distance est à vol d'oiseau.",
                "L'état des PMH et des bornes-fontaines n'est pas connu : elles sont comptées fonctionnelles.",
                "Les branchements privés de la TdE sont absents : la couverture du Grand Lomé est sous-estimée.",
                "Les bâtiments des cantons sans contour sont estimés."]))
            + sec("10. Sigles", gloss)
            + sec("Lecture de la page", "<p>Un clic sur une barre ou un territoire de la carte affiche un commentaire chiffré ; un clic sur un "
                  "sigle souligné (PEA, PMH, COSO…) ou sur une modalité de la légende affiche sa définition.</p>"))
    return (
        sec("1. Purpose", "<p>This dashboard measures drinking water access in Togo <b>per building</b>, identifies the cantons to address "
            "first and states how many facilities must be repaired, built and protected. Everything fits on one page; this window "
            "describes the method from A to Z.</p>")
        + sec("2. Data used", table(["Data", "Content", "Source"], [
            ["Facility inventory", "Handpumps, standpipes, stand-alone posts (PEA), water towers and boreholes, dykes, dams, TdE offices", "geodata.gouv.tg, opendata.gouv.tg"],
            ["COSO project", "218 solar boreholes: use, progress, contract amount, maintenance plan", "World Bank"],
            ["Buildings (external data)", f"{f0(bm['batiments_togo'])} buildings detected in Togo on satellite imagery: centre, area, confidence", "Google Research, Open Buildings v3 (2023), CC BY 4.0 and ODbL licence, sites.research.google/open-buildings"],
            ["Flood risk", "FRI index on a 1 km × 1 km grid (57,738 cells)", "Challenge data"],
            ["Population (for information)", "RGPH-5 census, November 2022, by canton", "INSEED"],
            ["Administrative boundaries", "Regions, prefectures, cantons", "OCHA / HDX"]]))
        + sec("3. Data processing", ul([
            "<b>Redundant files:</b> double exports (handpumps, dykes) and subsets (TdE and village standpipes, TdE towers) are discarded: one file per facility type.",
            "<b>Duplicates:</b> a facility entered twice (same GPS point and locality) is removed: 429 handpumps, 36 posts, 2 standpipes.",
            "<b>Categories:</b> “Nsp”, “N/a”, “Néant” become “Not recorded”; “{Utilise}” becomes “In service”.",
            "<b>Post status:</b> the borehole type column is recoded: “with pump and tank” = complete (functional); “tank without pump”, “pump without tank”, “neither” = to restore; “Nsp” = not recorded.",
            "<b>COSO:</b> the single “meeting room” borehole is grouped with community centres; boreholes without coordinates are placed at their canton centre; only drinking-water boreholes count as water points.",
            "<b>Matching:</b> simplified place names, then exact, fuzzy and GPS matching: 98.8% of facilities are linked to their canton.",
            f"<b>Buildings:</b> kept if confidence ≥ {K.OB_CONFIANCE} (about 85% correct detections) and area ≥ {K.OB_SURFACE_MIN} m²: {f0(bm['batiments_retenus'])} buildings.",
            "<b>Cantons without boundary</b> (mainly Greater Lomé): buildings are allocated pro rata to population; these values are estimates."]))
        + sec("4. Indicator calculation", table(["Indicator", "Calculation"], [
            ["Functional water point", "Drinking water point, except posts to restore (handpumps have no status: counted as functional)"],
            ["Urban or rural", f"1 km² cell dense if ≥ {K.URB_DENSITE} buildings; contiguous dense cells totalling ≥ {f0(K.URB_TAILLE)} buildings form a town ({bm['agglomerations']} towns)"],
            ["Distance", "Straight-line distance (metres, UTM 31 N) from each building to the nearest functional water point"],
            ["Covered building", f"Distance ≤ {K.RAYON_URBAIN} m in towns, ≤ {f0(K.RAYON_RURAL)} m in rural areas"],
            ["Share of buildings covered", "Covered buildings ÷ buildings × 100"],
            ["Mean distance", "Sum of distances ÷ buildings"],
            ["Posts to restore", "Number of incomplete or unequipped stand-alone posts"],
            ["Water point exposed to pollution", "Water point whose cell has FRI ≥ 0.025: water may be contaminated during floods"],
            ["Aggregation", "Counts are summed from canton to region; rates are recomputed at each level"]]))
        + sec("5. Flood risk thresholds", table(["Level", "FRI", "Exposed"], [
            ["Low", "< 0.015", "no"], ["Moderate", "0.015 to 0.025", "no"], ["High", "0.025 to 0.06", "yes"], ["Very high", "≥ 0.06", "yes"]]))
        + sec("6. Priority index (fixed weights)", table(["Criterion", "Weight", "Score 0-100"], [
            ["Building coverage gap", "40%", "100 − share of covered buildings"],
            ["Uncovered buildings", "25%", "Percentile rank of uncovered buildings"],
            ["Exposure to pollution risk", "15%", "Percentile rank of the share of exposed points, or share of the canton in flood zones × 5"],
            ["Non-functional facilities", "10%", "Share of posts to restore"],
            ["No motorised facility", "10%", "100 if the canton has only handpumps or nothing"]])
            + f"<p>Classes: <b>critical</b> ≥ 60, high ≥ 45, moderate ≥ 30, low &lt; 30. Greater Lomé is excluded. Today: <b>{ncrit} critical cantons</b>.</p>")
        + sec("7. Facilities to create by 2030", ul([
            "Full need, canton by canton in priority order; cantons sharing a boundary are handled together.",
            "1. Repair posts to restore. 2. Group still-uncovered buildings into square zones inscribed in the radius; solar boreholes "
            f"(towns, or from {K.SEUIL_PV} buildings) at {K.CAP_BAT['PV']} buildings each, otherwise handpumps at {K.CAP_BAT['PMH']} buildings. "
            "3. Protect water points exposed to pollution. Buildings grow by 2.3% a year to 2030.",
            f"<b>Result:</b> {f0(plan['n_rehab'])} posts to repair, {f0(plan['n_pv'])} solar boreholes, {f0(plan['n_pmh'])} new handpumps, "
            f"{f0(plan['n_protect'])} water points to protect."]))
        + sec("8. National results", ul([
            f"{f0(n['n_bat'])} buildings, {f0(n['n_eau'])} drinking water points; <b>{n['taux_couv']:.1f}%</b> of buildings covered; "
            f"mean distance {f0(n['dist_moy'])} m.",
            f"{f0(expo)} water points exposed to flood pollution.",
            f"For information: {f0(n['pop_ref'])} estimated inhabitants."]))
        + sec("9. Limitations", ul([
            "A building is not always a dwelling; distance is straight-line.",
            "Handpump and standpipe status is unknown: counted as functional.",
            "Private TdE connections are missing: Greater Lomé coverage is underestimated."]))
        + sec("10. Acronyms", gloss)
        + sec("Reading the page", "<p>Clicking a bar or a map area shows a comment with figures; clicking an underlined acronym "
              "(PEA, PMH, COSO…) or a legend item shows its definition.</p>"))


def criteres(lang: str) -> str:
    """Volet « Critères de priorité » de la fenetre Details."""
    fr = lang == "fr"
    pr = D.priority(D.DEFAULT_WEIGHTS, True)
    cl = pr["classe"].value_counts()
    if fr:
        return (sec("Indice de priorité des cantons", "<p>Chaque canton reçoit un score de 0 à 100 : la moyenne pondérée de cinq "
                    "critères, eux-mêmes notés de 0 à 100. Les poids sont figés. Le Grand Lomé est exclu (branchements TdE absents des données).</p>")
                + table(["Critère", "Poids", "Note de 0 à 100", "Ce qu'il mesure"], [
                    ["Déficit de couverture des bâtiments", "40 %", "100 − part des bâtiments couverts", "Part des bâtiments sans point d'eau à distance"],
                    ["Bâtiments non couverts", "25 %", "Rang centile du nombre de bâtiments non couverts", "Volume du besoin"],
                    ["Exposition au risque de pollution", "15 %", "Rang centile de la part des points d'eau exposés, ou part du canton en zone inondable × 5", "Risque de contamination de l'eau par les crues"],
                    ["Ouvrages non fonctionnels", "10 %", "Part des PEA à remettre en état", "État du parc motorisé"],
                    ["Absence d'ouvrage motorisé", "10 %", "100 si le canton n'a que des PMH ou aucun ouvrage", "Dépendance aux seules pompes manuelles"]])
                + sec("Classes", table(["Classe", "Score", "Cantons"], [
                    ["Critique", "60 et plus", f0(cl.get("Critique", 0))], ["Élevée", "45 à 60", f0(cl.get("Élevée", 0))],
                    ["Modérée", "30 à 45", f0(cl.get("Modérée", 0))], ["Faible", "moins de 30", f0(cl.get("Faible", 0))]]))
                + "<p>Score = (40 × déficit + 25 × non couverts + 15 × pollution + 10 × non fonctionnels + 10 × non motorisé) ÷ 100. "
                  "Sur la carte, les cantons critiques sont entourés de rouge.</p>")
    return (sec("Canton priority index", "<p>Each canton gets a 0-100 score: the weighted mean of five criteria, each scored 0-100. "
                "Weights are fixed. Greater Lomé is excluded (TdE connections missing from the data).</p>")
            + table(["Criterion", "Weight", "Score 0-100", "What it measures"], [
                ["Building coverage gap", "40%", "100 − share of covered buildings", "Share of buildings without a water point within reach"],
                ["Uncovered buildings", "25%", "Percentile rank of uncovered buildings", "Size of the need"],
                ["Exposure to pollution risk", "15%", "Percentile rank of the share of exposed points, or share of the canton in flood zones × 5", "Risk of flood contamination"],
                ["Non-functional facilities", "10%", "Share of PEA to restore", "State of motorised facilities"],
                ["No motorised facility", "10%", "100 if the canton has only handpumps or nothing", "Reliance on handpumps only"]])
            + sec("Classes", table(["Class", "Score", "Cantons"], [
                ["Critical", "60 and above", f0(cl.get("Critique", 0))], ["High", "45 to 60", f0(cl.get("Élevée", 0))],
                ["Moderate", "30 to 45", f0(cl.get("Modérée", 0))], ["Low", "below 30", f0(cl.get("Faible", 0))]]))
            + "<p>On the map, critical cantons have a red outline.</p>")
