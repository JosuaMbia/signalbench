"""
Envoie les résultats du projet à MLflow : un run par LLM comparé, un run par modèle entraîné.

Le script lit les fichiers produits par le notebook ; il ne relance aucun calcul.
Relançable à volonté : un run déjà envoyé à l'identique n'est pas renvoyé.

    uv run python scripts/journaliser_mlflow.py
    uv run python scripts/journaliser_mlflow.py --avec-modeles    (joint aussi CamemBERT, lourd)
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from signalbench import config, suivi  # noqa: E402


def afficher(bilan: dict) -> None:
    for nom, run_id in bilan.items():
        print(f"  {nom:<45} {'envoyé' if run_id else 'déjà présent'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Envoyer les résultats du projet à MLflow.")
    p.add_argument("--avec-modeles", action="store_true",
                   help="joint aussi les dossiers models/camembert_* (plusieurs centaines de Mo)")
    a = p.parse_args()

    print(f"Serveur MLflow : {config.MLFLOW_TRACKING_URI} · expérience : {config.MLFLOW_EXPERIENCE}")
    etapes = [("LLM du banc d'essai", suivi.journaliser_banc_essai),
              ("Modèles entraînés", lambda: suivi.journaliser_modeles_entraines(a.avec_modeles))]
    for titre, fonction in etapes:
        print(f"\n{titre}")
        try:
            afficher(fonction())
        except FileNotFoundError as e:
            print(f"  ignoré : {e}")
        except Exception as e:
            sys.exit(f"  Envoi impossible : {e}\nLe serveur MLflow est-il démarré ? (docker compose up -d)")
