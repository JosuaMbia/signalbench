"""Page « Test réel » : de vraies personnes écrivent un signalement et corrigent le chatbot.

Nos résultats reposent sur des messages écrits par un LLM. Cette page constitue un vrai jeu de
test : chaque testeur écrit avec ses mots, puis indique la bonne catégorie et le bon service.
Les tests sont ajoutés à data/benchmark/tests_reels.csv (partagé par Git, et copié dans
PostgreSQL par scripts/charger_base.py comme les autres CSV).
"""
import io
import socket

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


# ---------------------------------------------------------------------------
# 0. Un QR code pour tester soi-même le chatbot depuis son propre téléphone (soutenance)
#    (panneau visible seulement sur l'ordinateur qui fait tourner la démo)
# ---------------------------------------------------------------------------
@st.cache_resource
def partage() -> dict:
    """Réglages communs à toutes les personnes connectées (le code d'accès choisi par le présentateur)."""
    return {"code": ""}


def est_presentateur() -> bool:
    """Vrai sur l'ordinateur de la démo (localhost), faux pour un téléphone du jury (Wi-Fi ou tunnel)."""
    entetes = {k.lower(): v for k, v in st.context.headers.items()}
    hote = entetes.get("host", "")
    via_tunnel = any(k in entetes for k in ("cf-connecting-ip", "x-forwarded-for", "x-forwarded-host"))
    return hote.startswith(("localhost", "127.0.0.1")) and not via_tunnel


def adresse_reseau_local() -> str | None:
    """Adresse de cet ordinateur sur le Wi-Fi (ex. 192.168.1.23), pour un jury dans la même salle."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))            # aucun message n'est réellement envoyé
            return s.getsockname()[0]
    except OSError:
        return None


def image_qr(url: str) -> bytes | None:
    try:
        import segno
    except ImportError:
        return None
    tampon = io.BytesIO()
    segno.make(url, error="m").save(tampon, kind="png", scale=12, border=2, dark="#121212", light="#FFFFFF")
    return tampon.getvalue()


qr_en_grand = False
if est_presentateur():
    with st.expander("📱 Testez vous-même le chatbot : scannez le QR code avec votre propre téléphone"):
        lieu = st.radio("Le jury est", ["Dans la salle (même Wi-Fi)", "À distance (tunnel internet)"], horizontal=True)
        port = st.get_option("server.port") or 8501
        if lieu.startswith("Dans"):
            ip = adresse_reseau_local()
            base = f"http://{ip}:{port}" if ip else ""
            st.caption("Le Mac et les téléphones doivent être sur le même Wi-Fi. Certains Wi-Fi publics bloquent ces "
                       "connexions : en secours, partagez la connexion de votre téléphone.")
        else:
            base = st.text_input("Adresse publique du tunnel", placeholder="https://exemple.trycloudflare.com",
                                 help="Dans un terminal : cloudflared tunnel --url http://localhost:8501 , "
                                      "puis copiez l'adresse en https qui s'affiche.").strip()
            st.caption("Lancez le tunnel juste avant la soutenance et arrêtez-le juste après (Ctrl + C) : "
                       "tant qu'il tourne, toute personne qui a l'adresse peut utiliser la démo.")
        partage()["code"] = st.text_input("Code d'accès pour le jury (facultatif)", value=partage()["code"],
                                          help="Si vous en mettez un, il sera demandé sur les téléphones. "
                                               "Laissez vide pour un accès libre.").strip()
        url = f"{base.rstrip('/')}/test_reel" if base else ""
        qr_en_grand = st.toggle("Afficher le QR code en grand", disabled=not url)
        if not url:
            st.warning("Adresse introuvable : vérifiez la connexion Wi-Fi, ou collez l'adresse du tunnel.")

    if qr_en_grand:
        png = image_qr(url)
        g, d = st.columns([1, 1.3], gap="large", vertical_alignment="center")
        with g:
            if png:
                st.image(png, width=360)
            else:
                st.warning("Pour afficher le QR code, installez la bibliothèque segno : `uv add segno`, "
                           "puis relancez la démo.")
        with d:
            st.markdown("### 📱 À vous de tester !")
            st.markdown("1. Scannez le QR code avec l'appareil photo de votre téléphone.\n"
                        "2. Décrivez un problème que vous avez vu dans la rue, avec vos mots.\n"
                        "3. Dites-nous si le chatbot a bien compris.")
            st.code(url, language=None)
            if partage()["code"]:
                st.markdown(f"Code d'accès : **{partage()['code']}**")
            st.caption("Les résultats en bas de page se mettent à jour toutes les 5 secondes.")
        st.divider()

# Sur les téléphones : code d'accès, si le présentateur en a choisi un
elif partage()["code"] and not st.session_state.get("acces_ok"):
    saisi = st.text_input("Code d'accès donné par l'équipe", type="password")
    if saisi.strip() == partage()["code"]:
        st.session_state["acces_ok"] = True
        st.rerun()
    if saisi:
        st.error("Code incorrect.")
    arreter()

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
def resultats_en_direct():
    st.subheader("Résultats sur les messages réels")
    tests = resultats.lire_tests_reels()
    if tests.empty:
        st.write("Aucun test pour l'instant. Objectif : 50 à 100 messages avant la soutenance.")
        return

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


st.divider()
if qr_en_grand:
    st.fragment(run_every="5s")(resultats_en_direct)()      # se met à jour seul pendant que le jury teste
else:
    resultats_en_direct()
