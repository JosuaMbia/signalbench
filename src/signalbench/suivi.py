"""
Suivi des expériences dans MLflow (service "mlflow" de docker-compose.yml).

MLflow garde, pour chaque modèle évalué, un « run » : ses paramètres, ses scores et
ses fichiers. L'interface web permet ensuite de comparer les modèles côte à côte.

Ce module ne relance aucun calcul : il LIT les fichiers produits par le notebook
(data/benchmark/) et les envoie à MLflow. On peut donc l'utiliser après coup,
et le relancer sans créer de doublon (un run identique n'est pas renvoyé).

    1 run par LLM comparé          <- journal_llm.csv + messages_test.csv (+ notes_juge.csv)
    1 run par modèle entraîné      <- comparaison_finale.csv (TF-IDF, CamemBERT)

Utilisation :
    uv run python scripts/journaliser_mlflow.py

    from signalbench import suivi
    suivi.enregistrer_run("mon essai", {"lr": 3e-5}, {"f1_macro": 0.81})
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
from pathlib import Path

import pandas as pd

from signalbench import base, config

CRITERES_JUGE = ["politesse", "fidelite", "sobriete", "clarte"]


def configurer(experience: str | None = None):
    """Branche MLflow sur le serveur du projet et choisit l'expérience. Renvoie le module mlflow."""
    os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")      # message d'accueil inutile ici
    import mlflow

    mlflow.set_tracking_uri(config.MLFLOW_TRACKING_URI)
    mlflow.set_experiment(experience or config.MLFLOW_EXPERIENCE)
    return mlflow


def _empreinte(nom: str, params: dict, metriques: dict) -> str:
    """Résumé court du contenu d'un run : deux runs identiques ont la même empreinte."""
    contenu = json.dumps([nom, params, metriques], sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha1(contenu.encode("utf-8")).hexdigest()[:12]


def enregistrer_run(nom: str, params: dict, metriques: dict, tags: dict | None = None,
                    fichiers: list[Path] | None = None, dossiers: dict[str, Path] | None = None,
                    experience: str | None = None) -> str | None:
    """Envoie un run à MLflow. Renvoie son identifiant, ou None s'il existait déjà à l'identique.

    params    : ce qu'on a choisi (modèle, contexte, réglages)
    metriques : ce qu'on a mesuré (nombres uniquement ; les valeurs vides sont ignorées)
    fichiers  : fichiers à joindre au run
    dossiers  : dossiers à joindre, {nom dans MLflow: dossier sur le disque}
    """
    mlflow = configurer(experience)
    metriques = {k: round(float(v), 6) for k, v in metriques.items()
                 if v is not None and not math.isnan(float(v))}
    empreinte = _empreinte(nom, params, metriques)
    deja = mlflow.search_runs(filter_string=f"tags.empreinte = '{empreinte}'", output_format="list")
    if deja:
        return None
    with mlflow.start_run(run_name=nom) as run:
        mlflow.set_tags({"empreinte": empreinte, **(tags or {})})
        mlflow.log_params(params)
        mlflow.log_metrics(metriques)
        for fichier in fichiers or []:
            mlflow.log_artifact(str(fichier))
        for nom_dossier, dossier in (dossiers or {}).items():
            mlflow.log_artifacts(str(dossier), artifact_path=nom_dossier)
        return run.info.run_id


# ---------------------------------------------------------------------------
# 1. Les LLM du banc d'essai
# ---------------------------------------------------------------------------
def scores_banc_essai() -> pd.DataFrame:
    """Scores de chaque LLM, calculés comme à l'étape 5.1 du notebook.

    Une ligne par (modele, avec_contexte). Lève FileNotFoundError si le banc d'essai
    (étape 4 du notebook) n'a pas encore été lancé.
    """
    from sklearn.metrics import accuracy_score, f1_score

    journal_file = config.DATA_BENCHMARK / "journal_llm.csv"
    test_file = config.DATA_BENCHMARK / "messages_test.csv"
    for f in (journal_file, test_file):
        if not f.exists():
            raise FileNotFoundError(f"{f.name} introuvable : lancez les étapes 3 et 4 du notebook.")

    journal = pd.read_csv(journal_file).drop_duplicates(["message_id", "modele", "avec_contexte"], keep="last")
    test = pd.read_csv(test_file)
    res = journal.merge(test[["message_id", "type", "service"]], on="message_id", suffixes=("_predit", "_vrai"))
    res = res.rename(columns={"categorie": "categorie_predite", "type": "categorie_vraie"})
    for col in ["categorie_predite", "service_predit"]:
        res[col] = res[col].fillna("(aucune)")         # appel en erreur ou réponse illisible = réponse fausse
    for col in ["json_valide", "hors_liste"]:
        res[col] = res[col].fillna(False).astype(bool)

    lignes = []
    for (modele, contexte), g in res.groupby(["modele", "avec_contexte"]):
        lignes.append({
            "modele": modele,
            "avec_contexte": bool(contexte),
            "messages": len(g),
            "precision_categorie": accuracy_score(g["categorie_vraie"], g["categorie_predite"]),
            "f1_macro_categorie": f1_score(g["categorie_vraie"], g["categorie_predite"], average="macro", zero_division=0),
            "precision_service": accuracy_score(g["service_vrai"], g["service_predit"]),
            "f1_macro_service": f1_score(g["service_vrai"], g["service_predit"], average="macro", zero_division=0),
            "json_valide": g["json_valide"].mean(),
            "hors_liste": g["hors_liste"].mean(),
            "latence_mediane_s": g["latence_ms"].median() / 1000,
            "tokens_sortie_moyens": g["tokens_sortie"].mean(),
        })
    scores = pd.DataFrame(lignes)

    notes_file = config.DATA_BENCHMARK / "notes_juge.csv"       # notes du LLM juge (étape 5.4), si présentes
    if notes_file.exists():
        notes = pd.read_csv(notes_file)
        for c in CRITERES_JUGE:
            notes[c] = pd.to_numeric(notes[c], errors="coerce")
        moyennes = notes.groupby("modele")[CRITERES_JUGE].mean()
        moyennes["moyenne"] = moyennes.mean(axis=1)
        moyennes.columns = [f"note_juge_{c}" for c in moyennes.columns]
        # Le juge ne note que les réponses données avec contexte.
        scores = scores.merge(moyennes.reset_index().assign(avec_contexte=True),
                              on=["modele", "avec_contexte"], how="left")
    return scores


def journaliser_banc_essai() -> dict[str, str | None]:
    """Un run MLflow par LLM comparé. Renvoie {nom du run: identifiant, ou None si déjà présent}."""
    scores = scores_banc_essai()
    journal = pd.read_csv(config.DATA_BENCHMARK / "journal_llm.csv")
    bilan = {}
    for ligne in scores.to_dict("records"):
        modele, contexte = ligne.pop("modele"), ligne.pop("avec_contexte")
        nom = f"LLM {modele}" + ("" if contexte else " (sans contexte)")
        params = {
            "modele": modele,
            "famille": "LLM",
            "description": config.MODELES_COMPARES.get(modele, ""),
            "avec_contexte": contexte,
            "fournisseur": "ollama",
            "temperature": 0.0,
        }
        with tempfile.TemporaryDirectory() as tmp:
            extrait = Path(tmp) / "reponses.csv"            # les réponses de ce modèle, jointes au run
            journal[(journal["modele"] == modele) & (journal["avec_contexte"] == contexte)].to_csv(extrait, index=False)
            bilan[nom] = enregistrer_run(nom, params, ligne, tags={"etape": "4-5 banc d'essai"}, fichiers=[extrait])
    return bilan


# ---------------------------------------------------------------------------
# 2. Les modèles entraînés (TF-IDF, CamemBERT)
# ---------------------------------------------------------------------------
def journaliser_modeles_entraines(avec_modeles: bool = False) -> dict[str, str | None]:
    """Un run MLflow par modèle entraîné, lu dans comparaison_finale.csv (étape 6.3 du notebook).

    avec_modeles=True joint aussi les dossiers models/camembert_* (plusieurs centaines de Mo).
    """
    fichier = config.DATA_BENCHMARK / "comparaison_finale.csv"
    if not fichier.exists():
        raise FileNotFoundError("comparaison_finale.csv introuvable : lancez l'étape 6 du notebook.")
    comparaison = pd.read_csv(fichier)
    comparaison.columns = [base.nom_sql(c) for c in comparaison.columns]      # précision -> precision...
    entraines = comparaison[comparaison["type"] != "LLM"]

    bilan = {}
    for modele, g in entraines.groupby("modele"):
        metriques = {}
        for ligne in g.to_dict("records"):
            cible = base.nom_sql(ligne["cible"])                              # catégorie -> categorie
            metriques[f"precision_{cible}"] = ligne["precision"]
            metriques[f"f1_macro_{cible}"] = ligne["f1_macro"]
            metriques[f"ms_par_message_{cible}"] = ligne["ms_message"]
        est_camembert = "camembert" in modele.lower()
        params = {
            "modele": modele,
            "famille": "entraîné",
            "modele_de_base": config.MODELE_CAMEMBERT if est_camembert else "TF-IDF + régression logistique",
            "seed": config.SEED,
        }
        dossiers = {}
        if avec_modeles and est_camembert:
            dossiers = {d.name: d for d in sorted(config.MODELS_DIR.glob("camembert_*")) if d.is_dir()}
        bilan[modele] = enregistrer_run(modele, params, metriques, tags={"etape": "6 modèle entraîné"},
                                        fichiers=[fichier], dossiers=dossiers)
    return bilan
