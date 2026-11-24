# Résultats et recommandation

> À compléter à la fin du projet, avec les chiffres du notebook (étapes 5 à 8) et les graphiques de `reports/figures/`.

## 1. Justesse du classement et du routage

| Modèle | Précision catégorie | F1 macro catégorie | Précision service | JSON valide |
|---|---|---|---|---|
| Mistral Small 3.2 | | | | |
| gpt-oss 20B | | | | |
| Gemma 4 12B | | | | |
| Llama 3.1 8B | | | | |

Plafond de précision du routage : … %

## 2. Qualité des réponses au riverain (LLM juge, vérifié à la main)

| Modèle | Politesse | Fidélité | Sobriété | Clarté | Moyenne |
|---|---|---|---|---|---|
| | | | | | |

Accord entre le juge et la notation humaine : …

## 3. Robustesse

Messages courts / longs, ton neutre / poli / énervé : …

## 4. Modèle entraîné : CamemBERT

| Modèle | F1 macro catégorie | F1 macro service | Temps par message |
|---|---|---|---|
| TF-IDF + régression logistique | | | |
| CamemBERT | | | |
| Meilleur LLM | | | |

## 5. Bonus : coût via une API

…

## 6. Recommandation pour la mairie

…

## 7. Limites

- Messages d'habitants synthétiques (catégories, services, rues et volumes réels).
- Délais annoncés : exemples à faire valider par la mairie.
- Urgence non vérifiable automatiquement (absente des données ouvertes).
