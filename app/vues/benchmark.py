"""Page « Benchmark » : les résultats du banc d'essai, recalculés à partir des CSV."""
import altair as alt
import pandas as pd
import streamlit as st

from interface import arreter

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
    arreter()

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
MEDAILLES = {1: "🥇", 2: "🥈", 3: "🥉"}
BADGES = {"juste": ":green-badge[🎯 le plus juste]", "rapide": ":blue-badge[⚡ le plus rapide]",
          "cher": ":orange-badge[💰 le moins cher]"}


def duree(ms: float) -> str:
    if ms < 0.1:
        return "< 0,1 ms"
    return (f"{ms:.1f} ms" if ms < 1000 else f"{ms / 1000:.1f} s").replace(".", ",")


def pct(x: float) -> str:
    return f"{x * 100:.1f} %".replace(".", ",")


with onglets[0]:
    if comp is None:
        st.info("La comparaison avec les modèles entraînés apparaîtra après l'étape 6 du notebook.")
    else:
        classement = comp.sort_values("F1 macro catégorie", ascending=False)
        couts = resultats.couts(res)["coût pour 1 000 messages ($)"].dropna()
        gagnants = {"juste": classement.index[0], "rapide": classement["ms par message"].idxmin(),
                    "cher": couts.idxmin() if not couts.empty else None}

        def badges(modele: str) -> str:
            return " ".join(BADGES[cle] for cle, gagnant in gagnants.items() if gagnant == modele)

        def fiche(modele: str) -> None:
            ligne = classement.loc[modele]
            entraine = ligne["famille"] != "LLM"
            st.markdown(f"**{modele}**")
            st.caption("modèle entraîné par l'équipe" if entraine else "LLM local (Ollama)")
            a, b = st.columns(2)
            a.metric("F1 catégorie", f"{ligne['F1 macro catégorie']:.3f}".replace(".", ","))
            b.metric("Bon service", pct(ligne["précision service"]))
            cout = couts.get(modele)
            st.markdown(f"⏱️ {duree(ligne['ms par message'])} par message · "
                        + ("💶 0 € (pas d'API)" if entraine else f"💶 {cout:.2f} $ / 1 000 messages".replace(".", ",") if cout is not None else ""))
            if b_ := badges(modele):
                st.markdown(b_)

        # Le podium : 2e, 1er, 3e, avec des marches de hauteurs différentes
        st.subheader("Le podium")
        st.caption("Classement par F1 macro sur la catégorie, sur les mêmes 284 messages de test.")
        couleur = st.get_option("theme.primaryColor") or "#D9480F"
        marches = {1: 120, 2: 80, 3: 50}
        colonnes = st.columns(3, vertical_alignment="bottom")
        for colonne, rang in zip(colonnes, [2, 1, 3]):
            if rang > len(classement):
                continue
            with colonne:
                with st.container(border=True):
                    st.markdown(f"<div style='text-align:center;font-size:2.6rem;line-height:1.2'>{MEDAILLES[rang]}</div>",
                                unsafe_allow_html=True)
                    fiche(classement.index[rang - 1])
                st.markdown(f"<div style='height:{marches[rang]}px;background:{couleur};opacity:{1 - 0.2 * (rang - 1)};"
                            f"border-radius:6px 6px 0 0;display:flex;align-items:center;justify-content:center;"
                            f"color:white;font-size:2rem;font-weight:800'>{rang}</div>", unsafe_allow_html=True)

        with st.expander("Les autres modèles"):
            autres = list(classement.index[3:])
            for i in range(0, len(autres), 3):
                for colonne, modele in zip(st.columns(3), autres[i:i + 3]):
                    with colonne, st.container(border=True):
                        st.markdown(f"**{list(classement.index).index(modele) + 1}e**")
                        fiche(modele)
        st.caption("💰 Le moins cher : coût estimé si la mairie passait par une API payante (prix OpenRouter, "
                   "novembre 2026). En local, tous les modèles sont gratuits ; les modèles entraînés n'ont même "
                   "pas besoin de carte graphique.")

        # Le bon service, avec le plafond du routage en pointillés
        st.subheader("Bon service : à quelle distance du plafond ?")
        st.caption(f"Plafond du routage : {pct(config.PLAFOND_ROUTAGE)}. Dans les données réelles, une sous-catégorie "
                   "part au même service dans 98,2 % des cas : c'est le meilleur score possible.")
        texte = st.get_option("theme.textColor") or "#1F2933"
        d = classement.reset_index()
        d["bon service (%)"] = (d["précision service"] * 100).round(1)
        d["type"] = d["famille"].map(lambda f: "LLM" if f == "LLM" else "Modèle entraîné")
        plafond_pct = config.PLAFOND_ROUTAGE * 100
        barres = alt.Chart(d).mark_bar(cornerRadiusEnd=4, size=24).encode(
            x=alt.X("bon service (%):Q", scale=alt.Scale(domain=[0, 100]), title="Bon service (%)"),
            y=alt.Y("modèle:N", sort="-x", title=None),
            color=alt.Color("type:N", scale=alt.Scale(domain=["Modèle entraîné", "LLM"], range=[couleur, "#9CA3AF"]),
                            legend=alt.Legend(title=None, orient="bottom")),
            tooltip=[alt.Tooltip("modèle:N"), alt.Tooltip("bon service (%):Q", format=".1f")])
        valeurs = barres.mark_text(align="left", dx=5, fontWeight="bold").encode(
            text=alt.Text("bon service (%):Q", format=".1f"), color=alt.value(texte))
        ligne_plafond = alt.Chart(pd.DataFrame({"x": [plafond_pct]})).mark_rule(
            strokeDash=[6, 4], strokeWidth=2, color=texte).encode(x="x:Q")
        etiquette = alt.Chart(pd.DataFrame({"x": [plafond_pct]})).mark_text(
            align="right", dx=-6, baseline="top", fontWeight="bold", color=texte,
            text=f"Plafond {pct(config.PLAFOND_ROUTAGE)}").encode(x="x:Q", y=alt.value(4))
        st.altair_chart((barres + valeurs + ligne_plafond + etiquette).properties(height=60 + 40 * len(d)))

        st.success("Pour classer et router, le petit modèle entraîné (CamemBERT) bat les 4 LLM, en quelques "
                   "millisecondes. Les LLM restent utiles pour rédiger la réponse.")
        with st.expander("Le tableau complet"):
            st.dataframe(en_pourcent(comp, ["précision catégorie", "précision service"]),
                         column_config={**POURCENT, "F1 macro catégorie": st.column_config.NumberColumn(format="%.3f"),
                                        "F1 macro service": st.column_config.NumberColumn(format="%.3f"),
                                        "ms par message": st.column_config.NumberColumn(format="%.2f")})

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
