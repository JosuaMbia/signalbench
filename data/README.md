# data/

| Dossier | Contenu | Sur GitHub ? | Créé par |
|---|---|---|---|
| `raw/` | `dans-ma-rue-2026.csv`, téléchargé sur data.gouv.fr | Non (trop gros) | vous, à la main |
| `processed/` | `signalements_2026.parquet` : signalements nettoyés | Non (recréé) | notebook, étape 1 |
| `reference/` | `grille.json` (catégories, services), `fiches_services.md`, `referentiel_services.csv` (délais) | Oui | notebook, étape 2 (+ délais à la main) |
| `benchmark/` | messages générés, journal des réponses des LLM, notes du juge, relectures | Oui (partagé) | notebook, étapes 3 à 6 |

## Récupérer le CSV brut

1. data.gouv.fr, jeu **« Dans Ma Rue - Anomalies signalées »** (Ville de Paris).
2. Télécharger le CSV 2026 (il couvre début 2025 à aujourd'hui).
3. L'enregistrer sous `data/raw/dans-ma-rue-2026.csv`.

Licence ODbL : citer la source ; toute base dérivée republiée l'est sous la même licence.

## Pourquoi `benchmark/` est sur GitHub

Générer les messages et interroger les LLM prend plusieurs heures. Une seule personne le fait ; les fichiers (quelques Mo) sont partagés, et toute l'équipe travaille sur **les mêmes données**.
