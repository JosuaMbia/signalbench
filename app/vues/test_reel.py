"""Page « Test réel » : de vraies personnes écrivent un signalement et corrigent le chatbot.

Nos résultats reposent sur des messages écrits par un LLM. Cette page constitue un vrai jeu de
test : chaque testeur écrit avec ses mots, puis indique la bonne catégorie et le bon service.
Les tests sont ajoutés à data/benchmark/tests_reels.csv (partagé par Git, et copié dans
PostgreSQL par scripts/charger_base.py comme les autres CSV).
"""
import streamlit as st

from interface import arreter

from signalbench import config, resultats
from signalbench.chatbot import charger_grille, traiter_signalement
from signalbench.classifieur import charger_classifieur, traiter_hybride

st.title("Test réel")
st.caption("Écrivez un signalement comme vous le feriez dans l'application de la mairie, puis dites-nous "
           "si le chatbot a bien compris. Chaque test améliore l'évaluation du projet.")
st.info("N'écrivez ni nom, ni numéro de téléphone, ni adresse exacte : les messages sont enregistrés "
        "et partagés avec l'équipe du projet.", icon="🔒")

categories, services, _ = charger_grille()

# ---------------------------------------------------------------------------
# 1. Le testeur écrit son message
# ---------------------------------------------------------------------------
with st.form("nouveau_test", clear_on_submit=False):
    testeur = st.text_input("Votre prénom ou initiales (facultatif)", max_chars=30)
    message = st.text_area("Votre signalement", height=110,
                           placeholder="Ex. : Il y a des sacs poubelle éventrés devant l'école depuis ce matin.")
    comparer = st.checkbox(f"Comparer aussi avec {config.MODELE_REDACTEUR} seul (environ 5 s de plus)", value=True)
    envoye = st.form_submit_button("Envoyer au chatbot", type="primary")

if envoye and message.strip():
    with st.spinner("Le chatbot traite votre message..."):
        try:
            charger_classifieur()
            hybride = traiter_hybride(message, config.MODELE_REDACTEUR)
            seul = traiter_signalement(message, config.MODELE_REDACTEUR) if comparer else None
        except Exception as e:
            st.error(f"Erreur : {e}. Ollama est-il lancé, et le modèle téléchargé (ollama list) ?")
            arreter()
    st.session_state["en_attente"] = {"testeur": testeur.strip(), "message": message.strip(),
                                      "hybride": hybride, "seul": seul}

# ---------------------------------------------------------------------------
# 2. Le testeur corrige le chatbot
# ---------------------------------------------------------------------------
if test := st.session_state.get("en_attente"):
    h, s = test["hybride"], test["seul"]
    with st.chat_message("assistant"):
        st.write(h["message_habitant"])

    st.subheader("Le chatbot a-t-il bien compris ?")
    st.caption("Les listes sont préremplies avec le choix du chatbot : corrigez-les s'il s'est trompé.")
    with st.form("verdict"):
        c1, c2 = st.columns(2)
        categorie_vraie = c1.selectbox("La bonne catégorie", categories,
                                       index=categories.index(h["categorie"]) if h["categorie"] in categories else 0)
        service_vrai = c2.selectbox("Le bon service", services,
                                    index=services.index(h["service"]) if h["service"] in services else 0,
                                    help="Si vous ne savez pas, laissez le choix du chatbot.")
        note = st.slider("La réponse vous convient-elle ? (1 = pas du tout, 5 = parfaite)", 1, 5, 4)
        valide = st.form_submit_button("Enregistrer mon test", type="primary")

    if valide:
        resultats.enregistrer_test_reel({
            "testeur": test["testeur"],
            "message": test["message"],
            "classifieur": h["classifieur"],
            "categorie_predite": h["categorie"], "confiance_categorie": round(h["confiance_categorie"], 3),
            "service_predit": h["service"], "confiance_service": round(h["confiance_service"], 3),
            "urgence": h["urgence"], "redacteur": h["redacteur"], "reponse": h["reponse"],
            "latence_classement_ms": round(h["latence_classement_ms"], 1),
            "latence_redaction_ms": h["latence_redaction_ms"],
            "llm_seul": config.MODELE_REDACTEUR if s else None,
            "llm_categorie": s["categorie"] if s else None,
            "llm_service": s["service"] if s else None,
            "categorie_vraie": categorie_vraie, "service_vrai": service_vrai, "note_reponse": note,
        })
        del st.session_state["en_attente"]
        st.success("Merci ! Votre test est enregistré.")
        st.rerun()

    if s:
        with st.expander(f"Pour comparer : ce qu'aurait répondu {config.MODELE_REDACTEUR} seul"):
            st.write(f"Catégorie : **{s['categorie'] or 'non reconnue'}** · Service : **{s['service'] or 'non reconnu'}**")
            st.write(s["message_habitant"])

# ---------------------------------------------------------------------------
# 3. Les résultats sur les messages réels
# ---------------------------------------------------------------------------
st.divider()
st.subheader("Résultats sur les messages réels")
tests = resultats.lire_tests_reels()
if tests.empty:
    st.write("Aucun test pour l'instant. Objectif : 50 à 100 messages avant la soutenance.")
    arreter()

scores = resultats.scores_tests_reels(tests)
a, b, c = st.columns(3)
a.metric("Messages testés", len(tests))
if "Architecture recommandée" in scores.index:
    archi = scores.loc["Architecture recommandée"]
    b.metric("Bonne catégorie · architecture recommandée", f"{archi['bonne catégorie']:.0%}")
    c.metric("Bon service · architecture recommandée", f"{archi['bon service']:.0%}")
st.dataframe(scores * [1, 100, 100], column_config={
    "bonne catégorie": st.column_config.NumberColumn(format="%.0f %%"),
    "bon service": st.column_config.NumberColumn(format="%.0f %%")})
st.caption(f"Note moyenne des réponses : {tests['note_reponse'].mean():.1f} / 5. "
           "À comparer avec le test synthétique : 93 % de bonnes catégories et 83 % de bons services pour CamemBERT.")

with st.expander("Les derniers tests"):
    st.dataframe(tests[["date", "testeur", "message", "categorie_predite", "categorie_vraie",
                        "service_predit", "service_vrai", "note_reponse"]].tail(30).iloc[::-1], hide_index=True)
st.download_button("Télécharger tous les tests (CSV)", tests.to_csv(index=False).encode("utf-8"),
                   "tests_reels.csv", "text/csv")
