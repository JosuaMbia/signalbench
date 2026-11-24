"""
Démo du chatbot pour la soutenance : on tape un message d'habitant, on choisit le LLM,
et on voit la réponse envoyée au riverain, la décision du chatbot et sa rapidité.

Lancement, depuis la racine du dépôt (Ollama doit être lancé) :
    streamlit run app/demo_chatbot.py
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from signalbench import config  # noqa: E402
from signalbench.chatbot import LONGUEURS_REPONSE, services_sans_referentiel, traiter_signalement  # noqa: E402

st.set_page_config(page_title="SignalBench · Chatbot des signalements", page_icon="🏛️")
st.title("Chatbot des signalements")
st.caption("SignalBench · le même message d'habitant, traité par différents LLM.")

try:
    if manquants := services_sans_referentiel():
        st.warning(f"Services sans délai dans data/reference/referentiel_services.csv : {', '.join(manquants)}")
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

message = st.text_area("Message de l'habitant",
                       "Bonjour, depuis trois jours un vieux matelas et une chaise cassée bloquent le trottoir "
                       "rue du Temple. On ne peut plus passer avec une poussette.", height=120)

col1, col2 = st.columns(2)
modele = col1.selectbox("LLM (Ollama, sur le Mac)", list(config.MODELES_COMPARES),
                        format_func=lambda m: config.MODELES_COMPARES[m])
longueur = col2.radio("Réponse au riverain", list(LONGUEURS_REPONSE), horizontal=True)
avec_contexte = st.checkbox("Ajouter les fiches des services à la consigne", value=True)

if st.button("Traiter le signalement", type="primary") and message.strip():
    with st.spinner(f"{modele} réfléchit..."):
        try:
            r = traiter_signalement(message, modele, "ollama", avec_contexte, longueur)
        except Exception as e:
            st.error(f"Erreur : {e}. Ollama est-il lancé, et le modèle téléchargé (ollama list) ?")
            st.stop()

    st.subheader("Réponse envoyée au riverain")
    with st.chat_message("assistant"):
        st.write(r["message_habitant"])
    if "exemple" in r["delai_source"]:
        st.caption("Délais d'exemple, à remplacer par les engagements validés par la mairie.")
    if not r["json_valide"]:
        st.warning("Le LLM n'a pas respecté le format JSON demandé : réponse par défaut.")

    st.subheader("Décision du chatbot")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Catégorie", r["categorie"] or "non reconnue")
    c2.metric("Service", r["service"] or "non reconnu")
    c3.metric("Urgence", r["urgence"] or "?")
    c4.metric("Délai annoncé", r["delai"])

    st.subheader("Mesures")
    m1, m2, m3 = st.columns(3)
    m1.metric("Tokens d'entrée", r["tokens_entree"])
    m2.metric("Tokens de sortie", r["tokens_sortie"])
    m3.metric("Temps de réponse", f"{r['latence_ms'] / 1000:.1f} s")

    with st.expander("Réponse brute du LLM"):
        st.code(r["texte_brut"])
