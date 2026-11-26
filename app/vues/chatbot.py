"""Page « Chatbot » : une conversation, comme dans l'application de la mairie.

Sous chaque réponse, une fiche montre ce que reçoit la mairie : catégorie, service, urgence, délai,
et le temps de chaque étape. Les réglages (architecture, LLM, longueur, avatar) sont dans la barre latérale.
"""
import streamlit as st

from interface import ARCHI, arreter, nom_modele, reglage
from signalbench import config
from signalbench.chatbot import LONGUEURS_REPONSE, services_sans_referentiel, traiter_signalement
from signalbench.classifieur import charger_classifieur, traiter_hybride

SEUIL_CONFIANCE = 0.5      # en dessous, on conseille une vérification par un agent
AVATAR_CHATBOT = "🤖"
ACCUEIL = ("Bonjour, je suis l'assistant de la mairie pour les problèmes dans l'espace public : "
           "propreté, voirie, éclairage, graffitis, mobilier urbain… Décrivez-moi ce que vous avez vu.")
EXEMPLES = [
    "Un vieux matelas bloque le trottoir rue du Temple depuis 3 jours.",
    "Le lampadaire devant l'école est éteint depuis hier soir, c'est dangereux.",
    "Encore des tags sur la porte de mon immeuble, la troisième fois ce mois-ci !",
]

try:
    if manquants := services_sans_referentiel():
        st.warning(f"Services sans délai dans data/reference/referentiel_services.csv : {', '.join(manquants)}")
except FileNotFoundError as e:
    st.error(str(e))
    arreter()

conversation = st.session_state.setdefault("conversation", [])
mode, modele = reglage("mode"), reglage("modele")
longueur, avatar_habitant = reglage("longueur"), reglage("avatar")

# ---------------------------------------------------------------------------
# En-tête : titre, légende des avatars ; les réglages sont dans la barre latérale
# ---------------------------------------------------------------------------
_, centre, _ = st.columns([1, 6, 1])
with centre:
    titre, effacer = st.columns([5, 1], vertical_alignment="center")
    titre.subheader("💬 Chatbot des signalements")
    if effacer.button("🗑️ Effacer", help="Nouvelle conversation"):
        conversation.clear()
    vue_mairie = st.toggle("Afficher la fiche transmise à la mairie sous chaque réponse", value=True)
    st.caption(f"{avatar_habitant} l'habitant · {AVATAR_CHATBOT} l'assistant de la mairie · "
               f"{'CamemBERT classe, ' + nom_modele(modele) + ' rédige' if mode == ARCHI else nom_modele(modele) + ' fait tout'}"
               " · réglages dans la barre latérale")

# ---------------------------------------------------------------------------
# Un nouveau message : saisi en bas de page, ou un exemple cliqué
# ---------------------------------------------------------------------------
message = st.chat_input("Décrivez le problème que vous avez constaté…")
zone_exemples = centre.empty()
if not conversation:
    with zone_exemples.container():
        st.caption("Pas d'idée ? Cliquez sur un exemple :")
        for colonne, (i, exemple) in zip(st.columns(3), enumerate(EXEMPLES)):
            if colonne.button(exemple, key=f"exemple_{i}"):
                message = exemple
if message:
    zone_exemples.empty()          # les exemples disparaissent dès le premier message


def fiche_mairie(tour: dict) -> None:
    """Ce que reçoit la mairie pour ce signalement."""
    r = tour["r"]
    with st.container(border=True):
        st.markdown("**🗂️ Fiche transmise à la mairie**")
        a, b, c, d = st.columns(4)
        if tour["mode"] == ARCHI:
            a.metric("Catégorie", r["categorie"], f"confiance {r['confiance_categorie']:.0%}", delta_color="off")
            b.metric("Service", r["service"], f"confiance {r['confiance_service']:.0%}", delta_color="off")
        else:
            a.metric("Catégorie", r["categorie"] or "non reconnue")
            b.metric("Service", r["service"] or "non reconnu")
        c.metric("Urgence", r["urgence"] or "non précisée")
        d.metric("Délai annoncé", r["delai"])

        if tour["mode"] == ARCHI:
            st.caption(f"⏱️ Classement par {r['classifieur']} : {r['latence_classement_ms']:.0f} ms · "
                       f"rédaction par {tour['modele']} : {r['latence_redaction_ms'] / 1000:.1f} s · "
                       f"délai lu dans le référentiel de la mairie")
            if min(r["confiance_categorie"], r["confiance_service"]) < SEUIL_CONFIANCE:
                st.warning("Confiance faible : à vérifier par un agent avant transmission.", icon="⚠️")
        else:
            st.caption(f"⏱️ {tour['modele']} a classé et rédigé en un seul appel : {r['latence_ms'] / 1000:.1f} s · "
                       "délai lu dans le référentiel de la mairie")
        if not r["json_valide"]:
            st.warning("Le LLM n'a pas respecté le format demandé : réponse par défaut.")

        with st.expander("Détails techniques"):
            if tour["mode"] == ARCHI:
                d1, d2 = st.columns(2)
                d1.dataframe({"catégorie": [e for e, _ in r["top3_categorie"]],
                              "probabilité": [f"{p:.0%}" for _, p in r["top3_categorie"]]}, hide_index=True)
                d2.dataframe({"service": [e for e, _ in r["top3_service"]],
                              "probabilité": [f"{p:.0%}" for _, p in r["top3_service"]]}, hide_index=True)
            st.caption(f"Transmis {r['destinataire']}. Tokens : {r['tokens_entree']} en entrée, "
                       f"{r['tokens_sortie']} en sortie. Réponse brute du LLM :")
            st.code(r["texte_brut"])


# ---------------------------------------------------------------------------
# La conversation
# ---------------------------------------------------------------------------
with centre:
    with st.chat_message("assistant", avatar=AVATAR_CHATBOT):
        st.write(ACCUEIL)
    for tour in conversation:
        with st.chat_message("user", avatar=tour["avatar"]):
            st.write(tour["message"])
        with st.chat_message("assistant", avatar=AVATAR_CHATBOT):
            st.write(tour["r"]["message_habitant"])
            if vue_mairie:
                fiche_mairie(tour)

    if message:
        with st.chat_message("user", avatar=avatar_habitant):
            st.write(message)
        with st.chat_message("assistant", avatar=AVATAR_CHATBOT):
            with st.spinner("L'assistant analyse votre message…"):
                try:
                    if mode == ARCHI:
                        charger_classifieur()
                        r = traiter_hybride(message, modele, longueur)
                    else:
                        r = traiter_signalement(message, modele, "ollama", True, longueur)
                except Exception as e:
                    st.error(f"Erreur : {e}. Ollama est-il lancé, et le modèle téléchargé (ollama list) ?")
                    arreter()
            tour = {"message": message, "mode": mode, "modele": modele, "avatar": avatar_habitant, "r": r}
            conversation.append(tour)
            st.write(r["message_habitant"])
            if vue_mairie:
                fiche_mairie(tour)
