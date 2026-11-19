# src/ : données brutes

Les fichiers CSV ne sont **pas sur GitHub** : ils pèsent entre 340 et 590 Mo, au-delà de la limite de 100 Mo par fichier.

## Comment les récupérer

1. Aller sur la page du jeu **Dans Ma Rue - Anomalies signalées** sur data.gouv.fr (Ville de Paris) :
   https://www.data.gouv.fr/datasets/dans-ma-rue-anomalies-signalees
2. Télécharger les fichiers annuels au format CSV.
3. Les placer dans ce dossier `src/` avec exactement ces noms :

```
src/
├── dans-ma-rue 2024.csv
├── dans-ma-rue 2025.csv
└── dans-ma-rue 2026.csv
```

4. Lancer `03_notebooks/01_etl_signalements.ipynb` : il crée les données nettoyées dans `data/`.

Format attendu : séparateur `;`, encodage UTF-8, colonnes `id_dmr;type;soustype;adresse;code_postal;ville;arrondissement;datedecl;anneedecl;moisdecl;numero;prefixe;intervenant;conseilquartier;X;Y`.

Licence : ODbL (citer la source Ville de Paris, partager les bases dérivées sous la même licence).

Ces fichiers ne doivent jamais être modifiés : toute transformation se fait dans les notebooks.
