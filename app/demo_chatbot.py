"""
Application SignalBench : la démo de la soutenance, en cinq pages.

  - Accueil    : le projet et ses chiffres clés, l'architecture recommandée ;
  - Chatbot    : à gauche ce que voit l'habitant (conversation), à droite ce que voit
                 l'agent de la mairie (catégorie, service, confiance, délai, temps) ;
  - Duel       : le même message traité en parallèle par l'architecture recommandée
                 et par un seul LLM, chronomètre en main ;
  - Benchmark  : les résultats du banc d'essai, interactifs ;
  - Architecture : le schéma interactif du parcours de la donnée ;
  - Mots       : le nuage des mots des signalements, filtrable (catégorie, objets, saison, arrondissement) ;
  - Test réel  : de vraies personnes écrivent un signalement et corrigent le chatbot.
                 Les tests sont enregistrés dans data/benchmark/tests_reels.csv.

Lancement, depuis la racine du dépôt (Ollama doit être lancé pour le chatbot) :
    uv run streamlit run app/demo_chatbot.py
ou dans Docker : tâche VS Code « Infra : démarrer », puis http://127.0.0.1:8501
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

APP = Path(__file__).resolve().parent
st.set_page_config(page_title="SignalBench", page_icon=str(APP / "static" / "logo_icone.png"), layout="wide")

from interface import ArretPage, bandeau, barre_laterale, pied_de_page, style_global   # noqa: E402  (app/ est dans le chemin)

pages = [
    st.Page("vues/accueil.py", title="Accueil", icon="🏛️", default=True),
    st.Page("vues/chatbot.py", title="Chatbot", icon="💬"),
    st.Page("vues/duel.py", title="Duel", icon="⚡"),
    st.Page("vues/benchmark.py", title="Benchmark", icon="📊"),
    st.Page("vues/mots.py", title="Mots", icon="☁️"),
    st.Page("vues/architecture.py", title="Architecture", icon="🗺️"),
    st.Page("vues/test_reel.py", title="Test réel", icon="🧪"),
]
# Menu automatique masqué : la barre latérale affiche le logo en haut, puis son propre menu (interface.py).
page = st.navigation(pages, position="hidden")
barre_laterale(pages)

style_global()
bandeau()
try:
    page.run()
except ArretPage:          # une page s'arrête plus tôt (bouton pas encore cliqué, pas de données...)
    pass
pied_de_page()
