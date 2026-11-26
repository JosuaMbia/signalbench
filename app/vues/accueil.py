"""Page « Accueil » : le projet et son résultat principal, en un coup d'œil."""
import json

import altair as alt
import pandas as pd
import streamlit as st

from interface import nom_modele, reglage
from signalbench import config, resultats

st.title("Quel modèle d'IA pour répondre aux signalements des habitants ?")
st.write("Chaque mois, Paris reçoit environ **78 000 signalements** via l'application Dans Ma Rue : "
         "propreté, voirie, éclairage, graffitis… Il faut les **classer**, les **envoyer au bon service** "
         "et **répondre** à l'habitant avec un délai fiable. Nous avons comparé 4 LLM locaux à un petit "
         "modèle que nous avons entraîné.")


@st.cache_data
def chiffres():
    """Les chiffres clés, lus dans data/benchmark/comparaison_finale.csv (étape 6.5 du notebook)."""
    comp = resultats.comparaison_complete()
    if comp is None:
        return None
    entraines = comp[comp["famille"] != "LLM"]
    llm = comp[comp["famille"] == "LLM"]
    cb = entraines[entraines.index.str.contains("CamemBERT")]
    if cb.empty or llm.empty:
        return None
    cb = cb.iloc[0]
    meilleur_llm = llm["F1 macro catégorie"].idxmax()
    return {
        "f1_cb": cb["F1 macro catégorie"], "f1_llm": llm.loc[meilleur_llm, "F1 macro catégorie"],
        "meilleur_llm": meilleur_llm,
        "service_cb": cb["précision service"], "service_llm": llm["précision service"].max(),
        "ms_cb": cb["ms par message"], "ms_llm": llm.loc[meilleur_llm, "ms par message"],
    }


c = chiffres()
st.write("")
if c is None:
    st.info("Les chiffres clés apparaîtront quand le notebook aura produit les résultats (étape 6).")
else:
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Bonnes catégories (F1 macro)", f"{c['f1_cb']:.0%}",
              f"{(c['f1_cb'] - c['f1_llm']) * 100:+.1f} pts vs meilleur LLM")
    k2.metric("Bon service", f"{c['service_cb']:.0%}",
              f"{(c['service_cb'] - c['service_llm']) * 100:+.1f} pts vs meilleur LLM")
    k3.metric("Temps de classement", f"{c['ms_cb']:.0f} ms",
              f"{c['ms_llm'] / c['ms_cb']:,.0f}× plus rapide".replace(",", " "))
    k4.metric("Coût en local", "0 €", "aucune API payante", delta_color="off")
    st.caption(f"CamemBERT fine-tuné comparé au meilleur LLM pour la catégorie ({c['meilleur_llm']}), "
               f"sur les mêmes 284 messages de test. Plafond du routage : {config.PLAFOND_ROUTAGE:.1%}.")

st.divider()
st.subheader("L'architecture recommandée")
st.caption("Chaque outil fait ce qu'il fait le mieux : le petit modèle classe, la mairie fixe le délai, "
           "le LLM écrit.")

etapes = [
    ("Message de l'habitant", "Écrit avec ses mots, poli ou énervé, court ou long.", None),
    ("CamemBERT", "Catégorie et service, avec un score de confiance.",
     f"≈ {c['ms_cb']:.0f} ms" if c else "quelques ms"),
    ("Référentiel de la mairie", "Le délai officiel. Jamais inventé par une IA.", "instantané"),
    (nom_modele(reglage("modele")),
     "Urgence et réponse polie au riverain.", "≈ 3 à 5 s"),
]
colonnes = st.columns([4, 1, 4, 1, 4, 1, 4], vertical_alignment="center")
for i, (titre, texte, duree) in enumerate(etapes):
    with colonnes[2 * i].container(border=True, height=190):
        st.markdown(f"**{i + 1}. {titre}**")
        st.caption(texte)
        if duree:
            st.markdown(f"`{duree}`")
    if i < len(etapes) - 1:
        colonnes[2 * i + 1].markdown("### →")

st.divider()
st.subheader("🗺️ Les signalements à Paris")
st.caption("Les vrais signalements Dans Ma Rue, par arrondissement. Choisissez une catégorie pour voir où elle se concentre.")


@st.cache_data
def donnees_carte():
    agg = resultats.signalements_par_arrondissement()
    geo = json.loads(resultats.GEOJSON_ARRONDISSEMENTS.read_text(encoding="utf-8")) \
        if resultats.GEOJSON_ARRONDISSEMENTS.exists() else None
    return agg, geo


agg, geo = donnees_carte()
if agg is None or geo is None:
    st.info("La carte apparaîtra quand l'étape 1 du notebook aura produit data/processed/signalements_2026.parquet "
            "(et que data/reference/arrondissements.geojson sera présent).")
else:
    categories = sorted(agg["type"].unique())
    choix = st.pills("Catégorie", ["Toutes"] + categories, default="Toutes") or "Toutes"
    selection = agg if choix == "Toutes" else agg[agg["type"] == choix]
    par_arr = selection.groupby("arrondissement")["signalements"].sum()

    def nom_arr(n: int) -> str:
        return "1er arrondissement" if n == 1 else f"{n}e arrondissement"

    features = []
    for f in geo["features"]:
        n = int(f["properties"]["c_ar"])
        features.append({"type": "Feature", "geometry": f["geometry"],
                         "properties": {"nom": nom_arr(n), "numero": n, "signalements": int(par_arr.get(n, 0))}})

    couleur = st.get_option("theme.primaryColor") or "#D9480F"
    # Les arrondissements les moins concernés prennent la couleur des cartes du thème, les plus concernés l'accent
    clair_ou_fonce = st.get_option("theme.secondaryBackgroundColor") or "#F0F2F6"
    carte_col, chiffres_col = st.columns([2, 1], gap="large")
    with carte_col:
        carte = alt.Chart(alt.Data(values=features)).mark_geoshape(stroke=st.get_option("theme.backgroundColor") or "white", strokeWidth=1.2).encode(
            color=alt.Color("properties.signalements:Q", title="Signalements",
                            scale=alt.Scale(range=[clair_ou_fonce, couleur])),
            tooltip=[alt.Tooltip("properties.nom:N", title="Arrondissement"),
                     alt.Tooltip("properties.signalements:Q", title="Signalements", format=",")],
        ).project(type="mercator").properties(height=460)
        st.altair_chart(carte)
    with chiffres_col:
        total = int(par_arr.sum())
        st.metric("Signalements" + ("" if choix == "Toutes" else f" · {choix}"),
                  f"{total:,}".replace(",", " "))
        st.caption("Du 01/01/2025 au 13/08/2026, signalements localisés dans un arrondissement.")
        st.markdown("**Les 5 arrondissements les plus concernés**")
        top = par_arr.sort_values(ascending=False).head(5)
        st.dataframe(pd.DataFrame({"arrondissement": [nom_arr(int(n)) for n in top.index],
                                   "signalements": top.values,
                                   "part": (top.values / max(total, 1) * 100).round(1)}),
                     hide_index=True,
                     column_config={"part": st.column_config.NumberColumn("part", format="%.1f %%")})

st.divider()
st.subheader("Essayer")
b1, b2, b3, b4 = st.columns(4)
with b1.container(border=True):
    st.page_link("vues/chatbot.py", label="Le chatbot", icon="💬")
    st.caption("Côté habitant et côté mairie, en direct.")
with b2.container(border=True):
    st.page_link("vues/duel.py", label="Le duel", icon="⚡")
    st.caption("Notre architecture contre un LLM seul, chronomètre en main.")
with b3.container(border=True):
    st.page_link("vues/benchmark.py", label="Le benchmark", icon="📊")
    st.caption("Tous les résultats, et les erreurs de chaque modèle.")
with b4.container(border=True):
    st.page_link("vues/test_reel.py", label="Le test réel", icon="🧪")
    st.caption("Écrivez un signalement et corrigez le chatbot.")

st.caption("Données : Dans Ma Rue, Ville de Paris (open data), signalements du 01/01/2025 au 13/08/2026. "
           "Messages de test écrits par un LLM à partir de vrais signalements ; tout tourne en local avec Ollama.")
