# Infrastructure locale : Docker, PostgreSQL et MLflow

Ce document explique comment lancer les services du projet sur sa machine, à quoi ils servent, et comment les faire évoluer. Tout se lance depuis VS Code, avec une seule tâche.

## En bref

| Service | Rôle | Adresse sur la machine |
|---|---|---|
| **PostgreSQL 16** | Base `signalbench` (copie interrogeable des résultats) et base `mlflow` (mémoire du serveur MLflow) | `127.0.0.1:5435` |
| **MLflow 3.18** | Suivi des expériences : un « run » par modèle évalué, comparables dans une interface web | http://127.0.0.1:5050 |
| **Démo Streamlit** | Cinq pages : Accueil, Chatbot (habitant et mairie), Duel, Benchmark, Test réel | http://127.0.0.1:8501 |
| **Ollama** | Les LLM. **Hors Docker**, installé sur la machine | `localhost:11434` |

```mermaid
flowchart LR
    subgraph Machine
        NB[Notebook et scripts<br/>environnement uv]
        OL[Ollama<br/>les LLM]
    end
    subgraph Docker["Docker (docker-compose.yml)"]
        APP[app<br/>démo Streamlit]
        ML[mlflow<br/>serveur de suivi]
        DB[(db<br/>PostgreSQL)]
        VA[/volume<br/>mlflow_artifacts/]
        VD[/volume<br/>db_data/]
    end
    NB -- runs, métriques, fichiers --> ML
    NB -- CSV vers tables --> DB
    NB -- appels LLM --> OL
    APP -- appels LLM --> OL
    APP --> DB
    ML -- paramètres et métriques --> DB
    ML -- fichiers et modèles --> VA
    DB --- VD
```

## Prérequis

1. **Docker Desktop**, lancé (l'icône de la baleine ne doit plus être animée).
2. **VS Code**. À l'ouverture du dossier, il propose d'installer les extensions conseillées (Python, Jupyter, Docker) : accepter.
3. **uv** et l'environnement Python du projet, comme dans le `README.md` (`uv sync`).
   Sous Windows, uv s'installe avec `winget install astral-sh.uv`.
4. **Ollama** et ses modèles, comme dans le `README.md`. Seulement nécessaire pour utiliser le chatbot ; PostgreSQL et MLflow fonctionnent sans.

## Démarrer

1. Copier `.env.example` en `.env` (les valeurs par défaut conviennent).
2. Dans VS Code : **Terminal > Exécuter la tâche de génération** (`Ctrl+Maj+B`, ou `Cmd+Maj+B` sur Mac).
   La tâche « Infra : démarrer » construit les images et attend que les trois services soient prêts.
   Le premier lancement prend quelques minutes (téléchargement des images), les suivants quelques secondes.
3. Lancer la tâche **« Infra : vérifier que tout répond »**. Résultat attendu :

```
[OK]      PostgreSQL 16.x · bases : mlflow, postgres, signalbench · 0 table(s) du projet
[OK]      MLflow 3.18.0 · run écrit et relu (paramètre, métrique, fichier)
[OK]      Ollama · 6 modèle(s) installé(s)
```

Toutes les tâches sont dans **Terminal > Exécuter la tâche...** :

| Tâche VS Code | Commande équivalente |
|---|---|
| Infra : démarrer (PostgreSQL, MLflow, démo) | `docker compose up -d --build --wait` |
| Infra : arrêter (les données sont gardées) | `docker compose down` |
| Infra : état des services | `docker compose ps` |
| Infra : journaux en direct | `docker compose logs -f --tail 50` |
| Infra : vérifier que tout répond | `uv run python scripts/verifier_infra.py` |
| Données : charger les CSV dans PostgreSQL | `uv run python scripts/charger_base.py` |
| MLflow : envoyer les résultats du projet | `uv run python scripts/journaliser_mlflow.py` |
| Infra : tout effacer (volumes compris, irréversible) | `docker compose down -v` |

## MLflow : suivre et comparer les modèles

Le notebook écrit ses résultats dans `data/benchmark/`. Le script `scripts/journaliser_mlflow.py` **lit ces fichiers** et les envoie à MLflow. Il ne relance aucun calcul, et le notebook n'a pas besoin d'être modifié.

| Run créé | Source | Contenu |
|---|---|---|
| un par LLM comparé (`LLM gemma4`...) | `journal_llm.csv`, `messages_test.csv`, `notes_juge.csv` | précision et F1 macro (catégorie, service), JSON valide, hors liste, latence médiane, notes du juge ; les réponses du modèle en pièce jointe |
| un par modèle entraîné (TF-IDF, CamemBERT) | `comparaison_finale.csv` | précision, F1 macro et temps par message, pour la catégorie et le service |

Les scores des LLM sont calculés avec la même règle que l'étape 5.1 du notebook (dernier appel gardé, réponse absente comptée fausse).

Le script est relançable : un run déjà envoyé à l'identique est signalé « déjà présent ». Si les résultats changent, un nouveau run est créé et l'ancien reste, ce qui garde l'historique.

Pour joindre aussi les dossiers de CamemBERT (plusieurs centaines de Mo) :

```bash
uv run python scripts/journaliser_mlflow.py --avec-modeles
```

Dans l'interface (http://127.0.0.1:5050), ouvrir l'expérience **signalbench**, cocher plusieurs runs puis **Compare**.

Pour enregistrer un essai depuis le notebook (un réglage de CamemBERT, par exemple) :

```python
from signalbench import suivi

suivi.enregistrer_run(
    "CamemBERT 5 époques",
    params={"epoques": 5, "lr": 3e-5, "batch": 16},
    metriques={"f1_macro_categorie": 0.91, "precision_categorie": 0.93},
)
```

## La démo Streamlit : cinq pages

Lancement dans Docker (tâche « Infra : démarrer ») puis http://127.0.0.1:8501, ou sans Docker avec la tâche « Démo : lancer sans Docker » (`uv run streamlit run app/demo_chatbot.py`). Ollama doit être lancé sur la machine.

| Page | Fichier | Contenu |
|---|---|---|
| **Accueil** | `app/vues/accueil.py` | Le projet en un coup d'œil : les chiffres clés (lus dans `comparaison_finale.csv`) et le schéma de l'architecture recommandée. |
| **Chatbot** | `app/vues/chatbot.py` | Deux écrans : à gauche la conversation de l'habitant, à droite le tableau de bord de l'agent de la mairie (catégorie et service avec leur confiance, urgence, délai, temps de chaque étape). Réglages dans la barre latérale : architecture recommandée (CamemBERT + LLM rédacteur) ou un seul LLM. |
| **Duel** | `app/vues/duel.py` | Le même message envoyé en parallèle aux deux architectures, avec chronomètres. Avec un message du jeu de test, la page indique qui a la bonne catégorie et le bon service. |
| **Benchmark** | `app/vues/benchmark.py` | Les résultats du banc d'essai recalculés à partir des CSV : synthèse avec le plafond du routage, LLM en détail, robustesse, qualité des réponses, coût, et un explorateur des messages mal classés. |
| **Test réel** | `app/vues/test_reel.py` | De vraies personnes écrivent un signalement et corrigent le chatbot. Chaque test est ajouté à `data/benchmark/tests_reels.csv`, copié dans PostgreSQL par `scripts/charger_base.py` comme les autres CSV. |

Le pipeline hybride est dans `src/signalbench/classifieur.py` (`traiter_hybride`), les calculs de la page Benchmark dans `src/signalbench/resultats.py`. Test en ligne de commande :

```bash
uv run python -m signalbench.classifieur "Le lampadaire de ma rue est éteint depuis hier"
```

## PostgreSQL : interroger les résultats en SQL

Les CSV de `data/benchmark/` restent **la référence**, partagée par Git. La base en est une copie, rechargée par `scripts/charger_base.py` :

- chaque CSV devient une table du même nom (`journal_llm`, `messages_test`, `notes_juge`...), plus `referentiel_services` ;
- les noms de colonnes sont simplifiés (`précision` devient `precision`, `ms / message` devient `ms_message`) ;
- une colonne `ligne` garde l'ordre du fichier ;
- recharger **remplace** les tables : aucun doublon, quel que soit le nombre de lancements ;
- la vue `v_scores_llm` résume la justesse et la latence de chaque LLM.

```python
from signalbench import base

base.lire("SELECT * FROM v_scores_llm")
base.lire("""
    SELECT m.type, COUNT(*) AS erreurs
    FROM journal_llm j JOIN messages_test m USING (message_id)
    WHERE j.modele = 'gemma4' AND j.categorie IS DISTINCT FROM m.type
    GROUP BY m.type ORDER BY erreurs DESC
""")
```

Pour se connecter avec un autre outil (extension VS Code, DBeaver, `psql`) : hôte `127.0.0.1`, port `5435`, base `signalbench`, identifiants du fichier `.env`.

```bash
docker compose exec db psql -U signalbench -d signalbench -c "\dt"
```

## Schéma des deux bases

Le même PostgreSQL héberge deux bases, de nature très différente. Les séparer évite que les tables internes de MLflow se mélangent avec celles du projet, et permet de recharger `signalbench` sans jamais toucher aux runs.

### Base `signalbench` : les résultats du projet

```mermaid
erDiagram
  messages_test ||--o{ journal_llm : "message_id"
  messages_test ||--o{ notes_juge : "message_id"
  referentiel_services ||--o{ journal_llm : "service"
  journal_llm ||--o{ v_scores_llm : "résumé par modèle"
  messages_test {
    bigint ligne
    bigint message_id
    text type
    text service
    text longueur_cible
    text ton
    text message
  }
  journal_llm {
    bigint ligne
    bigint message_id
    text modele
    boolean avec_contexte
    text categorie
    text service
    text urgence
    text reponse
    boolean json_valide
    boolean hors_liste
    float tokens_entree
    float tokens_sortie
    float latence_ms
    text erreur
  }
  notes_juge {
    bigint ligne
    bigint message_id
    text modele
    float politesse
    float fidelite
    float sobriete
    float clarte
    text commentaire
  }
  referentiel_services {
    bigint ligne
    text service
    text libelle_public
    text destinataire
    text delai_standard
    text delai_urgent
    text source
  }
  v_scores_llm {
    text modele
    boolean avec_contexte
    bigint messages
    numeric precision_categorie
    numeric precision_service
    numeric latence_mediane_s
  }
  comparaison_finale {
    bigint ligne
    text modele
    text type
    text cible
    float precision
    float f1_macro
    float ms_message
  }
```

- **Origine** : chaque table est la copie d'un CSV de `data/benchmark/` (plus le référentiel des services), créée par `scripts/charger_base.py`. La base est vide tant que le notebook n'a pas produit ces fichiers.
- **Tables non dessinées** : tout autre CSV du dossier devient aussi une table (`messages_train`, `plan_messages`...). `messages_train` a la même forme que `messages_test`. Les colonnes exactes sont celles des CSV : le schéma montre les principales.
- **Liens** : ils sont logiques. `message_id` et `service` permettent les jointures, mais la base n'a aucune contrainte de clé primaire ou étrangère, parce que les tables sont recréées à chaque chargement.
- **`comparaison_finale`** : table isolée, c'est un tableau de résultats déjà agrégés.
- **`v_scores_llm`** : une vue, donc une requête enregistrée et non une table. Elle recalcule la justesse et la latence de chaque LLM.
- **Colonne `ligne`** : ajoutée au chargement, elle garde l'ordre du fichier. La vue s'en sert pour retenir le dernier appel quand un message a été relancé.

### Base `mlflow` : la mémoire du serveur MLflow

```mermaid
erDiagram
  experiments ||--o{ runs : "contient"
  experiments ||--o{ experiment_tags : "a"
  runs ||--o{ params : "a"
  runs ||--o{ metrics : "a"
  runs ||--o{ latest_metrics : "a"
  runs ||--o{ tags : "a"
  experiments {
    int experiment_id PK
    string name
    string artifact_location
    string lifecycle_stage
    bigint creation_time
    bigint last_update_time
  }
  runs {
    string run_uuid PK
    int experiment_id FK
    string name
    string status
    bigint start_time
    bigint end_time
    string user_id
    string artifact_uri
    string lifecycle_stage
  }
  params {
    string run_uuid FK
    string key
    string value
  }
  metrics {
    string run_uuid FK
    string key
    float value
    bigint timestamp
    bigint step
    boolean is_nan
  }
  latest_metrics {
    string run_uuid FK
    string key
    float value
    bigint timestamp
    bigint step
  }
  tags {
    string run_uuid FK
    string key
    string value
  }
  experiment_tags {
    int experiment_id FK
    string key
    string value
  }
```

- **Origine** : MLflow crée et fait évoluer ces tables lui-même. On n'y écrit jamais directement : on passe par `src/signalbench/suivi.py` ou par l'interface web.
- **Taille réelle** : 71 tables avec MLflow 3.18. Le schéma montre les 7 que le projet utilise ; les autres servent à des fonctions non utilisées ici (registre de modèles, traces, passerelle IA).
- **Liens** : de vraies clés étrangères. Une expérience contient des runs, et chaque run porte ses paramètres, ses métriques et ses étiquettes.
- **`metrics` et `latest_metrics`** : la première garde tout l'historique d'une métrique, la seconde sa dernière valeur seulement.
- **Fichiers joints** : ils ne sont pas dans la base. La colonne `artifact_uri` pointe vers le volume Docker `mlflow_artifacts`.

## Les fichiers

| Fichier | Rôle |
|---|---|
| `docker-compose.yml` | Décrit les trois services, leurs ports, leurs volumes et leur ordre de démarrage |
| `Dockerfile` | Image de la démo (`app`) : Python 3.11, le code du projet, torch en version CPU (prédiction CamemBERT) |
| `docker/app/requirements.txt` | Bibliothèques de l'image de la démo |
| `docker/mlflow/Dockerfile` | Image du serveur MLflow |
| `docker/postgres/init/01_base_mlflow.sql` | Crée la base `mlflow` au tout premier démarrage |
| `.dockerignore` | Ce qui n'entre jamais dans une image (secrets, données, modèles) |
| `.env.example` | Modèle du fichier `.env` : identifiants, ports, adresse d'Ollama |
| `.vscode/tasks.json` | Les tâches VS Code |
| `src/signalbench/config.py` | Adresses des services (`OLLAMA_URL`, `MLFLOW_TRACKING_URI`, `DATABASE_URL`), lues dans `.env` |
| `src/signalbench/suivi.py` | Envoi des résultats à MLflow |
| `src/signalbench/classifieur.py` | Architecture recommandée : CamemBERT (ou TF-IDF) + LLM rédacteur + référentiel |
| `src/signalbench/resultats.py` | Calcul des résultats pour la page Benchmark, enregistrement des tests réels |
| `app/demo_chatbot.py`, `app/vues/` | La démo Streamlit et ses cinq pages |
| `src/signalbench/base.py` | Chargement des CSV dans PostgreSQL, vue de synthèse, requêtes |
| `scripts/verifier_infra.py`, `charger_base.py`, `journaliser_mlflow.py` | Les trois commandes du quotidien |

## Décisions prises (et pourquoi)

| Décision | Raison |
|---|---|
| **Ollama reste hors Docker** | Un conteneur n'a pas accès à la carte graphique du Mac : les LLM seraient inutilisables. Le conteneur de la démo joint Ollama par `host.docker.internal`. |
| **torch CPU dans l'image de la démo, `models/` monté en lecture seule** | La démo suit l'architecture recommandée : CamemBERT classe et route. Prédire ne demande que quelques millisecondes sans carte graphique. L'entraînement reste dans l'environnement uv, sur le Mac. Sans `models/`, la démo se replie sur TF-IDF (réentraîné en une seconde). L'image est plus lourde (environ 1 Go de plus) et se construit en quelques minutes la première fois. |
| **PostgreSQL local à la place de NeonDB, volume à la place de S3** | Même architecture que le serveur MLflow du cours (backend store et artifact store), sans compte ni clé à créer. Aucune donnée ne quitte la machine, comme pour les LLM. |
| **Deux bases dans le même PostgreSQL** | Les tables internes de MLflow ne se mélangent pas avec celles du projet. |
| **Les CSV restent la référence, la base est une copie** | L'équipe partage déjà les résultats par Git. La base ajoute le SQL sans changer la façon de travailler. |
| **MLflow lit les fichiers du notebook** | Le notebook partagé n'est pas modifié : pas de conflit entre nous, et les runs peuvent être créés après coup. |
| **MLflow 3.18.0, même version côté client et serveur** | Une version plus ancienne (3.10) obligeait tout le projet à revenir à pandas 2. La 3.18 garde les versions de l'équipe. |
| **Ports 5435, 5050, 8501, ouverts sur `127.0.0.1` seulement** | 5432 et 5000 sont souvent déjà pris (5000 par AirPlay sur Mac). Rien n'est exposé au réseau. |
| **`127.0.0.1` plutôt que `localhost`** | Sous Windows, `localhost` ajoute deux secondes à chaque connexion. |
| **Tâches VS Code plutôt qu'un « dev container »** | Les commandes restent celles du cours (`docker compose`), lisibles et utilisables dans un terminal. |

## Limites

- **Chacun a son MLflow et sa base** : les runs ne sont pas partagés entre nous. Les CSV le sont (Git), et chacun recrée les mêmes runs en une commande. Pour un serveur commun, il suffit de mettre son adresse dans `MLFLOW_TRACKING_URI` (fichier `.env`) : le code ne change pas.
- **Identifiants de développement** : `signalbench` / `signalbench`, acceptables parce que les ports ne sont ouverts que sur la machine. À changer avant tout déploiement.
- **Le lien entre le conteneur de la démo et Ollama n'a été vérifié que sur son principe** : la machine de test n'avait pas Ollama. À confirmer sur un Mac de l'équipe (voir dépannage).

## Dépannage

| Symptôme | Cause et solution |
|---|---|
| `failed to connect to the docker API` | Docker Desktop n'est pas lancé. |
| `port is already allocated` | Un autre logiciel utilise le port. Changer `PORT_POSTGRES`, `PORT_MLFLOW` ou `PORT_DEMO` dans `.env`, puis relancer « Infra : démarrer ». |
| `password authentication failed` | Le mot de passe a été changé dans `.env` après le premier démarrage : PostgreSQL garde l'ancien dans son volume. Remettre l'ancien, ou tout effacer (`docker compose down -v`). |
| `la base « mlflow » n'existe pas` | Le volume date d'avant ce fichier d'initialisation. `docker compose down -v` puis redémarrer. |
| La démo affiche « grille.json introuvable » | Normal tant que l'étape 2 du notebook n'a pas créé `data/reference/grille.json`. |
| La démo affiche « Ollama est-il lancé ? » | Vérifier `ollama list` sur la machine. Sous Linux, lancer Ollama avec `OLLAMA_HOST=0.0.0.0`. Sinon, adapter `OLLAMA_URL_CONTENEUR` dans `.env`. |
| `[ABSENT] Ollama` dans la vérification | Ollama n'est pas lancé. Sans effet sur PostgreSQL et MLflow. |
| Une bibliothèque manque dans la démo | L'ajouter dans `docker/app/requirements.txt`, puis relancer « Infra : démarrer » (l'image est reconstruite). |

## Pour aller plus loin

- **Ajouter un service** (une API FastAPI, par exemple) : un bloc de plus dans `docker-compose.yml`, sur le modèle de `app`.
- **Changer de version de MLflow** : la changer aux trois endroits (`pyproject.toml` via `uv add`, `docker/app/requirements.txt`, `docker/mlflow/Dockerfile`).
- **Serveur MLflow partagé** : le cours MLflow (Hugging Face Spaces, NeonDB, S3) s'applique tel quel ; seule la variable `MLFLOW_TRACKING_URI` change dans le projet.
