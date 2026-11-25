"""
Application SignalBench : la démo de la soutenance, en trois pages.

  - Chatbot    : un message d'habitant traité par l'architecture recommandée
                 (CamemBERT classe, le référentiel donne le délai, un LLM rédige),
                 ou par un seul LLM, pour comparer ;
  - Benchmark  : les résultats du banc d'essai, interactifs ;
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

st.set_page_config(page_title="SignalBench", page_icon="🏛️", layout="wide")

page = st.navigation([
    st.Page("vues/chatbot.py", title="Chatbot", icon="💬", default=True),
    st.Page("vues/benchmark.py", title="Benchmark", icon="📊"),
    st.Page("vues/test_reel.py", title="Test réel", icon="🧪"),
])
st.sidebar.caption("SignalBench · Jedha, certification Architecte en IA · données Dans Ma Rue (Ville de Paris)")
page.run()
