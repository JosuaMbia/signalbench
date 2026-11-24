#!/usr/bin/env bash
# =============================================================================
# Réorganise l'ancien dépôt « IA Price » selon la nouvelle structure SignalBench.
# À lancer UNE SEULE FOIS, depuis la racine du dépôt :
#     bash scripts/migration_vers_signalbench.sh
#
# - Les fichiers suivis par Git sont déplacés avec `git mv` (leur historique est conservé).
# - Rien n'est supprimé définitivement : les anciens documents vont dans docs/archives/,
#   les anciennes données dérivées dans data/processed/archives/.
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d .git ]; then
  echo "Erreur : lancez ce script depuis le dépôt Git du projet." >&2
  exit 1
fi

est_suivi() { git ls-files --error-unmatch "$1" >/dev/null 2>&1; }

deplacer() {            # deplacer <source> <destination>
  local src="$1" dst="$2"
  [ -e "$src" ] || return 0
  mkdir -p "$(dirname "$dst")"
  if est_suivi "$src"; then git mv -k "$src" "$dst"; else mv "$src" "$dst"; fi
  echo "  déplacé : $src -> $dst"
}

retirer_de_git() {      # pour un fichier remplacé par une nouvelle version ailleurs
  local f="$1"
  [ -e "$f" ] || return 0
  if est_suivi "$f"; then git rm -q "$f"; else rm "$f"; fi
  echo "  retiré  : $f (remplacé, toujours visible dans l'historique Git)"
}

echo "1. Données brutes"
deplacer "src/dans-ma-rue 2026.csv" "data/raw/dans-ma-rue-2026.csv"
deplacer "src/dans-ma-rue 2025.csv" "data/raw/archives/dans-ma-rue-2025.csv"
deplacer "src/dans-ma-rue 2024.csv" "data/raw/archives/dans-ma-rue-2024.csv"
retirer_de_git "src/README.md"

echo "2. Anciennes données dérivées (2024-2026)"
deplacer "data/signalements_clean.parquet" "data/processed/archives/signalements_clean_2024_2026.parquet"
deplacer "data/grille.json"               "data/processed/archives/grille_2024_2026.json"
deplacer "data/fiches_services.md"        "data/processed/archives/fiches_services_2024_2026.md"

echo "3. Anciens notebooks"
deplacer "03_notebooks/01_etl_signalements.ipynb" "notebooks/archives/01_etl_signalements.ipynb"
deplacer "03_notebooks/02_jeu_de_test.ipynb"      "notebooks/archives/02_jeu_de_test.ipynb"
deplacer "03_notebooks/etl sigalement.ipynb"      "notebooks/archives/exploration_signalements.ipynb"

echo "4. Anciens documents IA Price"
deplacer "01_enonce/projet_fr.md"  "docs/archives/ia_price_projet_fr.md"
deplacer "01_enonce/projet_en.md"  "docs/archives/ia_price_projet_en.md"
deplacer "01_enonce/livrables.md"  "docs/archives/ia_price_livrables.md"
for f in 01_enonce/fiches/*.pdf; do [ -e "$f" ] && deplacer "$f" "docs/archives/fiches/$(basename "$f")"; done
deplacer "02_glossaire/glossaire.md" "docs/archives/ia_price_glossaire.md"
retirer_de_git "02_glossaire/services_dans_ma_rue.pdf"
for f in diagrams/pdf/* diagrams/png/*; do [ -e "$f" ] && deplacer "$f" "docs/archives/schemas/$(basename "$f")"; done
deplacer "sql/ia_price_schema.sql" "docs/archives/ia_price_schema.sql"

echo "5. Ancien code du chatbot (remplacé par src/signalbench/chatbot.py)"
retirer_de_git "app/chatbot.py"
retirer_de_git "app/referentiel_services.csv"

echo "6. Dossiers vides"
for d in 01_enonce/fiches 01_enonce 02_glossaire 03_notebooks diagrams/pdf diagrams/png diagrams sql; do
  [ -d "$d" ] || continue
  find "$d" -name .DS_Store -delete
  rmdir "$d" 2>/dev/null && echo "  supprimé : $d/" || echo "  conservé (non vide) : $d/"
done

echo
echo "Réorganisation terminée. Vérifiez avec :  git status"
echo "Puis enregistrez :"
echo "  git add -A"
echo "  git commit -m \"Nouvelle structure SignalBench\""
echo "  git push"
