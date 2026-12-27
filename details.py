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
        "worst_reg": reg.sort_values("taux_desserte").iloc[0],
        "best_reg": reg.sort_values("taux_desserte").iloc[-1],
        "worst_pref": pref[~pref["pref_key"].isin(K.GRAND_LOME)].sort_values("taux_desserte").head(3),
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
        if fr:
            return (section("Contexte et objectifs", "<p>Ce tableau de bord dresse un diagnostic de l'accès à l'eau potable au Togo "
                    "à partir des données ouvertes sur les infrastructures hydrauliques, la démographie (RGPH-5, 2022), le risque "
                    "d'inondation et le projet COSO. Il vise à <b>prioriser les futurs aménagements</b> et l'<b>entretien du parc</b>.</p>")
                    + section("Portée", f"<p>{f0(s['n_pts'])} ouvrages consolidés et dédoublonnés, dont <b>{f0(s['n_eau'])} points d'eau potable</b> "
                              f"(pompes manuelles, bornes-fontaines, postes d'eau autonomes, châteaux d'eau, forages COSO), sur 5 régions, "
                              f"39 préfectures et près de 600 cantons et quartiers.</p>")
                    + section("Norme de référence", ul([
                        "<b>Norme nationale :</b> 1 équivalent point d'eau (EPE) pour <b>250 habitants</b>, 20 L/jour/habitant en milieu rural.",
                        "<b>Capacité par type :</b> pompe manuelle = 250 hab. ; borne-fontaine, PEA, forage solaire, château d'eau = 500 hab. (2 EPE).",
                        "<b>Repères internationaux :</b> OMS/UNICEF (ODD 6.1) : point d'eau amélioré à 30 min maximum aller-retour ; "
                        "Sphere : 250 pers./robinet, 500 pers./pompe manuelle, distance de 500 m maximum.",
                        f"<b>Population :</b> estimation pour {dl}, à partir du RGPH-5 (novembre 2022) et d'une croissance de "
                        f"{K.TAUX_CROISSANCE*100:.1f}".replace(".", ",") + " %/an (taux d'accroissement annuel moyen 2010-2022, INSEED, RGPH-5) appliquée au nombre "
                        "de mois écoulés. L'estimation se met à jour chaque mois."]))
                    + section("Principaux constats", ul([
                        f"<b>Desserte théorique nationale :</b> {f1(nat['taux'])} % ; environ <b>{f0(nat['non_desservie'])} habitants</b> sans accès théorique.",
                        f"<b>Déficit :</b> {f0(nat['deficit'])} EPE manquants pour atteindre la norme.",
                        f"<b>Disparités :</b> {s['worst_reg']['nom']} présente la desserte la plus faible ({f1(s['worst_reg']['taux_desserte'])} %), "
                        f"{s['best_reg']['nom']} la plus élevée ({f1(s['best_reg']['taux_desserte'])} %).",
                        f"<b>Fonctionnalité :</b> {f0(s['pea_ko'])} PEA sur {f0(s['pea_n'])} sont incomplets ou non équipés.",
                        f"<b>Inondations :</b> {f0(s['exp'])} points d'eau ({f1(s['exp_pct'])} %) se trouvent en zone de risque élevé ou très élevé."]))
                    + section("Lecture des graphiques", "<p>Un clic sur une barre, une part d'anneau ou un territoire de la carte "
                              "affiche un court commentaire chiffré. Un clic sur la légende masque une modalité.</p>")
                    + section("À retenir", "<p>Le taux de desserte est <b>théorique</b> : il rapporte la capacité normative des ouvrages à la population. "
                              "Il ne tient compte ni des branchements privés (importants dans le Grand Lomé), ni de la distance réelle, ni de la qualité de l'eau.</p>"))
        return (section("Context and objectives", "<p>This dashboard assesses drinking water access in Togo using open data on water "
                "infrastructure, population (RGPH-5 census, 2022), flood risk and the COSO project. It aims to <b>prioritise future "
                "investments</b> and <b>asset maintenance</b>.</p>")
                + section("Scope", f"<p>{f0(s['n_pts'])} consolidated and de-duplicated facilities, including <b>{f0(s['n_eau'])} drinking water points</b> "
                          "(handpumps, standpipes, stand-alone posts, water towers, COSO boreholes), in 5 regions, 39 prefectures and about 600 cantons and districts.</p>")
                + section("Reference standard", ul([
                    "<b>National standard:</b> 1 water point equivalent (WPE) per <b>250 people</b>, 20 L/day/person in rural areas.",
                    "<b>Capacity by type:</b> handpump = 250 people; standpipe, stand-alone post, solar borehole, water tower = 500 people (2 WPE).",
                    "<b>International benchmarks:</b> WHO/UNICEF (SDG 6.1): improved source within a 30-minute round trip; "
                    "Sphere: 250 people/tap, 500 people/handpump, within 500 m.",
                    f"<b>Population:</b> estimate for {dl}, based on the RGPH-5 census (November 2022) and {K.TAUX_CROISSANCE*100:.1f}%/yr "
                    "growth (2010-2022 average annual rate, INSEED, RGPH-5) applied to the number of elapsed months. The estimate updates every month."]))
                + section("Key findings", ul([
                    f"<b>National theoretical coverage:</b> {nat['taux']:.1f}%; about <b>{f0(nat['non_desservie'])} people</b> without theoretical access.",
                    f"<b>Deficit:</b> {f0(nat['deficit'])} WPE missing to meet the standard.",
                    f"<b>Disparities:</b> {s['worst_reg']['nom']} has the lowest coverage ({s['worst_reg']['taux_desserte']:.1f}%), "
                    f"{s['best_reg']['nom']} the highest ({s['best_reg']['taux_desserte']:.1f}%).",
                    f"<b>Functionality:</b> {f0(s['pea_ko'])} of {f0(s['pea_n'])} stand-alone posts are incomplete or not equipped.",
                    f"<b>Floods:</b> {f0(s['exp'])} water points ({s['exp_pct']:.1f}%) lie in high or very high risk zones."]))
                + section("Reading the charts", "<p>Clicking a bar, a donut slice or a map area shows a short comment with "
                          "figures. Clicking the legend hides a category.</p>")
                + section("Keep in mind", "<p>Coverage is <b>theoretical</b>: normative facility capacity divided by population. It ignores "
                          "private connections (major in Greater Lomé), actual distance and water quality.</p>"))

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
        lst = ", ".join(f"{r.nom} ({r.taux_desserte:.0f} %)" for r in wp.itertuples())
        if fr:
            return (section("Objectif 3", "<p>Mettre en regard la pression démographique et les infrastructures existantes, de la région au canton.</p>")
                    + section("Méthodologie", ul([
                        "<b>Capacité</b> d'une unité = somme des capacités normatives de ses points d'eau fonctionnels.",
                        "<b>Habitants par EPE</b> = population ÷ (capacité ÷ 250). La norme est de 250 ; au-delà, la pression est excessive.",
                        "<b>Taux de desserte théorique</b> = capacité ÷ population, plafonné à 100 %.",
                        "<b>Déficit en EPE</b> = (population − capacité) ÷ 250 lorsque la population dépasse la capacité.",
                        "Les cantons sont appariés entre recensement et inventaire par nom (correspondance exacte puis approchée), puis par GPS."]))
                    + section("Principaux constats", ul([
                        f"Au niveau national, on compte <b>{f0(nat['hab_epe'])} habitants par EPE</b> (norme : 250).",
                        f"Préfectures les moins desservies (hors Grand Lomé) : {lst}.",
                        "Le Grand Lomé apparaît très sous-doté car les branchements privés TdE ne figurent pas dans les données : "
                        "son taux est à interpréter avec prudence."])))
        return (section("Objective 3", "<p>Compare population pressure with existing infrastructure, from region to canton.</p>")
                + section("Methodology", ul([
                    "<b>Capacity</b> of a unit = sum of normative capacities of its functional water points.",
                    "<b>People per WPE</b> = population ÷ (capacity ÷ 250). The standard is 250; above it, pressure is excessive.",
                    "<b>Theoretical coverage</b> = capacity ÷ population, capped at 100%.",
                    "<b>WPE deficit</b> = (population − capacity) ÷ 250 when population exceeds capacity.",
                    "Cantons are matched between census and inventory by name (exact, then fuzzy), then by GPS."]))
                + section("Key findings", ul([
                    f"Nationally there are <b>{f0(nat['hab_epe'])} people per WPE</b> (standard: 250).",
                    f"Least served prefectures (excluding Greater Lomé): {lst}.",
                    "Greater Lomé looks heavily under-served because private TdE connections are not in the data: interpret with caution."])))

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
                        f"<b>Déficit de desserte ({w['deficit']} %)</b> : 1 − taux de desserte théorique.",
                        f"<b>Population non desservie ({w['pop']} %)</b> : rang centile du nombre d'habitants sans accès théorique.",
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
                        f"<b>{len(crit)} cantons en priorité critique</b>, soit {f0(crit['pop_ref'].sum())} habitants.",
                        f"Répartition des cantons critiques : {rtxt}.",
                        f"Cinq premiers cantons : {t5}."])))
        return (section("Objective", "<p>Identify the regions and cantons to address first by combining several dimensions of need.</p>")
                + section("Priority score (0 to 100)", ul([
                    f"<b>Coverage gap ({w['deficit']}%)</b>: 1 − theoretical coverage.",
                    f"<b>Unserved population ({w['pop']}%)</b>: percentile rank of people without theoretical access.",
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
                    f"<b>{len(crit)} cantons in critical priority</b>, home to {f0(crit['pop_ref'].sum())} people.",
                    f"Critical cantons by region: {rtxt}.",
                    f"Top five cantons: {t5}."])))

    # recommandations
    cr = D.META["cost_ref"]
    if fr:
        return (section("Objectif 5", "<p>Proposer des recommandations ciblées pour la <b>maintenance</b> et la <b>création de nouveaux forages</b>, chiffrées et ordonnées par priorité.</p>")
                + section("Logique de la simulation", ul([
                    "<b>1. Population cible :</b> population estimée à la fin de l'année cible × objectif de desserte.",
                    "<b>2. Maintenance d'abord :</b> remise en service des PMH en panne (taux hypothétique) et des PEA incomplets, dans la limite du besoin du canton. C'est l'option la moins chère par habitant.",
                    "<b>3. Ouvrages neufs :</b> le besoin restant est couvert par la technologie choisie, selon la capacité de chaque type (250 à 500 habitants).",
                    "<b>4. Entretien :</b> chaque nouvel ouvrage reçoit un fonds d'entretien initial (250 000 FCFA, référence COSO).",
                    "<b>5. Protection :</b> en option, les ouvrages exposés à la pollution par les crues sont protégés (surélévation, dalle, drainage).",
                    "<b>6. Budget :</b> les cantons sont financés dans l'ordre du score de priorité jusqu'à épuisement du budget."]))
                + section("Sources des coûts", ul([
                    f"<b>Mesurés :</b> contrats réels du projet COSO ({cr['coso_n']} contrats ; médiane construction {f1(cr['coso_construction_median']/1e6)} M FCFA, "
                    f"réhabilitation {f1(cr['coso_rehab_median']/1e6)} M FCFA, fonds d'entretien {f0(cr['coso_entretien'])} FCFA).",
                    "<b>Hypothèses :</b> PMH, PEA, bornes-fontaines, réhabilitations et protections. Aucun bordereau de prix officiel n'est publié en données ouvertes ; "
                    "ces valeurs sont modifiables dans les paramètres et doivent être validées avec la DGEA/DHAB ou les bordereaux des projets (PASSCO, PNDE).",
                    "<b>Taux de panne des PMH :</b> environ 25 % en Afrique subsaharienne (Foster et al., 2019) ; 36 % selon RWSN (2010), estimation plus ancienne."])))
    return (section("Objective 5", "<p>Propose targeted, costed and prioritised recommendations for <b>maintenance</b> and <b>new boreholes</b>.</p>")
            + section("Simulation logic", ul([
                "<b>1. Target population:</b> population estimated at the end of the target year × coverage target.",
                "<b>2. Maintenance first:</b> restore broken handpumps (assumed rate) and incomplete stand-alone posts, up to the canton's need. This is the cheapest option per person.",
                "<b>3. New facilities:</b> the remaining need is covered by the chosen technology, based on each type's capacity (250 to 500 people).",
                "<b>4. Upkeep:</b> each new facility receives an initial maintenance fund (FCFA 250,000, COSO reference).",
                "<b>5. Protection:</b> optionally, facilities exposed to flood pollution are protected (raised wellhead, apron, drainage).",
                "<b>6. Budget:</b> cantons are funded in priority-score order until the budget runs out."]))
            + section("Cost sources", ul([
                f"<b>Measured:</b> actual COSO contracts ({cr['coso_n']} contracts; median construction FCFA {cr['coso_construction_median']/1e6:.1f} M, "
                f"rehabilitation FCFA {cr['coso_rehab_median']/1e6:.1f} M, maintenance fund FCFA {f0(cr['coso_entretien'])}).",
                "<b>Assumptions:</b> handpumps, stand-alone posts, standpipes, rehabilitation and protection. No official price schedule is published as open data; "
                "values are editable in the parameters and should be validated with the water directorate or project schedules (PASSCO, PNDE).",
                "<b>Handpump breakdown rate:</b> about 25% in sub-Saharan Africa (Foster et al., 2019); 36% per RWSN (2010), an older estimate."])))
