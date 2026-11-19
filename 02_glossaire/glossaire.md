# Glossaire

À garder sous la main pendant tout le projet.

## IA générative et coûts

| Terme | Définition |
|---|---|
| **LLM** | *Large Language Model*, grand modèle de langage (Mistral, Claude, GPT…). Il génère du texte à partir d'une consigne. |
| **Token** | Unité de texte facturée par les LLM, environ 1,3 token par mot en français. |
| **Tokens d'entrée** | Texte envoyé au LLM : consigne + message + documents ajoutés. Connus avant l'appel. |
| **Tokens de sortie** | Texte produit par le LLM. Inconnus avant l'appel, souvent plus chers : c'est la cible du modèle. |
| **Tokens de raisonnement** | Tokens de « réflexion » de certains modèles, facturés mais invisibles dans la réponse. |
| **Prix au million de tokens** | Unité de tarification des LLM, différente pour l'entrée et la sortie. |
| **Verbosité** | Tendance d'un modèle à produire de longues réponses. Un modèle bavard peut coûter plus cher qu'un modèle au prix affiché plus élevé. |
| **Coût par tâche réussie** | Coût total divisé par le nombre de tâches bien traitées. L'indicateur clé du projet. |
| **RAG** | *Retrieval-Augmented Generation* : on ajoute des documents à la consigne pour que le LLM s'appuie dessus. Augmente les tokens d'entrée. |
| **Consigne (prompt)** | Instruction envoyée au LLM. |
| **LLM juge** | LLM utilisé pour noter la qualité des réponses d'autres LLM. |
| **OpenRouter** | Service qui donne accès à des centaines de LLM avec une seule clé d'API. |
| **Auto-hébergement** | Faire tourner un modèle à poids ouverts sur ses propres serveurs au lieu de payer à l'appel. |
| **Souveraineté** | Maîtrise du lieu d'hébergement et de traitement des données (en France ou en Europe). |

## Données

| Terme | Définition |
|---|---|
| **ETL** | *Extract, Transform, Load* : extraire les données brutes, les nettoyer, les enregistrer. |
| **Données brutes** | Fichiers d'origine, jamais modifiés (dossier `src/`). |
| **Parquet** | Format de fichier en colonnes, compressé, beaucoup plus rapide à relire que le CSV. |
| **Dédoublonnage** | Suppression des lignes présentes plusieurs fois (ici, un même signalement dans deux fichiers annuels). |
| **Vérité terrain** | La bonne réponse connue (la vraie catégorie, le vrai service) qui permet de vérifier un modèle. |
| **Déséquilibre des classes** | Certaines catégories sont beaucoup plus fréquentes que d'autres (40 % d'objets abandonnés contre 0,6 % pour l'eau). |
| **Tirage stratifié** | Échantillon qui respecte ou rééquilibre la part de chaque catégorie. |
| **Données synthétiques** | Données générées (ici les messages d'habitants) à partir de données réelles. |
| **Anonymisation** | Suppression des informations qui permettent d'identifier une personne (adresse exacte, nom). |
| **ODbL** | Licence des données ouvertes de Paris : citer la source, partager les bases dérivées sous la même licence. |

## Machine learning

| Terme | Définition |
|---|---|
| **Cible (y)** | Ce que le modèle apprend à prédire : ici log(tokens de sortie). |
| **Variables (X)** | Informations utilisées pour prédire : modèle, longueur du message, consigne, format… |
| **Transformation logarithmique** | Appliquer log à la cible pour réduire l'effet des valeurs très grandes. |
| **Régression** | Prédire un nombre (tokens de sortie). |
| **Classification** | Prédire une catégorie ou un oui/non (bonne catégorie ou non). |
| **Modèle de référence** | Modèle très simple (une moyenne) que tout vrai modèle doit battre. |
| **XGBoost / LightGBM** | Algorithmes de *gradient boosting*, très performants sur des données en tableau. |
| **GroupKFold** | Validation croisée où toutes les lignes d'un même signalement restent ensemble, pour éviter que le modèle soit testé sur un message déjà vu. |
| **Fuite de données** | Quand une information du jeu de test se retrouve dans l'entraînement : les scores sont alors trop optimistes. |
| **Régression par quantiles** | Prédire une fourchette (bas et haut) plutôt qu'une seule valeur. |
| **SHAP** | Méthode qui montre l'influence de chaque variable sur une prédiction. |
| **MLflow** | Outil qui enregistre chaque essai de modèle : paramètres, scores, versions. |
| **Dérive** | Le comportement réel s'éloigne de ce que le modèle a appris (par exemple après une nouvelle version d'un LLM). |

## Services de la Ville de Paris (routage)

Détail complet, avec ce que chaque service traite dans les données : [`services_dans_ma_rue.pdf`](services_dans_ma_rue.pdf).

| Sigle | Signification |
|---|---|
| **DPE-STPP-DT** | Direction de la Propreté et de l'Eau. STPP : vraisemblablement le service technique de la propreté ; DT : probablement ses divisions territoriales (non confirmé). |
| **graffitis** | Service d'enlèvement des graffitis. |
| **Ramen** | Service de collecte des encombrants. Absent après 2024 (repris par DPE-STPP-DT) : regroupé avec DPE-STPP-DT dans le projet. |
| **DVD** | Direction de la Voirie et des Déplacements. |
| **SMEP** | Nom complet non trouvé ; traite presque uniquement le mobilier urbain. |
| **DPMP** | Direction de la Police municipale et de la Prévention. |
| **CIELIS** | Marché de l'éclairage public et de la signalisation lumineuse (Citelum et Eiffage). |
| **DEVE** | Direction des Espaces Verts et de l'Environnement. |
| **Autre service** | Regroupement des petits services et partenaires (La Poste, Enedis, GRDF, JCDecaux…). |

## Architecture

| Terme | Définition |
|---|---|
| **Journal d'appels** | Table qui enregistre chaque appel à un LLM : une ligne par appel. Jeu d'entraînement du modèle de coût. |
| **Table de prix versionnée** | Historique des prix avec leurs dates de validité, pour recalculer un coût passé. |
| **API** | Interface qui permet à un programme d'interroger le modèle (ici avec FastAPI). |
| **Docker** | Outil qui emballe l'application et ses dépendances pour qu'elle tourne partout de la même façon. |
| **DDL** | *Data Definition Language* : instructions SQL qui créent les tables (`CREATE TABLE`). |
