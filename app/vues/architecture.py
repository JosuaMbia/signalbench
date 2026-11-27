"""Page « Architecture » : le parcours de la donnée, en schéma interactif.

Le schéma est une page HTML autonome (HTML + CSS + JavaScript), rangée dans app/static/ pour être
copiée dans l'image Docker. Elle est affichée dans un cadre (iframe) pour que ses boutons fonctionnent.
"""
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

SCHEMA = Path(__file__).resolve().parents[1] / "static" / "parcours_donnee.html"

st.title("🗺️ Architecture")
st.caption("Les deux entrées du projet (la base Dans Ma Rue et le message de l'habitant) et le chemin de la donnée, "
           "case par case. Cliquez sur une case, ou suivez une entrée pas à pas.")

if SCHEMA.exists():
    components.html(SCHEMA.read_text(encoding="utf-8"), height=1900, scrolling=True)
else:
    st.error("Schéma introuvable : app/static/parcours_donnee.html")
