# Livrables du projet

> Liste de travail du projet. À aligner avec le référentiel officiel de la certification Architecte en IA de Jedha.

## 1. Pipeline de données (ETL)
- Notebook `01_etl_signalements.ipynb` : chargement, nettoyage, dédoublonnage et export Parquet des signalements 2024 à 2026.
- Contrôles qualité documentés.

## 2. Jeu de test
- Tirage équilibré d'environ 300 signalements réels (toutes catégories représentées).
- Messages d'habitants générés et relus à la main sur un échantillon.

## 3. Banc d'essai et journal d'appels
- Script de collecte via OpenRouter, sur 5 à 6 LLM.
- Base PostgreSQL du journal d'appels (`sql/ia_price_schema.sql`).
- Table de prix versionnée.

## 4. Analyse exploratoire
- Verbosité des modèles, coût réel par rapport au prix affiché.
- Taux de bonne classification et de bon routage par LLM.

## 5. Modèle de coût
- Cible : log(tokens de sortie).
- Comparaison : moyenne de référence, régression linéaire, XGBoost ou LightGBM.
- Découpage par signalement (GroupKFold), suivi des essais dans MLflow.
- Explication par SHAP, fourchette de prédiction (régression par quantiles).

## 6. Modèle de fiabilité (option)
- Classification : le LLM classe-t-il correctement le signalement ?

## 7. Mise en production
- API FastAPI qui renvoie le coût mensuel prédit et la recommandation.
- Conteneur Docker, surveillance de la dérive entre coût prédit et coût réel.

## 8. Dossier de gouvernance et soutenance
- Registre des traitements, règles d'anonymisation, licence ODbL.
- Fiche descriptive du modèle (objectif, données, limites, performances).
- Schéma d'architecture, preuve finale (mois jamais vu : coût prédit contre coût réel), présentation au jury.
