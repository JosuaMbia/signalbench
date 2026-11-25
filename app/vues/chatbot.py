"""Page « Chatbot » : un message d'habitant, traité en direct."""
import streamlit as st

from signalbench import config
from signalbench.chatbot import LONGUEURS_REPONSE, services_sans_referentiel, traiter_signalement
from signalbench.classifieur import charger_classifieur, traiter_hybride

SEUIL_CONFIANCE = 0.5      # en dessous, on conseille une vérification par un agent

st.title("Chatbot des signalements")
st.caption("Un habitant écrit avec ses mots : le chatbot classe, oriente vers le bon service, "
           "annonce un délai fiable et rédige la réponse.")

try:
    if manquants := services_sans_referentiel():
        st.warning(f"Services sans délai dans data/reference/referentiel_services.csv : {', '.join(manquants)}")
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

ARCHI = "Architecture recommandée : CamemBERT + LLM rédacteur"
LLM_SEUL = "Un seul LLM fait tout (comparaison)"
mode = st.radio("Mode", [ARCHI, LLM_SEUL], horizontal=True)

message = st.text_area("Message de l'habitant",
                       "Bonjour, depuis trois jours un vieux matelas et une chaise cassée bloquent le trottoir "
                       "rue du Temple. On ne peut plus passer avec une poussette.", height=110)

col1, col2 = st.columns(2)
modeles = list(config.MODELES_COMPARES)
defaut = modeles.index(config.MODELE_REDACTEUR) if config.MODELE_REDACTEUR in modeles else 0
modele = col1.selectbox("LLM rédacteur" if mode == ARCHI else "LLM", modeles, index=defaut,
                        format_func=lambda m: config.MODELES_COMPARES[m])
longueur = col2.radio("Réponse au riverain", list(LONGUEURS_REPONSE), horizontal=True)
avec_contexte = mode == LLM_SEUL and st.checkbox("Ajouter les fiches des services à la consigne", value=True)

if not (st.button("Traiter le signalement", type="primary") and message.strip()):
    st.stop()

# ---------------------------------------------------------------------------
# Architecture recommandée
# ---------------------------------------------------------------------------
if mode == ARCHI:
    with st.spinner("Chargement du classifieur (la première fois seulement)..."):
        classifieur = charger_classifieur()
    with st.spinner(f"Classement par {classifieur.nom}, puis rédaction par {modele}..."):
        try:
            r = traiter_hybride(message, modele, longueur)
        except Exception as e:
            st.error(f"Erreur : {e}. Ollama est-il lancé, et le modèle téléchargé (ollama list) ?")
            st.stop()

    with st.chat_message("user"):
        st.write(message)
    with st.chat_message("assistant"):
        st.write(r["message_habitant"])
    if "exemple" in r["delai_source"]:
        st.caption("Délais d'exemple, à remplacer par les engagements validés par la mairie.")

    st.subheader("Les trois étapes")
    e1, e2, e3 = st.columns(3)
    with e1.container(border=True):
        st.markdown(f"**1 · Classement** · {r['classifieur']}")
        st.metric("Catégorie", r["categorie"], f"confiance {r['confiance_categorie']:.0%}", delta_color="off")
        st.metric("Service", r["service"], f"confiance {r['confiance_service']:.0%}", delta_color="off")
        st.caption(f"⏱ {r['latence_classement_ms']:.0f} ms")
    with e2.container(border=True):
        st.markdown(f"**2 · Rédaction** · {modele}")
        st.metric("Urgence estimée", r["urgence"] or "non précisée")
        st.caption(f"⏱ {r['latence_redaction_ms'] / 1000:.1f} s · {r['tokens_sortie']} tokens écrits")
    with e3.container(border=True):
        st.markdown("**3 · Référentiel de la mairie**")
        st.metric("Délai annoncé", r["delai"])
        st.caption(f"Transmis {r['destinataire']}. Le délai ne vient jamais d'un modèle d'IA.")

    if min(r["confiance_categorie"], r["confiance_service"]) < SEUIL_CONFIANCE:
        st.warning("Confiance faible : dans un vrai déploiement, ce signalement serait vérifié par un agent "
                   "avant d'être transmis.")
    if not r["json_valide"]:
        st.warning("Le LLM n'a pas respecté le format demandé : réponse par défaut.")

    with st.expander("Détails : les 3 hypothèses du classifieur, réponse brute du LLM"):
        d1, d2 = st.columns(2)
        d1.dataframe({"catégorie": [e for e, _ in r["top3_categorie"]],
                      "probabilité": [f"{p:.0%}" for _, p in r["top3_categorie"]]}, hide_index=True)
        d2.dataframe({"service": [e for e, _ in r["top3_service"]],
                      "probabilité": [f"{p:.0%}" for _, p in r["top3_service"]]}, hide_index=True)
        if hasattr(classifieur, "raison_repli"):
            st.caption(f"CamemBERT indisponible ici, repli sur TF-IDF ({classifieur.raison_repli}).")
        st.code(r["texte_brut"])

# ---------------------------------------------------------------------------
# Un seul LLM (ce que compare le banc d'essai)
# ---------------------------------------------------------------------------
else:
    with st.spinner(f"{modele} réfléchit..."):
        try:
            r = traiter_signalement(message, modele, "ollama", avec_contexte, longueur)
        except Exception as e:
            st.error(f"Erreur : {e}. Ollama est-il lancé, et le modèle téléchargé (ollama list) ?")
            st.stop()

    with st.chat_message("user"):
        st.write(message)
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

    m1, m2, m3 = st.columns(3)
    m1.metric("Tokens d'entrée", r["tokens_entree"])
    m2.metric("Tokens de sortie", r["tokens_sortie"])
    m3.metric("Temps de réponse", f"{r['latence_ms'] / 1000:.1f} s")

    with st.expander("Réponse brute du LLM"):
        st.code(r["texte_brut"])
