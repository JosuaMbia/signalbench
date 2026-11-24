# IA Price : description du projet

## Contexte

Les collectivités testent l'IA générative, souvent gratuitement au départ. Puis arrive la facturation au token, sans visibilité d'une année sur l'autre, alors que leurs budgets se resserrent. Elles doivent aussi arbitrer entre coût, qualité et souveraineté (hébergement des données en France ou non).

Une mairie qui veut un chatbot pour traiter les signalements de ses habitants se pose donc trois questions :
- Combien cela va-t-il coûter chaque mois ?
- Quel modèle d'IA choisir ?
- Le modèle le moins cher est-il assez fiable ?

## Le besoin traité

Pour chaque signalement d'un habitant (dépôt sauvage, graffiti, éclairage en panne…), le chatbot doit :
1. **classer** le signalement dans la bonne catégorie ;
2. **router** le signalement vers le bon service, avec un niveau d'urgence ;
3. **rédiger** une réponse polie à l'habitant.

## Deux niveaux à ne pas confondre

**Les LLM (ce que la mairie achète).** Des modèles existants (Mistral, Claude, GPT…), accessibles via OpenRouter. Ils ne sont pas entraînés : ils sont comparés.

**Le modèle de machine learning (le cœur du projet).** Il prédit le coût du traitement d'un signalement par un LLM donné, avant de l'envoyer :
- cible : le nombre de tokens de sortie (en logarithme) ;
- coût = tokens d'entrée × prix d'entrée + tokens de sortie × prix de sortie ;
- coût mensuel = coût moyen par signalement × volume mensuel réel.

En option, un second modèle prédit la probabilité que le LLM classe correctement le signalement.

## Les données

| Donnée | Source | Rôle |
|---|---|---|
| Signalements 2024 à 2026 | Dans Ma Rue (Ville de Paris) | Volumes réels, vraie catégorie, vrai service |
| Messages d'habitants | Générés à partir des signalements réels | Textes envoyés aux LLM (le jeu ouvert ne contient pas de texte libre) |
| Prix des modèles | API OpenRouter, table de prix LiteLLM | Calcul du coût |
| Journal d'appels | Créé par le projet | Jeu d'entraînement du modèle de coût |

## Ce qui distingue le projet d'OpenRouter

OpenRouter donne le prix d'un token et le coût d'un appel une fois qu'il est fait. Ce projet prédit le coût d'un projet **avant** de le lancer, mesure la qualité sur une tâche réelle de mairie en français, calcule le coût par signalement bien traité et intègre la souveraineté.

## Gouvernance des données

- Adresses réduites au nom de la rue, sans numéro.
- Sous-catégories internes aux services retirées et documentées.
- Messages générés par un modèle différent de ceux qui sont comparés.
- Pays d'hébergement indiqué pour chaque LLM.
- Prix versionnés, car ils changent souvent.
- Respect de la licence ODbL.
