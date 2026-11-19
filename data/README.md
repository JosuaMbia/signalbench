# data/

Données nettoyées, **créées automatiquement par les notebooks**. Ne rien y mettre à la main.

| Fichier | Créé par | Contenu |
|---|---|---|
| `signalements_clean.parquet` | `03_notebooks/01_etl_signalements.ipynb` | Signalements d'habitants 2024 à 2026, nettoyés et dédoublonnés |

Ces fichiers peuvent être supprimés à tout moment : il suffit de relancer les notebooks pour les recréer à partir de `src/`.

Si le projet est publié sur GitHub, ajouter `data/` et `src/` au fichier `.gitignore` : les fichiers sont trop volumineux pour GitHub.
