"""
Lecture des résultats du banc d'essai, pour la page « Benchmark » de la démo et les tests réels.

Tout est recalculé à partir des CSV de data/benchmark/ (la référence partagée par Git),
avec les mêmes règles que le notebook (étape 5) : si un appel a été relancé, on garde le
dernier ; une réponse absente ou illisible compte comme fausse.
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

from signalbench import config

FICHIER_TESTS_REELS = config.DATA_BENCHMARK / "tests_reels.csv"

# Prix OpenRouter relevés en novembre 2026, en $ par million de tokens (entrée, sortie).
# Ils servent seulement à estimer ce que coûterait une API payante (étape 7 du notebook).
PRIX_API = {
    "mistral-small3.2": (0.075, 0.20),
    "gpt-oss:20b": (0.07, 0.20),
    "gemma4": (0.05, 0.19),
    "llama3.1:8b": (0.02, 0.04),
}
VOLUME_MENSUEL = 78_491          # signalements par mois en moyenne (étape 1 du notebook)
CRITERES_JUGE = ["politesse", "fidelite", "sobriete", "clarte"]


def _lire(nom: str) -> pd.DataFrame | None:
    fichier = config.DATA_BENCHMARK / nom
    return pd.read_csv(fichier) if fichier.exists() else None


def reponses_llm() -> pd.DataFrame | None:
    """Une ligne par (message de test, LLM) : prédiction, vérité, latence, tokens."""
    journal, test = _lire("journal_llm.csv"), _lire("messages_test.csv")
    if journal is None or test is None:
        return None
    journal = journal.drop_duplicates(["message_id", "modele", "avec_contexte"], keep="last")
    journal = journal[journal["avec_contexte"].astype(str).str.lower().isin(["true", "1"])]
    res = journal.merge(test[["message_id", "message", "type", "service", "longueur_cible", "ton"]],
                        on="message_id", suffixes=("_predit", "_vrai"))
    res = res.rename(columns={"categorie": "categorie_predite", "type": "categorie_vraie"})
    for col in ["categorie_predite", "service_predit"]:
        res[col] = res[col].fillna("(aucune)")
    res["categorie_juste"] = res["categorie_predite"] == res["categorie_vraie"]
    res["service_juste"] = res["service_predit"] == res["service_vrai"]
    return res


def scores_llm(res: pd.DataFrame) -> pd.DataFrame:
    """Justesse, format et rapidité de chaque LLM (comme l'étape 5.1)."""
    lignes = []
    for modele, g in res.groupby("modele"):
        lignes.append({
            "modèle": modele,
            "précision catégorie": accuracy_score(g["categorie_vraie"], g["categorie_predite"]),
            "F1 macro catégorie": f1_score(g["categorie_vraie"], g["categorie_predite"], average="macro", zero_division=0),
            "précision service": accuracy_score(g["service_vrai"], g["service_predit"]),
            "F1 macro service": f1_score(g["service_vrai"], g["service_predit"], average="macro", zero_division=0),
            "JSON valide": g["json_valide"].astype(str).str.lower().isin(["true", "1"]).mean(),
            "latence médiane (s)": g["latence_ms"].median() / 1000,
        })
    return pd.DataFrame(lignes).set_index("modèle").sort_values("F1 macro catégorie", ascending=False)


def comparaison_complete() -> pd.DataFrame | None:
    """LLM et modèles entraînés côte à côte (comme l'étape 6.3) : une ligne par modèle."""
    comp = _lire("comparaison_finale.csv")
    if comp is None:
        return None
    comp["cible"] = comp["cible"].str.replace("é", "e")
    large = comp.pivot_table(index=["modele", "type"], columns="cible",
                             values=["précision", "F1 macro", "ms / message"], aggfunc="first")
    sortie = pd.DataFrame({
        "famille": large.index.get_level_values("type"),
        "F1 macro catégorie": large[("F1 macro", "categorie")].values,
        "précision catégorie": large[("précision", "categorie")].values,
        "précision service": large[("précision", "service")].values,
        "F1 macro service": large[("F1 macro", "service")].values,
        "ms par message": large[("ms / message", "categorie")].values,
    }, index=large.index.get_level_values("modele"))
    sortie.index.name = "modèle"
    return sortie.sort_values("F1 macro catégorie", ascending=False)


def robustesse(res: pd.DataFrame, critere: str) -> pd.DataFrame:
    """Part de catégories justes selon la longueur ou le ton du message (étape 5.3)."""
    return res.pivot_table(index="modele", columns=critere, values="categorie_juste", aggfunc="mean")


def notes_juge() -> pd.DataFrame | None:
    notes = _lire("notes_juge.csv")
    if notes is None:
        return None
    for c in CRITERES_JUGE:
        notes[c] = pd.to_numeric(notes[c], errors="coerce")
    tableau = notes.groupby("modele")[CRITERES_JUGE].mean()
    tableau["moyenne"] = tableau.mean(axis=1)
    return tableau.sort_values("moyenne", ascending=False)


def accord_juge() -> dict | None:
    """Accord entre le juge et la notation humaine (étape 5.5)."""
    verif, notes = _lire("verification_juge.csv"), _lire("notes_juge.csv")
    if verif is None or notes is None:
        return None
    v = verif.merge(notes, on=["message_id", "modele"])
    v["note_humaine"] = pd.to_numeric(v["note_humaine"], errors="coerce")
    v["note_juge"] = v[CRITERES_JUGE].apply(pd.to_numeric, errors="coerce").mean(axis=1)
    v = v.dropna(subset=["note_humaine", "note_juge"])
    if len(v) < 5:
        return None
    return {"reponses": len(v),
            "spearman": v["note_humaine"].corr(v["note_juge"], method="spearman"),
            "identiques": int((v["note_humaine"].round() == v["note_juge"].round()).sum()),
            "moyenne_humaine": v["note_humaine"].mean(), "moyenne_juge": v["note_juge"].mean()}


def couts(res: pd.DataFrame) -> pd.DataFrame:
    """Coût estimé si la mairie passait par une API payante (étape 7)."""
    lignes = []
    for modele, g in res.groupby("modele"):
        entree, sortie = g["tokens_entree"].mean(), g["tokens_sortie"].mean()
        prix = PRIX_API.get(modele)
        cout = (entree * prix[0] + sortie * prix[1]) / 1e6 if prix else None
        lignes.append({"modèle": modele, "tokens entrée moyens": round(entree), "tokens sortie moyens": round(sortie),
                       "coût pour 1 000 messages ($)": cout * 1000 if cout else None,
                       f"coût par mois ({VOLUME_MENSUEL:_} messages, $)".replace("_", " "):
                           cout * VOLUME_MENSUEL if cout else None})
    return pd.DataFrame(lignes).set_index("modèle").sort_values("coût pour 1 000 messages ($)")


# ---------------------------------------------------------------------------
# Tests réels : messages écrits par de vraies personnes dans la démo
# ---------------------------------------------------------------------------
def lire_tests_reels() -> pd.DataFrame:
    if not FICHIER_TESTS_REELS.exists():
        return pd.DataFrame()
    return pd.read_csv(FICHIER_TESTS_REELS)


def enregistrer_test_reel(ligne: dict) -> None:
    """Ajoute un test à data/benchmark/tests_reels.csv (créé au premier test)."""
    ligne = {"date": datetime.now().isoformat(timespec="seconds"), **ligne}
    pd.DataFrame([ligne]).to_csv(FICHIER_TESTS_REELS, mode="a", index=False,
                                 header=not FICHIER_TESTS_REELS.exists())


def scores_tests_reels(tests: pd.DataFrame) -> pd.DataFrame:
    """Justesse de chaque système sur les messages réels (vérité = correction du testeur)."""
    lignes = []
    systemes = [("Architecture recommandée", "categorie_predite", "service_predit"),
                ("LLM seul", "llm_categorie", "llm_service")]
    for nom, col_cat, col_serv in systemes:
        if col_cat not in tests:
            continue
        t = tests.dropna(subset=[col_cat])
        if t.empty:
            continue
        lignes.append({"système": nom, "messages": len(t),
                       "bonne catégorie": (t[col_cat] == t["categorie_vraie"]).mean(),
                       "bon service": (t[col_serv] == t["service_vrai"]).mean()})
    return pd.DataFrame(lignes).set_index("système") if lignes else pd.DataFrame()


# ---------------------------------------------------------------------------
# Carte : les signalements réels par arrondissement et par catégorie
# ---------------------------------------------------------------------------
FICHIER_ARRONDISSEMENTS = config.DATA_REFERENCE / "signalements_par_arrondissement.csv"
GEOJSON_ARRONDISSEMENTS = config.DATA_REFERENCE / "arrondissements.geojson"


def signalements_par_arrondissement() -> pd.DataFrame | None:
    """Nombre de signalements par arrondissement (1 à 20) et par catégorie.

    Calculé une seule fois à partir de data/processed/signalements_2026.parquet (étape 1 du notebook),
    puis enregistré dans data/reference/signalements_par_arrondissement.csv : ce petit fichier est
    partagé par Git, la démo fonctionne donc aussi sans les 1,5 million de lignes (Docker, collaborateurs).
    """
    if FICHIER_ARRONDISSEMENTS.exists():
        return pd.read_csv(FICHIER_ARRONDISSEMENTS)
    parquet = config.DATA_PROCESSED / "signalements_2026.parquet"
    if not parquet.exists():
        return None
    try:
        df = pd.read_parquet(parquet, columns=["type", "arrondissement"])
    except Exception:                                       # pyarrow absent, fichier illisible...
        return None
    arr = pd.to_numeric(df["arrondissement"], errors="coerce")
    arr = arr.where(arr <= 20, arr % 100)                   # 75011 -> 11, au cas où
    df = df.assign(arrondissement=arr)
    df = df[df["arrondissement"].between(1, 20)]
    agg = df.groupby(["arrondissement", "type"]).size().rename("signalements").reset_index()
    agg["arrondissement"] = agg["arrondissement"].astype(int)
    agg.to_csv(FICHIER_ARRONDISSEMENTS, index=False)
    return agg


# ---------------------------------------------------------------------------
# Nuage de mots : les signalements par sous-catégorie, arrondissement et mois
# ---------------------------------------------------------------------------
FICHIER_SOUSTYPES = config.DATA_REFERENCE / "signalements_par_soustype.csv.gz"


def signalements_par_soustype() -> pd.DataFrame | None:
    """Nombre de signalements par arrondissement (1 à 20), catégorie, sous-catégorie et mois (« 2025-06 »).

    Même principe que la carte : calculé une seule fois à partir de data/processed/signalements_2026.parquet
    (étape 1 du notebook), puis enregistré compressé dans data/reference/ (environ 300 Ko, partagé par Git).
    Sert à la page « Mots » de la démo (nuage de mots filtrable).
    """
    if FICHIER_SOUSTYPES.exists():
        return pd.read_csv(FICHIER_SOUSTYPES)
    parquet = config.DATA_PROCESSED / "signalements_2026.parquet"
    if not parquet.exists():
        return None
    try:
        df = pd.read_parquet(parquet, columns=["type", "soustype", "arrondissement", "mois"])
    except Exception:                                       # pyarrow absent, fichier illisible...
        return None
    arr = pd.to_numeric(df["arrondissement"], errors="coerce")
    arr = arr.where(arr <= 20, arr % 100)                   # 75011 -> 11, au cas où
    df = df.assign(arrondissement=arr)
    df = df[df["arrondissement"].between(1, 20)]
    agg = (df.groupby(["arrondissement", "type", "soustype", "mois"]).size()
             .rename("signalements").reset_index())
    agg["arrondissement"] = agg["arrondissement"].astype(int)
    agg.to_csv(FICHIER_SOUSTYPES, index=False)              # .gz : compressé automatiquement
    return agg
