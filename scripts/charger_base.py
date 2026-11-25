"""
Copie les CSV du projet (data/benchmark/ et le référentiel des services) dans PostgreSQL.

Relançable à volonté : chaque table est remplacée, jamais doublée.

    uv run python scripts/charger_base.py                       (depuis la machine)
    docker compose run --rm app python scripts/charger_base.py  (depuis le conteneur)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from signalbench import base  # noqa: E402

if __name__ == "__main__":
    try:
        bilan = base.charger_csv()
    except Exception as e:
        sys.exit(f"Chargement impossible : {e}\nLa base est-elle démarrée ? (docker compose up -d)")

    if not bilan:
        print("Aucun CSV à charger.")
    for table, lignes in bilan.items():
        print(f"  {table:<28} {lignes:>7} lignes")
    if "journal_llm" in bilan and "messages_test" in bilan:
        print(f"\nVue de synthèse {base.VUE_SCORES} :")
        print(base.lire(f"SELECT * FROM {base.VUE_SCORES}").to_string(index=False))
    else:
        print(f"\nLa vue {base.VUE_SCORES} sera créée quand le banc d'essai (étape 4 du notebook) aura tourné.")
