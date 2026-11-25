"""
Base PostgreSQL du projet (service "db" de docker-compose.yml).

Les fichiers CSV de data/benchmark/ restent LA référence : ils sont partagés par Git.
La base en est une copie, rechargée à la demande, qui sert à interroger les résultats
en SQL (jointures, agrégats, vue de synthèse).

Chaque CSV devient une table du même nom :
    data/benchmark/journal_llm.csv            -> table journal_llm
    data/benchmark/messages_test.csv          -> table messages_test
    data/reference/referentiel_services.csv   -> table referentiel_services
    ...

Recharger remplace les tables : on peut relancer autant de fois qu'on veut, sans doublon.

Utilisation :
    uv run python scripts/charger_base.py

    from signalbench import base
    base.lire("SELECT * FROM v_scores_llm")
"""
from __future__ import annotations

import re
import unicodedata

import pandas as pd
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine

from signalbench import config

VUE_SCORES = "v_scores_llm"

# Vue de synthèse : justesse et rapidité de chaque LLM, calculées en SQL.
# Même règle que le notebook (étape 5.1) : si un appel a été relancé, on garde le dernier,
# et une réponse absente ou illisible compte comme fausse.
SQL_VUE_SCORES = f"""
CREATE VIEW {VUE_SCORES} AS
WITH dernier_appel AS (
    SELECT DISTINCT ON (message_id, modele, avec_contexte) *
    FROM journal_llm
    ORDER BY message_id, modele, avec_contexte, ligne DESC
)
SELECT
    j.modele,
    j.avec_contexte,
    COUNT(*)                                                             AS messages,
    ROUND(AVG(COALESCE(j.categorie = m.type, FALSE)::int), 3)            AS precision_categorie,
    ROUND(AVG(COALESCE(j.service = m.service, FALSE)::int), 3)           AS precision_service,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY j.latence_ms) / 1000)::numeric, 2)
                                                                         AS latence_mediane_s
FROM dernier_appel j
JOIN messages_test m USING (message_id)
GROUP BY j.modele, j.avec_contexte
ORDER BY precision_categorie DESC
"""


def moteur() -> Engine:
    """Connexion à la base (adresse construite dans config.py à partir du fichier .env)."""
    return create_engine(config.DATABASE_URL, future=True)


def nom_sql(texte: str) -> str:
    """Nom utilisable tel quel en SQL : 'ms / message' -> 'ms_message', 'précision' -> 'precision'."""
    sans_accent = unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sans_accent.lower()).strip("_") or "colonne"


def fichiers_a_charger() -> list[tuple[str, object, str]]:
    """Liste (table, fichier, séparateur) des CSV présents sur le disque."""
    sources = [(nom_sql(f.stem), f, ",") for f in sorted(config.DATA_BENCHMARK.glob("*.csv"))]
    referentiel = config.DATA_REFERENCE / "referentiel_services.csv"
    if referentiel.exists():
        sources.append(("referentiel_services", referentiel, ";"))
    return sources


def charger_csv(engine: Engine | None = None) -> dict[str, int]:
    """Copie chaque CSV dans une table (remplacée si elle existe). Renvoie {table: nombre de lignes}."""
    engine = engine or moteur()
    bilan = {}
    with engine.begin() as cx:
        cx.execute(text(f"DROP VIEW IF EXISTS {VUE_SCORES}"))    # la vue dépend des tables remplacées
    for table, fichier, separateur in fichiers_a_charger():
        df = pd.read_csv(fichier, sep=separateur, encoding="utf-8-sig")
        df.columns = [nom_sql(c) for c in df.columns]
        df.index.name = "ligne"                                  # ordre des lignes du fichier
        df.to_sql(table, engine, if_exists="replace", index=True, chunksize=1000, method="multi")
        bilan[table] = len(df)
    creer_vue_scores(engine)
    return bilan


def creer_vue_scores(engine: Engine | None = None) -> bool:
    """Crée la vue de synthèse si les tables nécessaires sont là. Renvoie True si elle existe."""
    engine = engine or moteur()
    tables = set(inspect(engine).get_table_names())
    if not {"journal_llm", "messages_test"} <= tables:
        return False
    with engine.begin() as cx:
        cx.execute(text(f"DROP VIEW IF EXISTS {VUE_SCORES}"))
        cx.execute(text(SQL_VUE_SCORES))
    return True


def lire(sql: str, engine: Engine | None = None) -> pd.DataFrame:
    """Exécute une requête SELECT et renvoie le résultat dans un DataFrame."""
    with (engine or moteur()).connect() as cx:
        return pd.read_sql(text(sql), cx)
