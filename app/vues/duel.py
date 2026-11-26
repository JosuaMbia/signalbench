"""Page « Duel » : le même message, traité en parallèle par les deux architectures, chronomètre en main.

  - à gauche : l'architecture recommandée (CamemBERT classe, puis le LLM rédige) ;
  - à droite : un seul LLM fait tout (ce que compare le banc d'essai).
Par défaut, c'est le même LLM des deux côtés : seule l'architecture change.
"""
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import streamlit as st

from interface import arreter, nom_modele, reglage

from signalbench import config
from signalbench.chatbot import traiter_signalement
from signalbench.classifieur import charger_classifieur, traiter_hybride

st.title("⚡ Le duel")
st.caption("Le même message, envoyé en même temps aux deux architectures. Qui classe le plus vite, et le mieux ?")

modeles = list(config.MODELES_COMPARES)
defaut = modeles.index(reglage("modele")) if reglage("modele") in modeles else 0   # le LLM de la barre latérale
nom = nom_modele


@st.cache_data
def messages_test():
    fichier = config.DATA_BENCHMARK / "messages_test.csv"
    return pd.read_csv(fichier) if fichier.exists() else None


# ---------------------------------------------------------------------------
# Le message : écrit à la main, ou tiré du jeu de test (on connaît alors la bonne réponse)
# ---------------------------------------------------------------------------
test = messages_test()
source = st.radio("Message", ["Tirer un message du jeu de test", "Écrire mon message"], horizontal=True,
                  help="Avec un message du jeu de test, on connaît la bonne catégorie et le bon service : "
                       "le duel désigne alors qui a raison.")
verite = None
if source.startswith("Tirer") and test is not None:
    autre = st.button("🎲 Un autre message")
    if autre or "duel_index" not in st.session_state:
        st.session_state["duel_index"] = int(test.sample(1).index[0])
    ligne = test.loc[st.session_state["duel_index"]]
    message = ligne["message"]
    verite = {"categorie": ligne["type"], "service": ligne["service"]}
    st.info(f"« {message} »")
    st.caption(f"Style : {ligne['longueur_cible']}, ton {ligne['ton']}. La bonne réponse est cachée jusqu'à la fin.")
else:
    message = st.text_area("Message de l'habitant", "Le feu tricolore au carrefour est bloqué au rouge "
                           "depuis ce matin, les voitures passent quand même, c'est dangereux.", height=90)

c1, c2 = st.columns(2)
modele_archi = c1.selectbox("LLM rédacteur (architecture recommandée)", modeles, index=defaut, format_func=nom)
modele_seul = c2.selectbox("LLM seul", modeles, index=defaut, format_func=nom,
                           help="Choisir le même modèle des deux côtés : seule l'architecture change.")

if not (st.button("Lancer le duel", type="primary", icon="⚡") and message.strip()):
    arreter()

# ---------------------------------------------------------------------------
# La course
# ---------------------------------------------------------------------------
with st.spinner("Chargement du classifieur (la première fois seulement)…"):
    classifieur = charger_classifieur()

gauche, droite = st.columns(2, gap="large")
with gauche:
    st.subheader("🏗️ Architecture recommandée")
    st.caption(f"{classifieur.nom}, puis {nom(modele_archi)} pour rédiger")
    chrono_g = st.empty()
    classement_g = st.empty()
with droite:
    st.subheader("🤖 Un seul LLM")
    st.caption(f"{nom(modele_seul)} classe et rédige en un seul appel")
    chrono_d = st.empty()
    classement_d = st.empty()

depart = time.perf_counter()
# Le classement de CamemBERT est quasi instantané : on le fait et on l'affiche tout de suite.
pred = classifieur.predire(message)
t_classement_g = pred["latence_classement_ms"]
classement_g.success(f"**Classé en {t_classement_g:.0f} ms** · {pred['categorie']} → {pred['service']}")

with ThreadPoolExecutor(max_workers=2) as pool:
    futur_g = pool.submit(traiter_hybride, message, modele_archi)
    futur_d = pool.submit(traiter_signalement, message, modele_seul)

    fin_g = fin_d = None
    while fin_g is None or fin_d is None:
        ecoule = time.perf_counter() - depart
        if fin_g is None and futur_g.done():
            fin_g = ecoule
        if fin_d is None and futur_d.done():
            fin_d = ecoule
        chrono_g.metric("Réponse complète", f"{(fin_g or ecoule):.1f} s", "terminé" if fin_g else "en cours…",
                        delta_color="off")
        chrono_d.metric("Réponse complète", f"{(fin_d or ecoule):.1f} s", "terminé" if fin_d else "en cours…",
                        delta_color="off")
        if fin_d is None:
            classement_d.info(f"Classement en cours… {ecoule:.1f} s")
        time.sleep(0.1)

try:
    r_g, r_d = futur_g.result(), futur_d.result()
except Exception as e:
    st.error(f"Erreur : {e}. Ollama est-il lancé, et les modèles téléchargés (ollama list) ?")
    arreter()

classement_d.warning(f"**Classé (et rédigé) en {r_d['latence_ms'] / 1000:.1f} s** · "
                     f"{r_d['categorie'] or 'non reconnue'} → {r_d['service'] or 'non reconnu'}")


def verdict(valeur, juste):
    if juste is None:
        return valeur or "non reconnu"
    return f"{valeur or 'non reconnu'} {'✅' if valeur == juste else '❌'}"


for colonne, r, categorie, service in [(gauche, r_g, r_g["categorie"], r_g["service"]),
                                        (droite, r_d, r_d["categorie"], r_d["service"])]:
    with colonne, st.container(border=True):
        st.markdown(f"**Catégorie** : {verdict(categorie, verite and verite['categorie'])}")
        st.markdown(f"**Service** : {verdict(service, verite and verite['service'])}")
        st.markdown(f"**Délai annoncé** : {r['delai']}")
        st.caption("Réponse envoyée à l'habitant :")
        st.write(r["message_habitant"])

# ---------------------------------------------------------------------------
# Le résultat
# ---------------------------------------------------------------------------
st.divider()
rapport = r_d["latence_ms"] / max(t_classement_g, 0.1)
st.subheader("Résultat")
v1, v2, v3 = st.columns(3)
v1.metric("Classement", f"{rapport:,.0f}× plus rapide".replace(",", " "), "architecture recommandée", delta_color="off")
v2.metric("Même catégorie des deux côtés", "oui" if r_g["categorie"] == r_d["categorie"] else "non")
v3.metric("Même service des deux côtés", "oui" if r_g["service"] == r_d["service"] else "non")
if verite:
    st.caption(f"Bonne réponse : **{verite['categorie']}** → **{verite['service']}**.")
st.caption("Les deux appels au LLM partent en même temps : sur un seul ordinateur, ils se partagent la carte "
           "graphique, donc les temps de rédaction sont un peu plus longs qu'en temps normal. Le classement "
           "de CamemBERT, lui, n'attend personne.")
