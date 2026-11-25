"""
Vérifie que les services locaux répondent : PostgreSQL, MLflow, Ollama.

À lancer après `docker compose up -d` :
    uv run python scripts/verifier_infra.py

Le script écrit un run de test dans MLflow (expérience « verification_infra »),
avec un paramètre, une métrique et un fichier, puis le relit.
Code de sortie 0 si PostgreSQL et MLflow fonctionnent, 1 sinon.
Ollama est signalé mais n'est pas bloquant (il n'est pas dans Docker).
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from signalbench import config  # noqa: E402


def verifier_postgres() -> str:
    from sqlalchemy import text

    from signalbench import base
    with base.moteur().connect() as cx:
        version = cx.execute(text("SHOW server_version")).scalar()
        bases = [b for (b,) in cx.execute(text("SELECT datname FROM pg_database WHERE NOT datistemplate"))]
        tables = cx.execute(text("SELECT count(*) FROM information_schema.tables "
                                 "WHERE table_schema = 'public'")).scalar()
    if "mlflow" not in bases:
        raise RuntimeError("la base « mlflow » n'existe pas (voir docs/infrastructure.md, dépannage)")
    return f"PostgreSQL {version} · bases : {', '.join(sorted(bases))} · {tables} table(s) du projet"


def verifier_mlflow() -> str:
    from signalbench import suivi
    mlflow = suivi.configurer("verification_infra")
    with tempfile.TemporaryDirectory() as tmp:
        fichier = Path(tmp) / "bonjour.txt"
        fichier.write_text("Fichier de test envoyé par scripts/verifier_infra.py", encoding="utf-8")
        with mlflow.start_run(run_name="test de connexion") as run:
            mlflow.log_param("origine", "verifier_infra.py")
            mlflow.log_metric("valeur_test", 1.0)
            mlflow.log_artifact(str(fichier))
    relu = mlflow.get_run(run.info.run_id)
    fichiers = [f.path for f in mlflow.MlflowClient().list_artifacts(run.info.run_id)]
    if relu.data.metrics.get("valeur_test") != 1.0 or "bonjour.txt" not in fichiers:
        raise RuntimeError("le run de test n'a pas été relu correctement")
    return f"MLflow {mlflow.__version__} · run écrit et relu (paramètre, métrique, fichier)"


def verifier_ollama() -> str:
    import requests
    modeles = [m["name"] for m in requests.get(f"{config.OLLAMA_URL}/api/tags", timeout=5).json()["models"]]
    return f"Ollama · {len(modeles)} modèle(s) installé(s)"


if __name__ == "__main__":
    controles = [("PostgreSQL", config.DATABASE_URL.split("@")[-1], verifier_postgres, True),
                 ("MLflow", config.MLFLOW_TRACKING_URI, verifier_mlflow, True),
                 ("Ollama", config.OLLAMA_URL, verifier_ollama, False)]
    echec = False
    for nom, adresse, controle, bloquant in controles:
        try:
            print(f"[OK]      {controle()}")
        except Exception as e:
            cause = str(e).splitlines()[0][:160]
            if bloquant:
                echec = True
                print(f"[ECHEC]   {nom} ({adresse}) : {cause}")
            else:
                print(f"[ABSENT]  {nom} ({adresse}) : {cause}")
    print("\nInterface MLflow :", config.MLFLOW_TRACKING_URI)
    sys.exit(1 if echec else 0)
