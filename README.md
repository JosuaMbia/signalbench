# SignalBench

**Quel LLM répond le mieux aux signalements des habitants d'une mairie ?**

SignalBench est un banc d'essai de chatbots pour les mairies. Un riverain signale un problème dans l'espace public (« un matelas bloque le trottoir rue du Temple ») ; le chatbot le **classe**, l'**oriente vers le bon service**, évalue l'**urgence** et **répond** au riverain en lui indiquant le service et le délai de traitement.

Le projet compare **4 LLM open source hébergés en local** (avec Ollama) et **un modèle spécialisé entraîné par l'équipe** (CamemBERT), sur des signalements réels de la Ville de Paris.

> Projet de certification **Architecte en Intelligence Artificielle** · Jedha · projet d'équipe (4 personnes)

---

## En 30 secondes

| | |
|---|---|
| **Le problème** | Paris reçoit environ 78 000 signalements d'habitants par mois (Dans Ma Rue). Il faut les classer, les envoyer au bon service et répondre à l'habitant. |
| **Ce qu'on a comparé** | 4 LLM open source hébergés en local (Mistral Small 3.2, gpt-oss 20B, Gemma 4, Llama 3.1 8B) et 2 modèles entraînés par l'équipe (TF-IDF, CamemBERT). |
| **Le résultat** | CamemBERT classe mieux que le meilleur LLM (93,3 % contre 88,7 %), route mieux (83,1 % contre 70,8 %) et répond en 5 ms au lieu de 5 s. |
| **La recommandation** | Une architecture hybride : CamemBERT classe et route, un LLM local rédige la réponse. Aucune donnée ne sort de la mairie, aucun coût par appel. |
| **La pile technique** | Python 3.11 · Ollama · Hugging Face Transformers · scikit-learn · PostgreSQL 16 · MLflow 3 · Docker Compose · Streamlit · uv |

## Ma contribution : l'infrastructure

J'ai conçu et livré l'infrastructure du projet ([commit d'origine](https://github.com/JosuaMbia/signalbench/commit/e936430)) : n'importe quel membre de l'équipe lance tous les services avec **une seule commande**, depuis VS Code.

- **Docker Compose, trois conteneurs** : PostgreSQL, serveur MLflow, démo Streamlit. Ordre de démarrage garanti par des *healthchecks*, données conservées dans des volumes, ports ouverts sur la machine uniquement.
- **PostgreSQL** : les résultats du banc d'essai deviennent 11 tables interrogeables en SQL, avec une vue `v_scores_llm` qui recalcule le classement des modèles et retrouve les chiffres du notebook.
- **MLflow** : un *run* par modèle évalué (paramètres, scores, fichiers), sans doublon quand on relance l'envoi.
- **Outillage** : tâches VS Code (démarrer, arrêter, vérifier, charger la base), script de contrôle des services, configuration par fichier `.env`.
- **Documentation** : [`docs/infrastructure.md`](docs/infrastructure.md), avec le mode d'emploi, les choix techniques, les limites et le dépannage.

Les fichiers à lire en priorité : [`docker-compose.yml`](docker-compose.yml), [`src/signalbench/base.py`](src/signalbench/base.py), [`src/signalbench/suivi.py`](src/signalbench/suivi.py), [`scripts/verifier_infra.py`](scripts/verifier_infra.py).

**Pourquoi tout en local ?** Les messages d'habitants sont des données personnelles : dans un déploiement réel, elles restent chez la mairie. Et les modèles tournent sur la machine, sans GPU loué à l'heure dans le cloud.

![Architecture du projet : du jeu de données Dans Ma Rue aux services Docker](docs/architecture_projet.svg)

## Résultats

Mesurés sur les mêmes 284 messages de test. Détail et méthode : [`reports/resultats.md`](reports/resultats.md).

| Modèle | Précision catégorie | Précision service | Temps par message |
|---|---|---|---|
| **CamemBERT (entraîné par l'équipe)** | **93,3 %** | **83,1 %** | 5 ms |
| TF-IDF + régression logistique | 91,2 % | **83,1 %** | moins de 1 ms |
| Mistral Small 3.2 | 88,7 % | 63,7 % | 4,8 s |
| Gemma 4 | 88,0 % | 69,4 % | 8,0 s |
| gpt-oss 20B | 84,2 % | 70,8 % | 5,5 s |
| Llama 3.1 8B | 62,3 % | 68,0 % | 1,7 s |

Les quatre LLM rédigent en revanche des réponses de très bonne qualité (4,93 à 5,00 sur 5 d'après un LLM juge, vérifié à la main) : c'est pour cela que l'architecture recommandée leur confie la rédaction, et le tri à CamemBERT.

> Ce dépôt est ma copie personnelle du projet d'équipe, publiée avec l'accord de l'équipe.

---

## Les questions auxquelles le projet répond

1. Parmi les LLM qu'une mairie peut héberger elle-même, **lequel classe et oriente le mieux** les signalements ?
2. **Lequel répond le mieux** au riverain (politesse, fidélité, sans rien inventer) ?
3. Un **petit modèle spécialisé** (CamemBERT, 110 millions de paramètres) peut-il trier aussi bien qu'un LLM, plus vite ?
4. **Bonus** : combien coûteraient ces modèles via une API payante ?

---

## Démarrage rapide

```bash
# 1. Récupérer le projet
git clone https://github.com/Melk-cmd/signalbench.git
cd signalbench

# 2. Environnement Python avec uv (versions exactes fixées par uv.lock)
brew install uv                # une seule fois sur le Mac
uv sync                        # crée .venv/ avec Python 3.11 et toutes les bibliothèques
source .venv/bin/activate
python -m ipykernel install --user --name signalbench --display-name "Python (signalbench)"

# 3. Ollama et les modèles (environ 60 Go)
brew install ollama            # ou https://ollama.com/download
ollama serve                   # dans un Terminal à part, à laisser ouvert
ollama pull mistral-small3.2
ollama pull gpt-oss:20b
ollama pull gemma4
ollama pull llama3.1:8b
ollama pull qwen3.5:9b         # générateur des messages
ollama pull qwen3.6:27b        # juge des réponses

# 4. Données : télécharger le CSV 2026 de « Dans Ma Rue » sur data.gouv.fr
#    et l'enregistrer sous data/raw/dans-ma-rue-2026.csv

# 5. Ouvrir le guide pas à pas
code notebooks/signalbench_pas_a_pas.ipynb
```

Tester le chatbot sur un message :

```bash
uv run python -m signalbench.chatbot "Le lampadaire de ma rue est éteint depuis une semaine" --modele gemma4
```

Démo web pour la soutenance :

```bash
uv run streamlit run app/demo_chatbot.py
```

### Services locaux : PostgreSQL, MLflow et démo (Docker)

Une base **PostgreSQL**, un serveur **MLflow** (suivi et comparaison des modèles) et la démo tournent dans Docker. Ollama reste installé sur la machine.

1. Lancer **Docker Desktop**.
2. Copier `.env.example` en `.env`.
3. Dans VS Code : **Terminal > Exécuter la tâche de génération** (`Ctrl+Maj+B` ou `Cmd+Maj+B`). En ligne de commande : `docker compose up -d --build --wait`.
4. Vérifier : tâche « Infra : vérifier que tout répond », ou `uv run python scripts/verifier_infra.py`.

| Service | Adresse |
|---|---|
| MLflow | http://127.0.0.1:5050 |
| Démo du chatbot | http://127.0.0.1:8501 |
| PostgreSQL | `127.0.0.1:5435`, base `signalbench` |

Une fois le notebook avancé, deux commandes alimentent ces services à partir de `data/benchmark/` :

```bash
uv run python scripts/charger_base.py         # les CSV deviennent des tables PostgreSQL
uv run python scripts/journaliser_mlflow.py   # un run MLflow par modèle évalué
```

Mode d'emploi complet, choix techniques et dépannage : [`docs/infrastructure.md`](docs/infrastructure.md).

Les commandes uv utiles :

| Je veux… | Commande |
|---|---|
| installer ou mettre à jour l'environnement (après un `git pull`) | `uv sync` |
| ajouter une bibliothèque | `uv add <nom>` |
| lancer une commande dans l'environnement | `uv run <commande>` |

---

## Organisation du dépôt

```
signalbench/
├── README.md                      Ce fichier
├── pyproject.toml                 Projet et bibliothèques Python (lu par uv)
├── uv.lock                        Versions exactes, identiques pour toute l'équipe (créé par uv)
├── .python-version                Version de Python du projet (3.11)
├── requirements.txt               Même liste de bibliothèques, pour qui n'utilise pas uv
├── .env.example                   Modèle de fichier de secrets et de réglages (à copier en .env)
├── docker-compose.yml             Services locaux : PostgreSQL, MLflow, démo
├── Dockerfile                     Image Docker de la démo
├── docker/                        Image du serveur MLflow, initialisation de PostgreSQL
├── .vscode/tasks.json             Tâches VS Code : démarrer, arrêter, vérifier les services
│
├── notebooks/
│   └── signalbench_pas_a_pas.ipynb   LE guide : toutes les étapes, cellule par cellule
│
├── src/signalbench/               Code réutilisable
│   ├── config.py                  Chemins et modèles (à modifier ici, une seule fois)
│   ├── chatbot.py                 Le chatbot : classe, route, répond, annonce le délai
│   ├── suivi.py                   Envoi des résultats à MLflow
│   └── base.py                    Chargement des CSV dans PostgreSQL, requêtes SQL
│
├── app/
│   └── demo_chatbot.py            Démo web (Streamlit)
│
├── data/
│   ├── raw/                       CSV Dans Ma Rue (non versionné, trop gros)
│   ├── processed/                 Signalements nettoyés (non versionné, recréé par le notebook)
│   ├── reference/                 Catégories, services, fiches et délais (versionné)
│   └── benchmark/                 Messages, réponses des LLM, notes du juge (versionné et partagé)
│
├── models/                        CamemBERT entraîné (non versionné)
│
├── reports/
│   ├── figures/                   Graphiques produits par le notebook
│   └── resultats.md               Résultats et recommandation (à compléter)
│
├── docs/
│   ├── projet.md                  Description complète du projet
│   ├── livrables.md               Livrables attendus pour la certification
│   ├── glossaire.md               Tous les termes du projet
│   ├── infrastructure.md          Docker, PostgreSQL, MLflow : mode d'emploi et choix techniques
│   ├── services_dans_ma_rue.pdf   Les services de la Ville : sigles et rôle
│   ├── etapes/                    Journal de bord : un fichier par étape, à remplir
│   └── archives/                  Documents de l'ancienne version (IA Price)
│
└── scripts/
    ├── verifier_infra.py          Vérifie que PostgreSQL, MLflow et Ollama répondent
    ├── charger_base.py            Copie les CSV du projet dans PostgreSQL
    ├── journaliser_mlflow.py      Envoie les résultats du projet à MLflow
    └── migration_vers_signalbench.sh   Réorganisation depuis l'ancienne version (à lancer une fois)
```

## Les étapes du projet

Chaque étape correspond à une partie du notebook et à un journal dans `docs/etapes/`.

| Étape | Contenu | Journal | Statut |
|---|---|---|---|
| 0 | Installation : Python, Ollama, modèles | `docs/etapes/00_installation.md` | À faire |
| 1 | Données : chargement et nettoyage Dans Ma Rue 2026 | `docs/etapes/01_donnees.md` | À faire |
| 2 | Grille de référence : catégories, services, délais | `docs/etapes/02_grille.md` | À faire |
| 3 | Messages d'habitants générés par Qwen | `docs/etapes/03_messages.md` | À faire |
| 4 | Banc d'essai des 4 LLM | `docs/etapes/04_banc_essai.md` | À faire |
| 5 | Évaluation de la performance | `docs/etapes/05_evaluation.md` | À faire |
| 6 | Modèle entraîné : TF-IDF et CamemBERT | `docs/etapes/06_camembert.md` | À faire |
| 7 | Bonus : coût via API | `docs/etapes/07_cout.md` | À faire |
| 8 | Synthèse et recommandation | `docs/etapes/08_synthese.md` | À faire |

## Travailler à plusieurs

- **Une seule personne lance les étapes longues** (3 et 4) ; les résultats sont dans `data/benchmark/` et partagés par Git. Les autres travaillent directement dessus (étapes 5 à 8).
- **Après chaque `git pull`** : `uv sync`, pour avoir les mêmes bibliothèques que les autres.
- **Nouvelle bibliothèque** : `uv add <nom>`, puis envoyer `pyproject.toml` et `uv.lock` (jamais de `pip install` seul).
- **Une branche par tâche**, fusionnée par *pull request*.
- **Un notebook = une personne à la fois** ; vider les sorties avant d'envoyer (*Clear All Outputs*).
- **Aucun secret dans le code** : les clés éventuelles vont dans `.env`, jamais envoyé sur GitHub.

## Données et licence

- **Données** : Ville de Paris, *Dans Ma Rue - Anomalies signalées*, data.gouv.fr, licence **ODbL** (citer la source ; toute base dérivée republiée l'est sous la même licence).
- **Messages d'habitants** : synthétiques, générés à partir des signalements réels (le jeu ouvert ne contient pas le texte des riverains).
- **Délais annoncés** : exemples à faire valider par une mairie (`data/reference/referentiel_services.csv`).
- **Licence du code** : à choisir par l'équipe (par exemple MIT).

## Équipe

Kamel, Mathieu, Mounir et Josua (infrastructure : Docker, PostgreSQL, MLflow).
