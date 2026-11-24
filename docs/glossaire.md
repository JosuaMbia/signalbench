# Glossaire SignalBench

À garder sous la main pendant tout le projet.

## LLM et chatbot

| Terme | Définition |
|---|---|
| **LLM** | *Large Language Model*, grand modèle de langage (Mistral, Llama, Gemma, gpt-oss…). Il comprend et **rédige** du texte à partir d'une consigne. |
| **Modèle à poids ouverts** | Modèle dont les fichiers sont téléchargeables gratuitement : on peut le faire tourner sur sa propre machine. Souvent appelé, par abus, « open source ». |
| **Ollama** | Logiciel qui fait tourner des LLM à poids ouverts directement sur le Mac, sans Internet ni coût par appel. Il répond à l'adresse `http://localhost:11434`. |
| **Paramètres** | Les « réglages » internes d'un modèle, appris pendant son entraînement. Leur nombre donne la taille du modèle : 8 milliards (8B), 24 milliards (24B)… |
| **Quantification (Q4)** | Compression d'un modèle (nombres stockés sur 4 bits) pour qu'il tienne en mémoire, au prix d'une très légère perte de qualité. |
| **Consigne (prompt)** | Instruction envoyée au LLM. La **consigne système** fixe son rôle (« Tu es l'agent d'accueil d'une mairie… »). |
| **Injection de contexte** | Ajouter des informations à la consigne (ici les fiches des services) pour aider le LLM. Forme simple de RAG, sans base vectorielle. |
| **RAG** | *Retrieval-Augmented Generation* : retrouver des passages utiles dans une base de documents et les ajouter à la consigne. Non utilisé dans le projet (piste de version 2). |
| **Température** | Réglage du hasard dans les réponses. 0 = réponses stables (pour comparer les modèles) ; 0,9 = réponses variées (pour générer des messages). |
| **Modèle de raisonnement** | Modèle qui « réfléchit » avant de répondre (gpt-oss). Plus lent, parfois plus juste. |
| **Token** | Morceau de texte traité par un LLM, environ 1,3 token par mot en français. |
| **Tokens d'entrée / de sortie** | Texte envoyé au LLM / texte produit par le LLM. Servent à mesurer la charge et, en bonus, le coût via une API. |
| **JSON** | Format de données structuré (`{"categorie": "...", "service": "..."}`) demandé au chatbot pour pouvoir lire sa décision automatiquement. |
| **LLM générateur** | LLM qui écrit les messages d'habitants (Qwen 3.5 9B). D'une autre famille que les LLM comparés. |
| **LLM juge** | LLM qui note la qualité des réponses des autres (Qwen 3.6 27B), selon une grille. Ses notes sont vérifiées à la main. |
| **Hallucination** | Information inventée par un LLM (un délai, un service inexistant). Le chatbot l'évite : délais et services viennent d'un référentiel. |

## Données

| Terme | Définition |
|---|---|
| **Dans Ma Rue** | Application de la Ville de Paris pour signaler un problème dans l'espace public. Ses signalements sont publiés en données ouvertes. |
| **Données brutes** | Fichier d'origine, jamais modifié (`data/raw/`). |
| **Parquet** | Format de fichier compressé, beaucoup plus rapide à relire que le CSV. |
| **Dédoublonnage** | Suppression des lignes présentes plusieurs fois. |
| **Vérité terrain** | La bonne réponse connue (la vraie catégorie, le vrai service) qui permet de noter un modèle automatiquement. |
| **Déséquilibre des classes** | Certaines catégories sont bien plus fréquentes que d'autres (les objets abandonnés contre l'eau). |
| **Tirage stratifié** | Échantillon qui prend le même nombre d'exemples dans chaque catégorie. |
| **Données synthétiques** | Données générées (ici les messages d'habitants) à partir de données réelles. |
| **Fuite du libellé** | Message généré qui recopie le libellé officiel de la catégorie : le classement deviendrait trop facile. Ces messages sont exclus. |
| **Anonymisation** | Retrait des informations permettant d'identifier une personne (numéro de rue, nom, téléphone). |
| **ODbL** | Licence des données ouvertes de Paris : citer la source, partager les bases dérivées sous la même licence. |

## Évaluation

| Terme | Définition |
|---|---|
| **Jeu de test** | Les 300 messages réservés à l'évaluation, jamais utilisés pour entraîner. |
| **Jeu d'entraînement** | Les messages servant à entraîner CamemBERT. Aucun signalement en commun avec le jeu de test. |
| **Précision (accuracy)** | Part des bonnes réponses. |
| **F1 macro** | Moyenne des scores de chaque catégorie, **à poids égal**. Indicateur principal du projet : il pénalise un modèle qui néglige les petites catégories. |
| **Matrice de confusion** | Tableau croisant la vraie catégorie et la catégorie choisie : montre quelles catégories sont confondues. |
| **Plafond de routage** | Meilleure précision possible sur le service, même en connaissant le problème exact (certains problèmes vont à plusieurs services). |
| **Robustesse** | Capacité à rester juste quel que soit le style du message (court, long, énervé…). |
| **Latence** | Temps de réponse d'un modèle pour un message. |
| **Corrélation de Spearman** | Mesure de l'accord entre deux classements (ici les notes du juge et les notes humaines), de -1 à 1. |

## Machine learning

| Terme | Définition |
|---|---|
| **BERT** | Modèle de langage de Google (2018) qui sait **lire et comprendre** un texte, mais pas en rédiger. Beaucoup plus petit qu'un LLM. |
| **CamemBERT** | BERT entraîné sur du français, créé par l'Inria (d'où le nom). 110 millions de paramètres. |
| **Fine-tuning** | Ré-entraîner un modèle déjà existant sur sa propre tâche (ici : message vers catégorie) pour en faire un spécialiste. |
| **Époque** | Un passage complet sur tous les exemples d'entraînement. |
| **Taux d'apprentissage** | Taille des ajustements du modèle à chaque étape d'entraînement. |
| **Perte (loss)** | Mesure de l'erreur du modèle pendant l'entraînement : elle doit baisser. |
| **TF-IDF + régression logistique** | Modèle de référence très simple qui classe un texte d'après ses mots. Tout modèle plus complexe doit faire mieux. |
| **Modèle de référence** | Modèle simple qui sert de point de comparaison. |
| **mps** | La carte graphique des Mac Apple, utilisée par PyTorch pour entraîner plus vite. |
| **Architecture hybride** | CamemBERT trie et route instantanément, le LLM ne sert qu'à rédiger la réponse. |

## Services de la Ville de Paris (routage)

Détail complet : [`services_dans_ma_rue.pdf`](services_dans_ma_rue.pdf).

| Sigle | Signification |
|---|---|
| **DPE-STPP-DT** | Direction de la Propreté et de l'Eau. STPP : vraisemblablement le service technique de la propreté ; DT : probablement ses divisions territoriales (non confirmé). Traite aussi les encombrants depuis 2025. |
| **graffitis** | Service d'enlèvement des graffitis. |
| **DVD** | Direction de la Voirie et des Déplacements. |
| **SMEP** | Nom complet non trouvé ; traite presque uniquement le mobilier urbain. |
| **DPMP** | Direction de la Police municipale et de la Prévention (unités DPMP-Divisions et DPMP-SCOP). |
| **CIELIS** | Marché de l'éclairage public et de la signalisation lumineuse (Citelum et Eiffage). |
| **DEVE** | Direction des Espaces Verts et de l'Environnement. |
| **Ramen** | Ancien service de collecte des encombrants : n'apparaît plus depuis 2025 (repris par DPE-STPP-DT). |
| **Autre service** | Regroupement des petits services et partenaires (La Poste, Enedis, GRDF, JCDecaux…). |

## Outils

| Terme | Définition |
|---|---|
| **Environnement conda** | Espace Python isolé pour le projet (`conda activate signalbench`). |
| **requirements.txt** | Liste des bibliothèques Python du projet. |
| **Git / GitHub** | Suivi des versions du code et partage avec l'équipe. |
| **Streamlit** | Bibliothèque pour créer une page web de démonstration en Python. |
| **.env** | Fichier local de secrets (clés d'API), jamais envoyé sur GitHub. |
