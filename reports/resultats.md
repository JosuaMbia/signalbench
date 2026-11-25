# Résultats et recommandation

Chiffres issus du notebook `notebooks/signalbench_pas_a_pas.ipynb` (exécution du 25 novembre 2026, Mac M2 Max, 32 Go).
Données : Dans Ma Rue, Ville de Paris, fichier 2026 (signalements du 01/01/2025 au 13/08/2026).

## 0. Le cadre de l'évaluation

| Élément | Valeur |
|---|---|
| Signalements d'habitants conservés | 1 569 829 (après retrait des doublons et des sous-catégories internes) |
| Volume mensuel moyen | 78 491 signalements |
| Catégories à reconnaître | 10 |
| Services de destination | 8 services principaux + « Autre service » (95,1 % des signalements) |
| Messages de test | 284 (300 générés, 11 exclus pour fuite du libellé, 5 rejetés à la relecture) |
| Messages d'entraînement | 1 953 (2 000 générés, 47 exclus pour fuite du libellé) |
| Générateur des messages | Qwen 3.5 9B, sans réflexion (`think=False`), température 0,9 |
| Réalisme des messages (relecture humaine de 30) | 83 % jugés crédibles |

Les messages sont écrits par un LLM à partir de **vrais signalements** (vraie catégorie, vrai service, vraie rue, vrais volumes), avec trois longueurs (courte, moyenne, longue) et trois tons (neutre, poli, énervé).

## 1. Justesse du classement et du routage (4 LLM locaux, Ollama)

| Modèle | Précision catégorie | F1 macro catégorie | Précision service | JSON valide | Latence médiane |
|---|---|---|---|---|---|
| Mistral Small 3.2 (24B) | 88,7 % | **0,878** | 63,7 % | 100 % | 4,8 s |
| Gemma 4 (version par défaut d'Ollama) | 88,0 % | 0,797 | 69,4 % | 100 % | 8,0 s |
| gpt-oss 20B | 84,2 % | 0,772 | **70,8 %** | 99,3 % | 5,5 s |
| Llama 3.1 8B | 62,3 % | 0,592 | 68,0 % | 100 % | **1,7 s** |

**Plafond de précision du routage : 98,2 %.** Dans les données réelles, une sous-catégorie donnée part au même service dans 98,2 % des cas : c'est le meilleur score de routage possible.

Lecture :
- Mistral Small 3.2 classe le mieux la catégorie ; Llama 3.1 8B est le plus rapide mais nettement moins juste.
- **Le routage vers le service est le point faible des LLM** (64 à 71 %, loin du plafond). Même quand la catégorie est juste, ils se trompent de service environ une fois sur trois. Les confusions principales : propreté (DPE-STPP-DT) et voirie (DVD) envoyées vers le mobilier urbain (SMEP), « Autre service » envoyé vers SMEP ou la police municipale (DPMP-SCOP). Les fiches des services données en contexte ne suffisent pas à les distinguer.

## 2. Qualité des réponses au riverain (LLM juge, vérifié à la main)

Juge : Qwen 3.6 27B (non comparé), 40 réponses notées par modèle, de 1 à 5.

| Modèle | Politesse | Fidélité | Sobriété | Clarté | Moyenne |
|---|---|---|---|---|---|
| Mistral Small 3.2 | 5,00 | 5,00 | 5,00 | 5,00 | **5,00** |
| Gemma 4 | 5,00 | 4,97 | 5,00 | 4,97 | 4,98 |
| Llama 3.1 8B | 5,00 | 4,90 | 4,85 | 5,00 | 4,94 |
| gpt-oss 20B | 5,00 | 4,97 | 4,80 | 4,95 | 4,93 |

**Vérification humaine (20 réponses) :** même note que le juge dans 15 cas sur 20 ; corrélation de Spearman de 0,40. Ce chiffre modeste vient d'un effet plafond : presque toutes les réponses sont notées 5, il reste donc peu à classer. Le juge est un peu plus indulgent que l'humain (4,99 contre 4,75 de moyenne sur ces 20 réponses) ; les désaccords sont tous des 4 humains contre des 5 du juge.

Lecture : les 4 modèles rédigent des réponses de très bonne qualité. **La qualité de la réponse ne départage pas les modèles** ; le choix se fait sur la justesse du classement et du routage.

## 3. Robustesse (part de catégories justes selon le style du message)

| Modèle | Courte | Moyenne | Longue | Neutre | Poli | Énervé |
|---|---|---|---|---|---|---|
| Mistral Small 3.2 | 90,5 % | 85,4 % | 90,3 % | 93,7 % | 88,4 % | 84,0 % |
| Gemma 4 | 92,6 % | 83,3 % | 88,2 % | 89,5 % | 87,4 % | 87,2 % |
| gpt-oss 20B | 86,3 % | 83,3 % | 82,8 % | 84,2 % | 84,2 % | 84,0 % |
| Llama 3.1 8B | 62,1 % | 57,3 % | 67,7 % | 61,1 % | 69,5 % | 56,4 % |

Lecture : les messages **énervés** sont les plus difficiles (près de 10 points de moins que les neutres pour Mistral). Gemma 4 et gpt-oss sont les plus stables d'un style à l'autre.

## 4. Modèles entraînés : TF-IDF et CamemBERT

Entraînés sur les 1 953 messages d'entraînement, évalués sur les mêmes 284 messages de test que les LLM.

| Modèle | F1 macro catégorie | Précision service | F1 macro service | Temps par message |
|---|---|---|---|---|
| **CamemBERT fine-tuné** (110 M de paramètres, 3 époques) | **0,933** | **83,1 %** | 0,718 | 3 ms |
| TF-IDF + régression logistique | 0,912 | **83,1 %** | **0,775** | 0,05 ms |
| Meilleur LLM pour la catégorie (Mistral Small 3.2) | 0,878 | 63,7 % | 0,585 | 4 751 ms |
| Meilleur LLM pour le service (gpt-oss 20B) | 0,772 | 70,8 % | 0,605 | 5 461 ms |

Lecture :
- **Pour classer et router, un petit modèle spécialisé bat les 4 LLM** : plus juste, plus de 1 000 fois plus rapide, et entraîné en quelques minutes sur un ordinateur portable.
- Le routage progresse de 64-71 % à 83 %, mais reste à 15 points du plafond de 98,2 %.
- Même TF-IDF, une méthode simple et ancienne, fait mieux que les LLM sur cette tâche fermée.

## 5. Bonus : coût via une API

En local avec Ollama, le coût par message est **nul** (hors matériel et électricité). Si la mairie passait par une API payante (prix OpenRouter relevés en novembre 2026, en dollars par million de tokens) :

| Modèle | Tokens entrée / sortie moyens | Coût pour 1 000 messages | Coût par mois (78 491 messages) |
|---|---|---|---|
| Llama 3.1 8B | 1 443 / 78 | 0,03 $ | 2,51 $ |
| Mistral Small 3.2 | 1 282 / 74 | 0,11 $ | 8,71 $ |
| gpt-oss 20B | 1 348 / 434 | 0,18 $ | 14,22 $ |
| Gemma 4 | 1 326 / 688 | 0,20 $ | 15,46 $ |

Lecture : même via une API, le coût reste de l'ordre de **10 $ par mois** pour tout Paris. gpt-oss et Gemma 4 produisent 6 à 9 fois plus de tokens (raisonnement interne), ce qui les rend plus lents et plus chers. **Le coût n'est pas un critère décisif ; la justesse l'est.**

## 6. Recommandation pour la mairie

Nous recommandons une **architecture hybride**, hébergée sur un serveur de la mairie :

1. **CamemBERT fine-tuné classe le signalement** (catégorie et service) : F1 macro de 0,93 sur la catégorie, 83 % de bon service, 3 ms par message, sans carte graphique puissante.
2. **Le référentiel des services donne le délai** : le délai annoncé au riverain ne vient jamais d'un LLM, il est lu dans une table validée par la mairie.
3. **Mistral Small 3.2 rédige la réponse au riverain** : meilleure note de qualité (5,00/5 pour le juge et pour la relecture humaine), modèle français, 4,8 s par réponse, hébergeable en local.

Si un seul modèle doit tout faire, **Mistral Small 3.2** est le meilleur compromis parmi les LLM (meilleur F1 catégorie, meilleure qualité de réponse, coût API le plus bas après Llama). Llama 3.1 8B est trop imprécis (62 % de bonnes catégories).

**Amélioration prioritaire du routage :** dans les données, le service se déduit de la sous-catégorie dans 98,2 % des cas. Une table de correspondance sous-catégorie → service, appliquée après le classement, devrait rapprocher le routage de ce plafond.

## 7. Limites

- **Messages synthétiques :** entraînement et test sont écrits par le même générateur (Qwen). CamemBERT et TF-IDF ont appris son style, ce qui les avantage ; sur de vrais messages d'habitants, l'écart avec les LLM serait probablement plus faible. Prochaine étape : un test sur quelques dizaines de vrais messages.
- **Délais annoncés :** valeurs d'exemple, à faire valider par la mairie.
- **Urgence :** absente des données ouvertes, elle n'est pas vérifiable automatiquement.
- **Juge automatique :** indulgent et peu discriminant (effet plafond) ; la relecture humaine reste indispensable.
- **Une seule exécution :** pas de répétition pour mesurer la variabilité des scores (température 0 pour les LLM, graine fixe pour l'entraînement).
