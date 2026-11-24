# Livrables

> Liste de travail. À aligner avec le référentiel officiel de la certification Architecte en IA de Jedha.

| # | Livrable | Où | Étape |
|---|---|---|---|
| 1 | Pipeline de données : chargement, nettoyage, contrôles qualité | notebook, étape 1 | 1 |
| 2 | Grille de référence et référentiel des délais | `data/reference/` | 2 |
| 3 | Jeu de test et jeu d'entraînement, relecture humaine | `data/benchmark/` | 3 |
| 4 | Chatbot réutilisable (classement, routage, réponse, délai) | `src/signalbench/chatbot.py` | 4 |
| 5 | Banc d'essai des 4 LLM en local | notebook, étape 4 ; `data/benchmark/journal_llm.csv` | 4 |
| 6 | Évaluation : justesse, robustesse, qualité (juge vérifié), rapidité | notebook, étape 5 | 5 |
| 7 | Modèle entraîné : TF-IDF puis CamemBERT, comparé aux LLM | notebook, étape 6 ; `models/` | 6 |
| 8 | Bonus : estimation du coût via API | notebook, étape 7 | 7 |
| 9 | Démo web du chatbot | `app/demo_chatbot.py` | 8 |
| 10 | Rapport de résultats et recommandation à la mairie | `reports/resultats.md` | 8 |
| 11 | Dossier de gouvernance (licence, anonymisation, AI Act, limites) | `docs/projet.md` | 8 |
| 12 | Schéma d'architecture et soutenance | `docs/` | 8 |
