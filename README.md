# HydroDecision Togo : aide à la décision pour l'accès à l'eau potable

*HydroDecision Togo, decision support for drinking water access*

Application **Shiny for Python**, bilingue (**français / anglais**), avec un thème **clair / sombre**.
Elle dresse un diagnostic de l'accès à l'eau potable au Togo et propose des recommandations chiffrées
pour prioriser les nouveaux ouvrages et l'entretien du parc.

## Démarrage

```bash
python -m venv .venv
source .venv/bin/activate            # Windows : .venv\Scripts\activate
pip install -r requirements.txt
shiny run app.py                     # http://127.0.0.1:8000
```

Les données sont **pré-calculées** (`data/processed`, environ 1,4 Mo de fichiers parquet et json) : l'application
démarre en moins d'une seconde et chaque interaction se calcule en quelques millisecondes.

Pour régénérer les données traitées à partir des fichiers bruts (`data/raw`) :

```bash
python data_prep.py
python prep_batiments.py
python prep_recommandations.py
```

`prep_batiments.py` télécharge au premier lancement les bâtiments **Google Open Buildings v3** qui couvrent le Togo
(environ 1,5 Go lus en flux, cache local `data/raw/open_buildings_togo.parquet`, non versionné).

Les fonds de carte (Clair, Sombre, Satellite, OSM) se chargent depuis internet et **ne demandent aucune clé API**
(CARTO GL, Esri World Imagery, OpenStreetMap). L'option **Sans fond** fonctionne hors ligne. Pour changer le fond
proposé par défaut : variable d'environnement `HYDRO_FOND=clair|sombre|sat|osm|aucun`.

## Onglets

| Onglet | Objectif du document « Le problème » | Contenu |
|---|---|---|
| **Accueil** | Synthèse | Bâtiments recensés, points d'eau, **part des bâtiments couverts**, bâtiments non couverts, cantons critiques ; couverture par territoire, composition du parc, carte |
| **État du parc & fonctionnalité** | Obj. 1 et 2 | Carte des points d'eau, types par région, **PEA à remettre en état** (alerte, état par territoire, équipement manquant), maîtrise d'ouvrage, **projet COSO** (usages, coûts réels) |
| **Couverture des bâtiments** | Obj. 3 | Part des bâtiments couverts, bâtiments non couverts, distance moyenne au point d'eau, bâtiments par point d'eau ; région, préfecture, commune ou canton |
| **Inondation et pollution** | Obj. 4 | Grille de risque d'inondation (FRI, 1 km) croisée avec les ouvrages : l'inondation est traitée comme un **facteur de pollution des points d'eau** ; points d'eau exposés à la pollution par région |
| **Priorités territoriales** | Régions et cantons prioritaires | Score de priorité pondérable (5 critères), carte et classement des cantons |
| **Recommandations** | Obj. 5 | Page **figée**, calculée à l'avance : 3 budgets (10, 30, 50 milliards FCFA) et le besoin total, échéances 2028 et 2030 ; réparer les PEA, construire forages solaires et pompes manuelles là où les bâtiments ne sont pas couverts, protéger contre la pollution par les crues, entretenir ; comparaison des scénarios, cantons à traiter, hypothèses et coûts. Un bouton « Recommandations » y mène depuis chaque onglet |

Chaque onglet a un bouton **Détails** : contexte, méthode, constats calculés en direct et limites.
Le bandeau du ministère reste **figé** en haut de l'écran. Le bouton **Filtres** du bandeau (après la langue et le thème)
ouvre le panneau **Région / Préfecture / Commune** (listes liées) et **date d'estimation**, qui s'appliquent à tous
les onglets ; un point orange signale un filtre actif. Un maire peut ainsi consulter le besoin de sa commune.

Les graphiques utilisent **Highcharts** (anneaux, camemberts, barres) : un clic sur une modalité de la légende la masque,
et un clic sur un élément (barre, part d'anneau, territoire de la carte) affiche une courte fiche de commentaire chiffré
(module `notes.py`), placée à côté du graphique sans en cacher les libellés.
Les cartes restent en Plotly (MapLibre) et ne peuvent pas être déplacées au-delà des environs du Togo.

> **Licence Highcharts :** gratuite pour un usage personnel, scolaire ou non commercial. Un déploiement officiel par
> un ministère ou un organisme peut nécessiter une licence (www.highcharts.com/license).

## Normes retenues

- **Norme nationale :** 1 équivalent point d'eau (EPE) = **250 habitants**, 20 L/jour/habitant en milieu rural.
- **Capacité par type d'ouvrage (250 à 500 habitants)**, réglable dans la simulation :
  pompe à motricité humaine = 250 ; borne-fontaine, PEA, forage solaire, château d'eau = 500 (soit 2 EPE).
- **Repères internationaux :** OMS/UNICEF (ODD 6.1), point amélioré à 30 min maximum aller-retour ;
  Sphere, 250 pers./robinet, 500 pers./pompe manuelle, 500 m maximum.
- **Population :** **estimation au mois près** à partir du RGPH-5 (novembre 2022) et d'une croissance de 2,3 %/an (taux d'accroissement annuel moyen 2010-2022, INSEED, RGPH-5)
  appliquée au nombre de mois écoulés. Par défaut, le mois en cours : l'estimation se met à jour seule chaque mois.
  Le panneau Filtres permet de choisir une autre date (de novembre 2022 au mois en cours). La simulation estime
  la population à la fin de l'année cible.

## Coûts unitaires (FCFA), modifiables dans l'application

| Ouvrage | Coût | Statut | Source |
|---|---|---|---|
| Forage photovoltaïque (construction) | 16,7 M | **Mesuré** | Médiane des contrats réels COSO (Banque mondiale) |
| Réhabilitation forage solaire + château | 14,2 M | **Mesuré** | Contrats COSO de réhabilitation |
| Fonds d'entretien annuel / ouvrage | 0,25 M | **Mesuré** | Projet COSO |
| Forage neuf équipé PMH | 10 M | Hypothèse | À valider (DGEA/DHAB, bordereaux PASSCO, PNDE) |
| Réhabilitation PMH | 2 M | Hypothèse | À valider |
| Poste d'eau autonome (mini-AEP solaire) | 45 M | Hypothèse | À valider |
| Remise en service d'un PEA incomplet | 10 M | Hypothèse | À valider |
| Borne-fontaine (extension réseau TdE) | 2,5 M | Hypothèse | À valider |
| Protection contre la pollution par les crues | 1,5 M | Hypothèse | À valider |

Taux de panne des PMH (hypothèse réglable) : **25 %** par défaut, d'après la revue Foster et al. (2019) pour
l'Afrique subsaharienne ; l'estimation plus ancienne de RWSN (2010) est de 36 %.

## Accès à l'eau par bâtiment (`prep_batiments.py`)

- **Donnée externe :** Google Open Buildings v3 (Google Research, 2023), version « points » : centre, surface et
  confiance de chaque bâtiment détecté sur image satellite. Licence CC BY 4.0 et ODbL v1.0,
  <https://sites.research.google/open-buildings/>.
- **Bâtiments retenus :** confiance ≥ 0,70 (environ 85 % de détections justes) et surface ≥ 20 m².
- **Ville ou zone rurale :** cellules de 1 km² d'au moins 300 bâtiments, contiguës, formant une agglomération d'au moins
  3 000 bâtiments (adaptation du « degré d'urbanisation » des Nations unies).
- **Bâtiment couvert :** point d'eau potable fonctionnel à 500 m au plus en ville, 1 km au plus en zone rurale.
- **Indicateurs :** part des bâtiments couverts, bâtiments non couverts, distance moyenne au point d'eau fonctionnel le
  plus proche, bâtiments par point d'eau fonctionnel. Les comptes s'additionnent du canton à la région.
- **Quartiers sans contour** (Grand Lomé surtout) : les bâtiments de la préfecture situés hors des cantons cartographiés
  leur sont répartis au prorata de la population (valeurs estimées).
- **Score de priorité :** les critères « déficit » et « non couverts » reposent sur les bâtiments.

## Traitement des données (`data_prep.py`)

- **Fichiers redondants :** les exports en double (PMH ×2, digues ×2) et les sous-ensembles (bornes TdE et
  Hydraulique villageoise, châteaux TdE, déjà contenus dans les fichiers globaux) sont écartés.
- **Doublons :** 429 PMH, 36 PEA et 2 bornes-fontaines ayant le même point GPS et la même localité sont supprimés.
- **Modalités harmonisées :**
  - `{Utilise}` devient « En service » ;
  - `Nsp`, `Nsp ` (avec espace final), `N/a`, `Néant` deviennent « Non renseigné » ;
  - `TDE` et `TdE` sont fusionnés ; `autre` devient « Autre » ;
  - le type de PEA est recodé en **état d'équipement**.
- **Population :** le fichier RGPH est lu de façon hiérarchique (région, préfecture, commune, canton), avec ces corrections :
  - numéros de commune dupliqués (AMOU 2, EST-MONO 1) ;
  - libellé erroné « TOTOAL AVE » ;
  - agrégat « DAGL » (Grand Lomé) écarté.
- **Territoires :** les noms sont normalisés (accents, tirets, `_`, `/`), puis appariés par nom exact, puis approché
  au sein de la préfecture, puis par position GPS. Résultat : 98,8 % des ouvrages rattachés à un canton.
- **COSO :**
  - coordonnées nulles (0,0) remplacées par le centre du canton ;
  - profondeurs et débits aberrants écartés ;
  - forages à usage maraîcher ou scolaire non comptés comme points d'eau communautaires.
- **Inondation :** chaque ouvrage reçoit l'indice de sa cellule de 1 km. Classes par seuils naturels
  (faible < 0,015 ≤ modéré < 0,025 ≤ élevé < 0,06 ≤ très élevé) : la distribution est bimodale. Un point d'eau en risque
  élevé ou très élevé est dit **exposé à la pollution par les crues**.
- **COSO :** l'unique forage « Salle de réunion » est regroupé avec les centres communautaires.

Le journal complet du traitement est enregistré dans `data/processed/meta.json`.

## Limites

- Les inventaires PMH et bornes-fontaines **ne contiennent aucun statut de panne** : la fonctionnalité est estimée
  (état des PEA, taux de panne réglable).
- Le taux de desserte est **théorique** (capacité normative ÷ population). Le **Grand Lomé** est sous-estimé car les
  branchements privés TdE ne figurent pas dans les données ; il est exclu par défaut des priorités et de la simulation.

## Structure

```
hydrodecision_togo/
├── app.py            # interface + serveur Shiny
├── data.py           # chargement, agrégations, score de priorité, simulation
├── charts.py         # graphiques Highcharts (thème clair / sombre)
├── maps.py           # cartes Plotly / MapLibre
├── report.py         # textes des recommandations et coûts unitaires
├── details.py        # contenu des fenêtres « Détails » (FR / EN)
├── i18n.py           # traductions
├── config.py         # ministère, normes, coûts unitaires, palette
├── data_prep.py      # pipeline de traitement (données brutes -> parquet)
├── prep_batiments.py # accès par bâtiment (Google Open Buildings v3)
├── prep_recommandations.py # recommandations figées (scénarios de budget et d'échéance)
├── data/raw/         # données sources (inventaires, RGPH, COSO, grille FRI, limites)
├── data/processed/   # données prêtes pour l'application
└── www/              # styles.css, app.js, plotly.min.js, hc/ (Highcharts), logos
```

Le nom du ministère et les autres paramètres se modifient dans `config.py`.

## Déploiement sur shinyapps.io

Le paquet envoyé pèse environ 7 Mo : les données brutes et le script de traitement sont exclus, car l'application
n'utilise que `data/processed`. Elle occupe environ 300 Mo de mémoire, ce qui convient à l'offre gratuite (1 Go).

**1. Python 3.11** (version fixée par le fichier `.python-version`). Sous Windows, installez-le depuis python.org, puis :

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt rsconnect-python
```

macOS / Linux : `python3.11 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt rsconnect-python`

**2. Relier votre compte** (une seule fois) : sur shinyapps.io, menu *Account > Tokens > Show > Show secret*,
copiez la commande proposée, puis exécutez-la. Elle a cette forme :

```bash
rsconnect add --account <compte> --name <compte> --token <TOKEN> --secret <SECRET>
```

**3. Déployer** depuis le dossier du projet (remplacez `<compte>` par votre nom de compte) :

```bash
rsconnect deploy shiny . --name <compte> --title hydrodecision-togo --exclude "data/raw/**" --exclude "data_prep.py" --exclude "prep_batiments.py" --exclude "prep_recommandations.py" --exclude "requirements-prep.txt" --exclude "README.md"
```

L'application est alors en ligne à l'adresse `https://<compte>.shinyapps.io/hydrodecision-togo/`.
Pour une mise à jour, relancez la même commande : la même adresse est conservée.

**En cas de problème :** les journaux se trouvent sur shinyapps.io, dans *Applications > hydrodecision-togo > Logs*.

Sources : geodata.gouv.tg, opendata.gouv.tg, RGPH-5 (INSEED 2022), Projet COSO (Banque mondiale),
grille FRI 1 km, OCHA/HDX (limites administratives), Google Open Buildings v3 (bâtiments, CC BY 4.0 / ODbL).
