# Carte « Agressions armées et cyberattaques dans le monde » — L'Heure H

Carte du monde interactive qui se met à jour toute seule, gratuitement, via une
GitHub Action. Pensée pour être intégrée dans une page de **heure.com** avec un
simple `<iframe>`.

## Comment ça marche

- **La page** (`index.html`) affiche la carte et charge `data.json` et `world.json`.
- **`build.py`** régénère `data.json` à partir :
  - du **flux public ShadowBroker** (agressions, affrontements, serveurs
    malveillants, pannes internet, failles CISA) — sans aucune clé ;
  - des **CSV publiés** de la feuille Google (cyberattaques + incidents L'Heure H),
    seulement si les URL sont configurées (voir plus bas). Sinon, ces deux couches
    gardent leur dernière valeur.
- **La GitHub Action** (`.github/workflows/refresh.yml`) relance `build.py` trois
  fois par jour et publie `data.json` s'il a changé. C'est gratuit.

## Mise en ligne (une seule fois)

1. **Activer GitHub Pages** : Settings → Pages → *Build and deployment* →
   *Deploy from a branch* → branche `main`, dossier `/ (root)` → Save.
   La carte sera alors servie à `https://<utilisateur>.github.io/<dépôt>/`.
2. **Intégrer sur heure.com** : coller dans une page :
   ```html
   <iframe src="https://<utilisateur>.github.io/<dépôt>/"
           style="width:100%;height:760px;border:0" loading="lazy"
           title="Carte agressions armées et cyberattaques"></iframe>
   ```

## Couches « cyberattaques » et « incidents » en direct (optionnel)

Pour que ces deux couches se rafraîchissent aussi automatiquement, publier deux
plages de la feuille en CSV, puis enregistrer les adresses comme variables du dépôt.

1. Dans la feuille Google : **Fichier → Partager → Publier sur le Web** →
   choisir l'onglet voulu → format **CSV** → Publier. Copier l'adresse obtenue.
   - une pour l'onglet des articles récents (cyberattaques) ;
   - une pour l'onglet **Incidents**.
2. Dans GitHub : Settings → Secrets and variables → **Actions** → onglet
   **Variables** → New repository variable :
   - `CYBER_CSV_URL` = l'adresse CSV des articles ;
   - `INCIDENTS_CSV_URL` = l'adresse CSV des incidents.
3. Lancer une fois l'Action à la main (onglet **Actions** → *Run workflow*).

Tant que ces variables sont vides, tout le reste fonctionne : seules les couches
cyber/incidents restent figées à leur dernière version.

## Rafraîchir à la main

Onglet **Actions** → *Rafraichir les donnees de la carte* → **Run workflow**.
