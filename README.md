# IA Price : comparateur de coûts IA pour les mairies

Projet de certification **Architecte en IA** (Jedha).

Un outil qui prédit ce que coûtera un chatbot de traitement des signalements d'habitants, et qui recommande le LLM le moins cher qui reste fiable. Les données de référence sont les signalements réels de l'application **Dans Ma Rue** de la Ville de Paris.

## Arborescence

```
IA price/
│
├── README.md                          # Ce fichier : présentation et arborescence
│
├── 01_enonce/                         # À lire en premier
│   ├── projet_fr.md                   #    Description complète du projet (français)
│   ├── projet_en.md                   #    Full project description (english)
│   ├── livrables.md                   #    Détail des livrables attendus
│   └── fiches/                        #    Fiches de synthèse en PDF à partager
│
├── 02_glossaire/
│   ├── glossaire.md                   # Tous les concepts du projet (à garder sous la main)
│   └── services_dans_ma_rue.pdf       # Les services cibles du routage : ce qu'ils sont, ce qu'ils traitent
│
├── 03_notebooks/                      # Le travail, dans l'ordre
│   ├── 01_etl_signalements.ipynb      #    Nettoyage et assemblage des 3 années
│   └── 02_jeu_de_test.ipynb           #    Tirage équilibré et messages d'habitants
│
├── data/                              # Données nettoyées, créées par les notebooks
│   └── README.md
│
├── diagrams/
│   ├── png/                           # Schémas exportés en image
│   └── pdf/                           # Schémas en PDF
│
├── sql/
│   └── ia_price_schema.sql            # DDL PostgreSQL (CREATE TABLE) du journal d'appels
│
└── src/                               # Données brutes, jamais modifiées
    ├── dans-ma-rue 2024.csv
    ├── dans-ma-rue 2025.csv
    └── dans-ma-rue 2026.csv
```

## Ordre de lecture

1. `01_enonce/projet_fr.md` pour comprendre le projet
2. `02_glossaire/glossaire.md` en cas de doute sur un terme
3. `diagrams/png/schema_projet.png` pour la vue d'ensemble
4. Les notebooks de `03_notebooks/`, dans l'ordre de leur numéro

## Avancement

| Étape | Notebook | Statut |
|---|---|---|
| 1. ETL des signalements | `01_etl_signalements.ipynb` | Fait |
| 2. Jeu de test et messages d'habitants | `02_jeu_de_test.ipynb` | À faire |
| 3. Collecte des appels aux LLM | `03_collecte_appels.ipynb` | À faire |
| 4. Exploration du journal d'appels | `04_exploration.ipynb` | À faire |
| 5. Modèle de coût | `05_modele_cout.ipynb` | À faire |
| 6. Modèle de fiabilité (option) | `06_modele_fiabilite.ipynb` | À faire |
| 7. Résultat et preuve finale | `07_resultats.ipynb` | À faire |

## Source des données

Ville de Paris, *Dans Ma Rue - Anomalies signalées*, publié sur data.gouv.fr sous licence **ODbL** (Open Database License) : la source doit être citée, et toute base dérivée republiée doit l'être sous la même licence.
