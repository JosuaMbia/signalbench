"""Page « Benchmark » : les résultats du banc d'essai, recalculés à partir des CSV."""
import pandas as pd
import streamlit as st

from signalbench import config, resultats
from signalbench.classifieur import charger_classifieur

st.title("Benchmark : quel modèle pour les signalements ?")
st.caption("284 messages de test, écrits à partir de vrais signalements Dans Ma Rue. "
           "Tous les chiffres sont recalculés à partir des fichiers de data/benchmark/.")


@st.cache_data
def donnees():
    return resultats.reponses_llm(), resultats.comparaison_complete(), resultats.notes_juge(), resultats.accord_juge()


@st.cache_data
def predictions_classifieur(messages: tuple):
    """Prédictions du classifieur de la démo (CamemBERT ou TF-IDF) sur le jeu de test."""
    clf = charger_classifieur()
    preds = [clf.predire(m) for m in messages]
    return clf.nom, [p["categorie"] for p in preds], [p["service"] for p in preds]


res, comp, juge, accord = donnees()
if res is None:
    st.info("Pas encore de résultats : lancez les étapes 3 et 4 du notebook (messages de test et banc d'essai).")
    st.stop()

POURCENT = {c: st.column_config.NumberColumn(format="%.1f %%") for c in
            ["précision catégorie", "précision service", "JSON valide"]}


def en_pourcent(df: pd.DataFrame, colonnes: list[str]) -> pd.DataFrame:
    df = df.copy()
    for c in colonnes:
        if c in df:
            df[c] = df[c] * 100
    return df


onglets = st.tabs(["Synthèse", "LLM en détail", "Robustesse", "Qualité des réponses", "Coût", "Explorer les erreurs"])

# --- Synthèse ---------------------------------------------------------------
with onglets[0]:
    if comp is None:
        st.info("La comparaison avec les modèles entraînés apparaîtra après l'étape 6 du notebook.")
    else:
        meilleur = comp.index[0]
        a, b, c = st.columns(3)
        a.metric("Meilleur F1 macro catégorie", f"{comp.iloc[0]['F1 macro catégorie']:.3f}", meilleur, delta_color="off")
        b.metric("Meilleure précision service", f"{comp['précision service'].max():.1%}",
                 f"plafond possible : {config.PLAFOND_ROUTAGE:.1%}", delta_color="off")
        c.metric("Le plus rapide", f"{comp['ms par message'].min():.2f} ms", comp["ms par message"].idxmin(), delta_color="off")

        st.subheader("F1 macro catégorie")
        st.bar_chart(comp[["F1 macro catégorie"]], horizontal=True)
        st.subheader("Bon service")
        st.caption(f"Plafond du routage : {config.PLAFOND_ROUTAGE:.1%}. Dans les données réelles, une sous-catégorie "
                   "part au même service dans 98,2 % des cas : c'est le meilleur score possible.")
        st.bar_chart(comp[["précision service"]] * 100, horizontal=True)
        st.dataframe(en_pourcent(comp, ["précision catégorie", "précision service"]),
                     column_config={**POURCENT, "F1 macro catégorie": st.column_config.NumberColumn(format="%.3f"),
                                    "F1 macro service": st.column_config.NumberColumn(format="%.3f"),
                                    "ms par message": st.column_config.NumberColumn(format="%.2f")})
        st.success("Pour classer et router, le petit modèle entraîné (CamemBERT) bat les 4 LLM, en quelques "
                   "millisecondes. Les LLM restent utiles pour rédiger la réponse.")

# --- LLM en détail ----------------------------------------------------------
with onglets[1]:
    scores = resultats.scores_llm(res)
    st.dataframe(en_pourcent(scores, ["précision catégorie", "précision service", "JSON valide"]),
                 column_config={**POURCENT, "F1 macro catégorie": st.column_config.NumberColumn(format="%.3f"),
                                "F1 macro service": st.column_config.NumberColumn(format="%.3f"),
                                "latence médiane (s)": st.column_config.NumberColumn(format="%.1f s")})
    st.caption("F1 macro : moyenne des scores de chaque catégorie à poids égal. C'est l'indicateur principal.")
    modele = st.selectbox("Où ce modèle envoie-t-il les signalements ? (service vrai × service choisi)", scores.index)
    g = res[res["modele"] == modele]
    st.dataframe(pd.crosstab(g["service_vrai"], g["service_predit"]))

# --- Robustesse -------------------------------------------------------------
with onglets[2]:
    st.caption("Part de catégories justes selon le style du message.")
    for critere, titre in [("longueur_cible", "Selon la longueur"), ("ton", "Selon le ton")]:
        st.subheader(titre)
        tableau = resultats.robustesse(res, critere) * 100
        st.dataframe(tableau, column_config={c: st.column_config.NumberColumn(format="%.1f %%") for c in tableau.columns})

# --- Qualité des réponses ---------------------------------------------------
with onglets[3]:
    if juge is None:
        st.info("Les notes du juge apparaîtront après l'étape 5.4 du notebook.")
    else:
        st.caption(f"Juge : {config.MODELE_JUGE}, notes de 1 à 5.")
        st.dataframe(juge, column_config={c: st.column_config.NumberColumn(format="%.2f") for c in juge.columns})
    if accord:
        x, y, z = st.columns(3)
        x.metric("Notes identiques juge / humain", f"{accord['identiques']} sur {accord['reponses']}")
        y.metric("Corrélation de Spearman", f"{accord['spearman']:.2f}")
        z.metric("Moyenne humain / juge", f"{accord['moyenne_humaine']:.2f} / {accord['moyenne_juge']:.2f}")
        st.caption("Corrélation modeste car presque toutes les réponses sont notées 5 (effet plafond) : "
                   "la qualité de rédaction ne départage pas les modèles.")

# --- Coût -------------------------------------------------------------------
with onglets[4]:
    st.caption("En local avec Ollama, le coût est nul. Estimation si la mairie passait par une API payante "
               "(prix OpenRouter, novembre 2026).")
    st.dataframe(resultats.couts(res), column_config={
        c: st.column_config.NumberColumn(format="%.2f $") for c in resultats.couts(res).columns if "$" in c})

# --- Explorer les erreurs ---------------------------------------------------
with onglets[5]:
    st.caption("Les messages mal classés, pour comprendre où chaque modèle se trompe.")
    choix = ["Classifieur de la démo"] + list(resultats.scores_llm(res).index)
    c1, c2, c3 = st.columns(3)
    systeme = c1.selectbox("Modèle", choix)
    cible = c2.radio("Erreurs de", ["catégorie", "service"], horizontal=True)
    test = pd.read_csv(config.DATA_BENCHMARK / "messages_test.csv")

    if systeme == "Classifieur de la démo":
        with st.spinner(f"Classement des {len(test)} messages de test..."):
            nom, cats, servs = predictions_classifieur(tuple(test["message"]))
        vue = pd.DataFrame({"message": test["message"], "categorie_vraie": test["type"], "categorie_predite": cats,
                            "service_vrai": test["service"], "service_predit": servs})
        st.caption(f"{nom} : {(vue['categorie_vraie'] == vue['categorie_predite']).mean():.1%} de bonnes catégories, "
                   f"{(vue['service_vrai'] == vue['service_predit']).mean():.1%} de bons services.")
    else:
        vue = res[res["modele"] == systeme][["message", "categorie_vraie", "categorie_predite",
                                              "service_vrai", "service_predit"]]

    col = "categorie" if cible == "catégorie" else "service"
    colonne_vraie = "categorie_vraie" if col == "categorie" else "service_vrai"
    colonne_predite = "categorie_predite" if col == "categorie" else "service_predit"
    filtre = c3.selectbox(f"{cible.capitalize()} attendue", ["toutes"] + sorted(vue[colonne_vraie].unique()))
    erreurs = vue[vue[colonne_vraie] != vue[colonne_predite]]
    if filtre != "toutes":
        erreurs = erreurs[erreurs[colonne_vraie] == filtre]
    st.write(f"**{len(erreurs)} erreur(s)**")
    st.dataframe(erreurs, hide_index=True)
