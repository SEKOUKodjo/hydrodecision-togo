"""
Traductions FR / EN. T[cle] = (francais, anglais).
Les textes statiques de l'interface portent un attribut data-i18n traduit cote
navigateur ; les textes produits par le serveur utilisent tr(cle, lang).
"""
from __future__ import annotations

T: dict[str, tuple[str, str]] = {
    # --- navigation
    "filtres": ("Filtres", "Filters"),
    "reset": ("Réinitialiser", "Reset"),
    "f_commune": ("Commune", "Municipality"),
    "w_auto": ("Ajustement automatique", "Automatic balancing"),
    "w_libre": ("Réglage libre", "Free setting"),
    "w_norm": ("Ramener à 100 %", "Scale to 100%"),
    "w_defaut": ("Poids par défaut", "Default weights"),
    "w_total": ("Total", "Total"),
    "w_eff": ("poids effectif", "effective weight"),
    "w_note_auto": ("Les autres poids s'ajustent pour que le total reste à 100 %.",
                    "The other weights adjust so that the total stays at 100%."),
    "w_note_libre": ("Chaque poids se règle librement, sans que le total dépasse 100 %.",
                     "Each weight is set freely, without the total exceeding 100%."),
    "w_reste": ("Reste à attribuer : {x} % (le calcul utilise les poids effectifs).",
                "Left to assign: {x}% (the calculation uses the effective weights)."),
    "f_date": ("Date d'estimation de la population", "Population estimate date"),
    "signal_tag": ("Recommandation", "Recommendation"),
    "g_acces": ("Bâtiments à portée d'un point d'eau", "Buildings within reach of a water point"),
    "g_norme": ("Bâtiments selon la distance au point d'eau", "Buildings by distance to a water point"),
    "g_risque_classes": ("Points d'eau par niveau de risque d'inondation", "Water points by flood risk level"),
    "g_prio_classes": ("Cantons par niveau de priorité", "Cantons by priority level"),
    "g_invest_pie": ("Répartition de l'investissement", "Investment breakdown"),
    "g_propositions": ("Propositions", "Proposals"),
    "p_avances": ("Paramètres avancés", "Advanced parameters"),
    "dl_pdf": ("Rapport PDF", "PDF report"),
    "dl_csv": ("Plan complet (CSV)", "Full plan (CSV)"),
    "tout_voir": ("Coûts unitaires et sources", "Unit costs and sources"),
    "nav_accueil": ("Accueil", "Home"),
    "nav_parc": ("État du parc & fonctionnalité", "Asset status & functionality"),
    "nav_pression": ("Couverture des bâtiments", "Building coverage"),
    "nav_inondation": ("Inondation et pollution", "Flooding and pollution"),
    "nav_priorites": ("Priorités territoriales", "Territorial priorities"),
    "nav_reco": ("Recommandations", "Recommendations"),
    "details": ("Détails", "Details"),
    "close": ("Fermer", "Close"),
    "theme": ("Thème", "Theme"),
    "app_sub": ("Aide à la décision pour l'accès à l'eau potable", "Decision support for drinking water access"),
    # --- titres de page
    "t_accueil": ("Accès à l'eau potable au Togo : vue d'ensemble", "Drinking water access in Togo: overview"),
    "t_parc": ("État du parc hydraulique et fonctionnalité", "Water infrastructure status and functionality"),
    "t_pression": ("Couverture des bâtiments par les points d'eau", "Building coverage by water points"),
    "t_inondation": ("Risque de pollution des points d'eau par les inondations", "Flood-related pollution risk to water points"),
    "t_priorites": ("Régions et cantons prioritaires", "Priority regions and cantons"),
    "t_reco": ("Recommandations : réparer, construire, protéger, entretenir", "Recommendations: repair, build, protect, maintain"),
    # --- filtres
    "f_region": ("Région", "Region"),
    "f_prefecture": ("Préfecture", "Prefecture"),
    "f_toutes": ("Toutes", "All"),
    "f_niveau": ("Échelle", "Level"),
    "f_indic": ("Indicateur", "Indicator"),
    "f_fond": ("Fond de carte", "Basemap"),
    "f_couches": ("Couches", "Layers"),
    "lvl_region": ("Région", "Region"),
    "lvl_prefecture": ("Préfecture", "Prefecture"),
    "lvl_commune": ("Commune", "Municipality"),
    "lvl_canton": ("Canton", "Canton"),
    "bm_clair": ("Clair", "Light"),
    "bm_sombre": ("Sombre", "Dark"),
    "bm_sat": ("Satellite", "Satellite"),
    "bm_osm": ("OSM", "OSM"),
    "bm_aucun": ("Sans fond", "None"),
    # --- indicateurs
    "i_couv": ("Bâtiments couverts (%)", "Buildings covered (%)"),
    "i_dist": ("Distance moyenne au point d'eau (m)", "Mean distance to water point (m)"),
    "i_bat_point": ("Bâtiments par point d'eau fonctionnel", "Buildings per functional water point"),
    "i_bat_nc": ("Bâtiments non couverts", "Uncovered buildings"),
    "k_bat": ("Bâtiments recensés (images satellite)", "Buildings mapped (satellite imagery)"),
    "k_couv": ("Bâtiments couverts : point d'eau à 500 m en ville, 1 km en zone rurale", "Buildings covered: water point within 500 m (urban), 1 km (rural)"),
    "k_bat_nc": ("Bâtiments sans point d'eau à distance", "Buildings without a water point within reach"),
    "k_dist": ("Distance moyenne au point d'eau fonctionnel", "Mean distance to a functional water point"),
    "k_pop_info": ("Pour information : {n} habitants estimés ({y})", "For information: {n} estimated inhabitants ({y})"),
    "c_pop_info": ("Population (info.)", "Population (info)"),
    "r_budget": ("Budget", "Budget"), "r_horizon": ("Échéance", "Target year"), "r_total": ("Besoin total", "Full need"),
    "r_scen": ("Scénario", "Scenario"), "r_comparaison": ("Comparaison des scénarios", "Scenario comparison"),
    "r_par_region": ("Investissement par région", "Investment by region"),
    "r_pv": ("forages solaires", "solar boreholes"), "r_pmh": ("pompes manuelles", "handpumps"),
    "c_pv": ("Forages solaires", "Solar boreholes"), "c_pmh": ("PMH", "Handpumps"), "c_protect": ("Protégés", "Protected"),
    "r_entretien": ("Entretien (jusqu'à l'échéance)", "Maintenance (to target year)"),
    "r_note": ("Résultats nationaux calculés à l'avance, hors Grand Lomé (desservi surtout par les branchements TdE, absents des données). "
               "Les filtres ne s'appliquent pas à cette page.",
               "National results computed in advance, excluding Greater Lomé (mainly served by TdE connections, missing from the data). "
               "Filters do not apply to this page."),
    "r_hyp": ("Hypothèses et coûts unitaires", "Assumptions and unit costs"),
    "btn_reco": ("Recommandations", "Recommendations"),
    "t_page": ("HydroDecision Togo : accès à l'eau potable", "HydroDecision Togo: drinking water access"),
    "plein_ecran": ("Plein écran", "Full screen"),
    "k_points_fonct": ("Points d'eau potable", "Drinking water points"),
    "k_exposes_pct": ("des points d'eau", "of water points"),
    "g_distance": ("Bâtiments selon la distance au point d'eau", "Buildings by distance to a water point"),
    "g_ouvrages": ("Ouvrages à créer d'ici 2030", "Facilities to create by 2030"),
    "g_carte_unique": ("Carte de l'accès à l'eau", "Water access map"),
    "g_critiques": ("Cantons prioritaires et ouvrages à créer", "Priority cantons and facilities to create"),
    "m_couv": ("Couverture", "Coverage"), "m_dist": ("Distance", "Distance"),
    "s_rehab": ("PEA à réparer", "Posts to repair"), "s_pv": ("Forages solaires", "Solar boreholes"),
    "s_pmh": ("PMH neuves", "New handpumps"), "s_protect": ("Points d'eau à protéger", "Water points to protect"),
    "c_protect2": ("À protéger", "To protect"), "c_couv2": ("Couverts", "Covered"),
    "contour_crit": ("Contour rouge : canton critique", "Red outline: critical canton"),
    "plan_note": ("Tout le besoin d'ici 2030, hors Grand Lomé (desservi surtout par les branchements TdE, absents des données). "
                  "Poids de l'indice de priorité figés : 40 / 25 / 15 / 10 / 10.",
                  "Full need by 2030, excluding Greater Lomé (mainly served by TdE connections, missing from the data). "
                  "Fixed priority weights: 40 / 25 / 15 / 10 / 10."),
    "kc_couv": ("Bâtiments couverts", "Buildings covered"),
    "kc_dist": ("Distance moyenne au point d'eau", "Mean distance to water point"),
    "kc_points": ("Points d'eau potable", "Drinking water points"),
    "kc_pea": ("PEA à remettre en état", "PEA to restore"),
    "kc_expo": ("Points d'eau exposés à la pollution", "Water points exposed to pollution"),
    "g_mini_crit": ("Top 10 des cantons prioritaires", "Top 10 priority cantons"), "voir_tout": ("voir tout", "see all"),
    "k_bat_nc_prio": ("Bâtiments non couverts dans les cantons critiques", "Uncovered buildings in critical cantons"),
    "k_bat_point": ("Bâtiments par point d'eau fonctionnel", "Buildings per functional water point"),
    "couverts": ("Couverts", "Covered"), "non_couverts": ("Non couverts", "Not covered"),
    "d250": ("Moins de 250 m", "Under 250 m"), "d500": ("250 à 500 m", "250 to 500 m"), "d1000": ("500 m à 1 km", "500 m to 1 km"),
    "d2000": ("1 à 2 km", "1 to 2 km"), "dplus": ("Plus de 2 km", "Over 2 km"),
    "c_bat": ("Bâtiments", "Buildings"), "c_couv": ("Couverts (%)", "Covered (%)"), "c_dist": ("Distance moy. (m)", "Mean dist. (m)"),
    "c_bat_point": ("Bât./point d'eau", "Bldg/water point"), "c_bat_nc": ("Non couverts", "Not covered"),
    "src_bat": ("Bâtiments : Google Open Buildings v3 (2023), licence CC BY 4.0 / ODbL", "Buildings: Google Open Buildings v3 (2023), CC BY 4.0 / ODbL licence"),
    "i_desserte": ("Taux de desserte théorique (%)", "Theoretical coverage rate (%)"),
    "i_hab_epe": ("Habitants par EPE", "People per WPE"),
    "i_deficit": ("Déficit en EPE", "WPE deficit"),
    "i_nondesservie": ("Population non desservie", "Unserved population"),
    "i_score": ("Score de priorité (0-100)", "Priority score (0-100)"),
    "i_fri": ("Indice de risque d'inondation moyen", "Mean flood risk index"),
    "i_exposes": ("Points d'eau exposés", "Exposed water points"),
    # --- KPI
    "k_pop": ("Habitants (estimation {y})", "Inhabitants ({y} estimate)"),
    "k_points": ("Points d'eau potable recensés", "Drinking water points recorded"),
    "k_desserte": ("Taux de desserte théorique", "Theoretical coverage rate"),
    "k_deficit": ("EPE manquants pour atteindre la norme", "WPE missing to meet the standard"),
    "k_cantons_crit": ("Cantons en priorité critique", "Cantons in critical priority"),
    "k_ouvrages": ("Ouvrages recensés (tous types)", "Facilities recorded (all types)"),
    "k_pea_ok": ("PEA complets (pompe + réservoir)", "Complete stand-alone water posts"),
    "k_pea_ko": ("PEA à remettre en état", "Stand-alone posts to restore"),
    "k_coso": ("Forages COSO réceptionnés", "COSO boreholes handed over"),
    "k_coso_plan": ("des ouvrages COSO sans plan de maintenance", "of COSO facilities without maintenance plan"),
    "k_hab_epe": ("Habitants par EPE (norme : 250)", "People per WPE (standard: 250)"),
    "k_nondesservie": ("Habitants sans accès théorique", "People without theoretical access"),
    "k_sous_norme": ("Unités sous la norme", "Units below the standard"),
    "k_exposes": ("Points d'eau exposés à la pollution par les crues", "Water points exposed to flood pollution"),
    "k_pop_exposee": ("Habitants desservis par une eau exposée à la pollution", "People served by water exposed to pollution"),
    "k_cantons_risque": ("Cantons avec zones très inondables", "Cantons with very high flood-risk zones"),
    "k_coso_exposes": ("Forages COSO exposés à la pollution", "COSO boreholes exposed to pollution"),
    "k_pop_prio": ("Habitants des cantons critiques", "People in critical cantons"),
    "k_invest": ("Investissement total estimé", "Total estimated investment"),
    "k_nouveaux": ("Nouveaux ouvrages", "New facilities"),
    "k_rehab": ("PEA à réparer (pompe ou réservoir)", "Stand-alone posts to repair (pump or tank)"),
    "k_gain": ("Bâtiments couverts en plus", "Additional buildings covered"),
    "k_apres": ("Bâtiments couverts après intervention", "Buildings covered after intervention"),
    "k_avant": ("avant", "before"),
    # --- titres graphiques
    "g_desserte_region": ("Couverture des bâtiments par territoire", "Building coverage by area"),
    "g_compo": ("Composition du parc d'eau potable", "Drinking water asset mix"),
    "g_carte_desserte": ("Couverture des bâtiments", "Building coverage"),
    "g_constats": ("Principaux constats", "Key findings"),
    "g_types_region": ("Ouvrages par type et par région", "Facilities by type and region"),
    "g_pea_etat": ("État des PEA par territoire", "Stand-alone post status by area"),
    "g_pea_manque": ("Ce qui manque aux PEA à remettre en état", "What posts to restore are missing"),
    "pea_ko_s": ("À remettre en état", "To restore"), "pea_ok_s": ("Fonctionnels (complets)", "Functional (complete)"),
    "pea_nr_s": ("État non renseigné", "Status not recorded"),
    "manque_pompe": ("Pompe manquante", "Pump missing"), "manque_res": ("Réservoir manquant", "Tank missing"),
    "manque_tout": ("Pompe et réservoir manquants", "Pump and tank missing"),
    "g_organisme": ("Maîtrise d'ouvrage des points d'eau", "Water point ownership"),
    "g_carte_points": ("Localisation des points d'eau", "Water point locations"),
    "g_coso": ("Projet COSO : forages solaires par usage", "COSO project: solar boreholes by use"),
    "g_coso_cout": ("Coût médian d'un forage COSO (M FCFA)", "Median COSO borehole cost (FCFA M)"),
    "g_fonct_table": ("Indicateurs de fonctionnalité par préfecture", "Functionality indicators by prefecture"),
    "g_classement": ("Unités les plus en retard", "Units lagging furthest behind"),
    "g_scatter": ("Population et capacité des points d'eau", "Population vs water point capacity"),
    "g_carte_pression": ("Carte de la couverture des bâtiments", "Building coverage map"),
    "g_table_pression": ("Tableau détaillé", "Detailed table"),
    "g_carte_risque": ("Zones inondables et points d'eau exposés à la pollution", "Flood zones and water points exposed to pollution"),
    "g_risque_region": ("Points d'eau exposés à la pollution par région", "Water points exposed to pollution by region"),
    "g_risque_type": ("Part des ouvrages exposés par type", "Share of exposed facilities by type"),
    "g_table_risque": ("Cantons avec le plus d'ouvrages exposés", "Cantons with most exposed facilities"),
    "g_poids": ("Pondération du score de priorité", "Priority score weights"),
    "g_carte_prio": ("Carte des priorités par canton", "Priority map by canton"),
    "g_prio_region": ("Cantons prioritaires par région", "Priority cantons by region"),
    "g_table_prio": ("Cantons prioritaires", "Priority cantons"),
    "g_params": ("Paramètres de la simulation", "Simulation parameters"),
    "g_cout_region": ("Investissement par région", "Investment by region"),
    "g_courbe": ("Population desservie selon le budget engagé", "Population served vs budget committed"),
    "g_plan": ("Cantons à traiter en priorité", "Priority cantons to address"),
    "g_couts": ("Coûts unitaires retenus et sources", "Unit costs and sources"),
    "g_reco": ("Recommandations stratégiques", "Strategic recommendations"),
    # --- parametres
    "p_w_deficit": ("Déficit de couverture des bâtiments", "Building coverage gap"),
    "p_w_pop": ("Bâtiments non couverts", "Uncovered buildings"),
    "p_w_risque": ("Exposition au risque de pollution (inondations)", "Exposure to pollution risk (flooding)"),
    "p_w_fonct": ("Ouvrages non fonctionnels", "Non-functional facilities"),
    "p_w_durable": ("Absence d'ouvrage motorisé", "No motorised facility"),
    "p_excl_lome": ("Exclure le Grand Lomé (desservi surtout par branchements TdE)",
                    "Exclude Greater Lomé (mainly served by TdE connections)"),
    "p_horizon": ("Année cible", "Target year"),
    "p_objectif": ("Objectif de desserte (%)", "Coverage target (%)"),
    "p_cap_pmh": ("Habitants par PMH", "People per handpump"),
    "p_cap_bf": ("Habitants par borne-fontaine", "People per standpipe"),
    "p_cap_pea": ("Habitants par PEA / forage solaire", "People per stand-alone post / solar borehole"),
    "p_panne": ("PMH hors service (hypothèse, %)", "Handpumps out of order (assumption, %)"),
    "p_techno": ("Technologie des nouveaux ouvrages", "Technology for new facilities"),
    "p_budget": ("Budget disponible (millions FCFA, 0 = sans limite)", "Available budget (FCFA million, 0 = no limit)"),
    "p_protect": ("Protéger les ouvrages exposés à la pollution par les crues", "Protect facilities exposed to flood pollution"),
    "p_couts_edit": ("Modifier les coûts unitaires (FCFA)", "Edit unit costs (FCFA)"),
    "tech_pmh": ("Forage + pompe manuelle", "Borehole + handpump"),
    "tech_pv": ("Forage photovoltaïque (type COSO)", "Solar borehole (COSO type)"),
    "tech_pea": ("Poste d'eau autonome", "Stand-alone water post"),
    "tech_mix": ("Mixte (50 % solaire / 50 % PMH)", "Mixed (50% solar / 50% handpump)"),
    "dl_plan": ("Télécharger le plan complet (CSV)", "Download full plan (CSV)"),
    # --- colonnes
    "c_nom": ("Nom", "Name"), "c_region": ("Région", "Region"), "c_pref": ("Préfecture", "Prefecture"),
    "c_canton": ("Canton", "Canton"), "c_pop": ("Population", "Population"),
    "c_points": ("Points d'eau", "Water points"), "c_desserte": ("Desserte (%)", "Coverage (%)"),
    "c_hab_epe": ("Hab./EPE", "People/WPE"), "c_deficit": ("Déficit EPE", "WPE deficit"),
    "c_score": ("Score", "Score"), "c_classe": ("Priorité", "Priority"),
    "c_exposes": ("Exposés", "Exposed"), "c_fri": ("FRI moyen", "Mean FRI"),
    "c_pea": ("PEA", "Posts"), "c_pea_ko": ("PEA à remettre en état", "Posts to restore"),
    "c_part": ("Part (%)", "Share (%)"), "c_cout": ("Coût (M FCFA)", "Cost (M FCFA)"),
    "c_cumul": ("Cumul (Mds FCFA)", "Cumulative (FCFA bn)"), "c_neufs": ("Neufs", "New"),
    "c_rehab": ("PEA réparés", "Posts repaired"), "c_gain": ("Bât. couverts en plus", "Bldg gained"),
    "c_ouvrage": ("Type d'ouvrage", "Facility type"), "c_cout_u": ("Coût unitaire", "Unit cost"),
    "c_fourchette": ("Fourchette", "Range"), "c_statut": ("Statut", "Status"), "c_source": ("Source", "Source"),
    "c_finance": ("Financé", "Funded"), "c_agences_ko": ("Agences TdE inachevées", "Unfinished TdE offices"),
    "mesure": ("Mesuré", "Measured"), "hypothese": ("Hypothèse", "Assumption"),
    "oui": ("Oui", "Yes"), "non": ("Non", "No"),
    # --- divers
    "unite_hab": ("hab.", "people"), "sur": ("sur", "of"),
    "no_data": ("Aucune donnée pour cette sélection", "No data for this selection"),
    "commune_map": ("Pas de contours communaux : carte affichée par canton", "No municipal boundaries: map shown by canton"),
    "norme": ("Norme", "Standard"),
    "budget_line": ("Budget disponible", "Available budget"),
    "rehab": ("Réhabilitations", "Rehabilitations"), "neufs": ("Nouveaux ouvrages", "New facilities"),
    "protect": ("Protection contre la pollution", "Pollution protection"),
    "sous_norme": ("Sous la norme", "Below standard"), "sur_norme": ("Conforme à la norme", "Meets standard"),
    "cellules_risque": ("Zones à risque élevé (1 km²)", "High-risk zones (1 km²)"),
    "points_exposes": ("Points d'eau exposés à la pollution", "Water points exposed to pollution"),
    "src_note": ("Sources : geodata.gouv.tg, opendata.gouv.tg, RGPH-5 (INSEED 2022), Projet COSO (Banque mondiale), "
                 "grille FRI 1 km, OCHA/HDX, bâtiments Google Open Buildings v3 (CC BY 4.0 / ODbL).",
                 "Sources: geodata.gouv.tg, opendata.gouv.tg, RGPH-5 census (INSEED 2022), COSO project (World Bank), "
                 "FRI 1 km grid, OCHA/HDX, Google Open Buildings v3 buildings (CC BY 4.0 / ODbL)."),
}

# libelles des categories / modalites
CAT_LABEL = {
    "PMH": ("Pompe à motricité humaine (PMH)", "Handpump (PMH)"),
    "BF": ("Borne-fontaine", "Public standpipe"),
    "PEA": ("Poste d'eau autonome (PEA)", "Stand-alone water post (PEA)"),
    "CHATEAU": ("Château d'eau / forage", "Water tower / borehole"),
    "COSO": ("Forage photovoltaïque COSO", "COSO solar borehole"),
    "DIGUE": ("Digue / petit barrage", "Dyke / small dam"),
    "BARRAGE": ("Barrage (AEP / irrigation)", "Dam (water supply / irrigation)"),
    "AGENCE": ("Agence TdE", "TdE office"),
}
GROUPE_LABEL = [("Pompes manuelles (PMH)", "Handpumps"),
                ("Réseau : bornes-fontaines, châteaux d'eau", "Network: standpipes, water towers"),
                ("Forages motorisés : PEA, COSO", "Motorised boreholes: PEA, COSO")]
MODALITE = {
    "Complet (pompe + réservoir)": "Complete (pump + tank)",
    "Incomplet : réservoir sans pompe": "Incomplete: tank without pump",
    "Incomplet : pompe sans réservoir": "Incomplete: pump without tank",
    "Non équipé (ni pompe ni réservoir)": "Not equipped (no pump, no tank)",
    "Non renseigné": "Not reported",
    "Hydraulique villageoise": "Village hydraulics",
    "TdE (Togolaise des Eaux)": "TdE (national utility)",
    "Autre": "Other", "Mixte": "Mixed",
    "Projet COSO (Banque mondiale)": "COSO project (World Bank)",
    "Faible": "Low", "Modéré": "Moderate", "Élevé": "High", "Très élevé": "Very high",
    "Non localisé": "Not located",
    "Critique": "Critical", "Élevée": "High", "Modérée": "Moderate",
    "Communautés (eau de boisson)": "Communities (drinking water)",
    "Activités maraîchères": "Market gardening",
    "Établissements scolaires": "Schools",
    "Centre communautaire": "Community centre",
    "Marchés (eau de boisson)": "Markets (drinking water)",
    "Salle de réunion": "Meeting hall",
    "Réception définitive": "Final acceptance", "Réception provisoire": "Provisional acceptance",
    "Achevé": "Completed", "Réception technique": "Technical acceptance",
    "En service": "In service", "Inachevé": "Unfinished", "En construction": "Under construction",
}


def tr(k: str, lang: str = "fr", **kw) -> str:
    v = T.get(k, (k, k))
    s = v[0] if lang == "fr" else v[1]
    return s.format(**kw) if kw else s


def cat(code: str, lang: str) -> str:
    v = CAT_LABEL.get(code, (code, code))
    return v[0] if lang == "fr" else v[1]


# Sigles : definition affichee au clic (graphiques, legendes, indicateurs, tableaux)
GLOSSAIRE = {
    "PEA": ("Poste d'eau autonome : forage équipé d'une pompe (souvent solaire), d'un réservoir et de robinets. "
            "Il est à remettre en état s'il lui manque la pompe, le réservoir ou les deux.",
            "Stand-alone water post: borehole fitted with a pump (often solar), a tank and taps. "
            "It needs restoring if the pump, the tank or both are missing."),
    "PMH": ("Pompe à motricité humaine : pompe manuelle sur forage ou puits, actionnée à la main ou au pied ; "
            "la norme nationale lui attribue 250 habitants.",
            "Handpump: manual pump on a borehole or well, operated by hand or foot; the national standard assigns it 250 people."),
    "BF": ("Borne-fontaine : point d'eau à robinets raccordé à un réseau (TdE ou adduction villageoise).",
           "Standpipe: tap stand connected to a network (TdE or village supply)."),
    "COSO": ("Projet COSO : projet de la Banque mondiale qui a construit 218 forages photovoltaïques (pompe solaire, réservoir, bornes).",
             "COSO project: World Bank project that built 218 solar boreholes (solar pump, tank, taps)."),
    "TdE": ("Togolaise des Eaux : société nationale de distribution d'eau potable en ville (réseau et branchements privés).",
            "Togolaise des Eaux: national urban water utility (network and private connections)."),
    "FRI": ("Flood Risk Index : indice de risque d'inondation sur une grille de 1 km × 1 km. Au-delà de 0,025, le point d'eau est "
            "exposé à la pollution par les crues.",
            "Flood Risk Index on a 1 km × 1 km grid. Above 0.025, the water point is exposed to flood pollution."),
    "EPE": ("Équivalent point d'eau : unité de la norme nationale, 1 EPE pour 250 habitants.",
            "Water point equivalent: unit of the national standard, 1 WPE per 250 people."),
}


def abbr(sigle: str) -> str:
    """Sigle cliquable (definition dans la fiche)."""
    return f"<span class='abbr' data-abbr='{sigle}'>{sigle}</span>"


def mod(v: str, lang: str) -> str:
    if lang == "fr" or v is None:
        return v
    return MODALITE.get(v, v)


def js_dict() -> dict:
    return {k: {"fr": v[0], "en": v[1]} for k, v in T.items()}


MOIS = {"fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
               "novembre", "décembre"],
        "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December"]}


def date_label(y: int, m: int, lang: str) -> str:
    return f"{MOIS[lang][m - 1]} {y}"


def money(v: float, lang: str) -> str:
    """Montant dans l'unite adaptee : milliards, millions ou FCFA."""
    v = float(v or 0)
    a = abs(v)
    if a >= 1e9:
        x, fr_u, en_u, dec = v / 1e9, "milliards FCFA", "billion", 1
    elif a >= 1e6:
        x, fr_u, en_u, dec = v / 1e6, "millions FCFA", "million", 0 if a >= 1e7 else 1
    else:
        x, fr_u, en_u, dec = v, "FCFA", "", 0
    num = f"{x:,.{dec}f}".replace(",", " ")
    if lang == "fr":
        return f"{num.replace('.', ',')} {fr_u}"
    return f"FCFA {num} {en_u}".strip()


def money_unit(vmax: float, lang: str) -> tuple[float, str]:
    """Diviseur et libelle d'axe adaptes au plus grand montant affiche."""
    if vmax >= 1e9:
        return 1e9, ("Mds FCFA" if lang == "fr" else "FCFA bn")
    return 1e6, ("M FCFA" if lang == "fr" else "FCFA M")


NIVEAU_LABEL = {"region": ("Région", "Region"), "prefecture": ("Préfecture", "Prefecture"),
                "commune": ("Commune", "Municipality"), "canton": ("Canton", "Canton")}
NIVEAU_PLURIEL = {"region": ("Régions", "Regions"), "prefecture": ("Préfectures", "Prefectures"),
                  "commune": ("Communes", "Municipalities"), "canton": ("Cantons", "Cantons")}
