"""
Configuration centrale du projet : chemins des dossiers et modèles utilisés.

Pour changer un modèle ou un chemin, on le change ICI, une seule fois :
le notebook, le chatbot et la démo lisent tous ce fichier.
"""
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Chemins (calculés à partir de l'emplacement de ce fichier : src/signalbench/config.py)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]            # racine du dépôt signalbench/


def _charger_env(fichier: Path) -> None:
    """Lit le fichier .env (s'il existe) et en fait des variables d'environnement.

    Une variable déjà définie n'est jamais écrasée : dans un conteneur Docker,
    ce sont les valeurs données par docker-compose.yml qui comptent.
    """
    if not fichier.exists():
        return
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            nom, valeur = ligne.split("=", 1)
            os.environ.setdefault(nom.strip(), valeur.strip().strip('"').strip("'"))


_charger_env(ROOT / ".env")

DATA_RAW = ROOT / "data" / "raw"                      # CSV Dans Ma Rue téléchargé (non versionné)
DATA_PROCESSED = ROOT / "data" / "processed"          # signalements nettoyés (non versionné)
DATA_REFERENCE = ROOT / "data" / "reference"          # grille, fiches et délais des services (versionné)
DATA_BENCHMARK = ROOT / "data" / "benchmark"          # messages, journal des LLM, notes (versionné)
MODELS_DIR = ROOT / "models"                          # modèles entraînés (non versionné)
FIGURES_DIR = ROOT / "reports" / "figures"            # graphiques du rapport

FICHIER_SIGNALEMENTS = DATA_RAW / "dans-ma-rue-2026.csv"

# ---------------------------------------------------------------------------
# Ollama : les LLM tournent sur le Mac
# ---------------------------------------------------------------------------
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")   # modifiable dans .env

# ---------------------------------------------------------------------------
# Services locaux lancés par docker-compose.yml (voir docs/infrastructure.md)
# Les valeurs viennent du fichier .env ; sans .env, les valeurs par défaut s'appliquent.
# On écrit 127.0.0.1 et non localhost : sous Windows, localhost ajoute 2 s à chaque connexion.
# ---------------------------------------------------------------------------
MLFLOW_TRACKING_URI = (os.getenv("MLFLOW_TRACKING_URI")
                       or f"http://127.0.0.1:{os.getenv('PORT_MLFLOW', '5050')}")
MLFLOW_EXPERIENCE = "signalbench"                     # nom de l'expérience dans MLflow

DATABASE_URL = (
    "postgresql+psycopg2://"
    f"{os.getenv('POSTGRES_USER', 'signalbench')}:{os.getenv('POSTGRES_PASSWORD', 'signalbench')}"
    f"@{os.getenv('POSTGRES_HOST', '127.0.0.1')}"
    f":{os.getenv('POSTGRES_PORT') or os.getenv('PORT_POSTGRES', '5435')}"
    f"/{os.getenv('POSTGRES_DB', 'signalbench')}"
)

# Les 4 LLM comparés : 4 éditeurs différents, 4 tailles différentes.
# Clé = nom exact dans Ollama (commande `ollama pull <nom>`), valeur = description.
MODELES_COMPARES = {
    "mistral-small3.2": "Mistral Small 3.2 · Mistral AI (France) · 24 milliards de paramètres",
    "gpt-oss:20b":      "gpt-oss 20B · OpenAI · 20 milliards · modèle de raisonnement",
    "gemma4":           "Gemma 4 12B · Google · 12 milliards",
    "llama3.1:8b":      "Llama 3.1 8B · Meta · 8 milliards",
}

# Générateur des messages d'habitants et juge des réponses : famille Qwen,
# volontairement DIFFÉRENTE des modèles comparés (évite qu'un modèle soit avantagé
# sur des textes qu'il a lui-même écrits).
MODELE_GENERATEUR = "qwen3.5:9b"      # rapide : produit des milliers de messages
MODELE_JUGE = "qwen3.6:27b"           # plus gros : plus fiable pour noter

# Modèle entraîné par l'équipe : CamemBERT, le BERT français
MODELE_CAMEMBERT = "almanach/camembert-base"

# Architecture recommandée (reports/resultats.md) : CamemBERT classe et route,
# ce LLM rédige la réponse au riverain (meilleure note de qualité au banc d'essai).
MODELE_REDACTEUR = "mistral-small3.2"

# Plafond de précision du routage, mesuré à l'étape 2.1 du notebook sur les données 2026 :
# une sous-catégorie part au même service dans 98,2 % des cas (meilleur score possible).
PLAFOND_ROUTAGE = 0.982

SEED = 42                             # même tirage aléatoire à chaque exécution
