# SignalBench : description du projet

## Contexte

Les mairies reçoivent des milliers de signalements de leurs habitants : dépôts sauvages, graffitis, lampadaires en panne, trottoirs abîmés. À Paris, l'application **Dans Ma Rue** en recueille plusieurs dizaines de milliers par mois. Un chatbot pourrait les trier, les orienter vers le bon service et répondre immédiatement au riverain.

Mais quel modèle d'IA choisir ? Une mairie veut :
- des réponses **justes** (bonne catégorie, bon service) ;
- des réponses **correctes** envers le riverain, sans promesse inventée ;
- garder la **maîtrise de ses données** (hébergement local, souveraineté) ;
- maîtriser ses **coûts**.

Les comparatifs publics de LLM mesurent des tâches génériques, souvent en anglais. **Aucun ne mesure la tâche précise d'une mairie, en français.** C'est ce que fait SignalBench.

## Ce que fait le chatbot évalué

Pour chaque message d'un riverain, le chatbot :
1. **classe** le signalement parmi les catégories officielles ;
2. l'**oriente** vers le bon service, avec un niveau d'urgence ;
3. **rédige** une réponse polie qui reformule le problème ;
4. **annonce** le service et le délai de traitement.

Le LLM s'occupe des étapes 1 à 3. Le service et le délai annoncés (étape 4) viennent d'un **référentiel fixé par la mairie** : le LLM ne les invente jamais.

## Les modèles comparés

| Rôle | Modèle | Pourquoi |
|---|---|---|
| Comparé | **Mistral Small 3.2** (Mistral AI, 24B) | Le candidat souverain, éditeur français |
| Comparé | **gpt-oss 20B** (OpenAI) | Le modèle qui raisonne avant de répondre |
| Comparé | **Gemma 4 12B** (Google) | Le compromis taille / qualité |
| Comparé | **Llama 3.1 8B** (Meta) | Le petit modèle de référence |
| Entraîné par l'équipe | **CamemBERT** (Inria, 110M) | Un spécialiste du tri, bien plus petit et plus rapide |
| Générateur | Qwen 3.5 9B | Écrit les messages d'habitants |
| Juge | Qwen 3.6 27B | Note la qualité des réponses |

Tous tournent **en local** sur un MacBook Pro M2 Max (32 Go) avec Ollama : aucune donnée ne quitte la machine, aucun coût par appel.

## Les données

- **Signalements réels** : Dans Ma Rue 2026 (début 2025 à aujourd'hui, environ 1,7 million de lignes), avec la vraie catégorie, le vrai service et la rue.
- **Messages d'habitants** : le jeu ouvert ne contient pas le texte écrit par les riverains. Des messages réalistes sont **générés** à partir des signalements réels, en variant la longueur et le ton.
- **Deux jeux séparés** : 300 messages de test (pour évaluer tous les modèles) et environ 2 000 messages d'entraînement (pour CamemBERT).

## Ce qu'on mesure

| Critère | Mesure |
|---|---|
| Justesse du classement | Précision, **F1 macro**, matrice de confusion |
| Justesse du routage | Précision par service, comparée au plafond atteignable |
| Fiabilité du format | Part de réponses JSON valides, de catégories inventées |
| Robustesse | Justesse selon la longueur et le ton du message |
| Qualité de la réponse | Note du LLM juge (politesse, fidélité, sobriété, clarté), vérifiée à la main |
| Rapidité | Temps de réponse par message |
| Bonus : coût | Coût estimé via une API, par signalement bien traité |

## Gouvernance des données

- Données ouvertes sous licence ODbL, source citée.
- Numéros de rue retirés des messages (seul le nom de la rue est gardé).
- Sous-catégories internes aux services retirées et documentées.
- Messages générés par un modèle d'une autre famille que les modèles comparés.
- Délais annoncés issus d'un référentiel, jamais inventés par le LLM.
- Modèles hébergés en local : aucune donnée envoyée à un tiers.
- Transparence : le chatbot doit indiquer qu'il s'agit d'une IA (AI Act).

## Limites assumées

- Les messages sont synthétiques : les scores sur de vrais messages seraient probablement un peu plus bas.
- L'urgence n'est pas publiée dans les données ouvertes : elle n'est évaluée qu'à la main, sur un échantillon.
- Les délais du référentiel sont des exemples à faire valider par une mairie.

## Pistes pour une version 2

RAG sur les documents de la mairie, analyse des photos jointes aux signalements, prédiction des délais réels à partir des dates de clôture (voir `docs/archives/fiches/options_v2_rag_photos.pdf`).
