"""Page « Mots » : le nuage des mots des signalements Dans Ma Rue, filtrable.

On choisit une catégorie, des objets (sous-catégories), une saison, un arrondissement et le nombre
de mots. Le nuage, les chiffres et les tableaux se recalculent aussitôt.

Les mots viennent des libellés des sous-catégories (le jeu ouvert ne contient pas le texte écrit
par l'habitant). Chaque mot compte autant de fois que de signalements dont le libellé le contient.
Données : data/reference/signalements_par_soustype.csv.gz (voir resultats.signalements_par_soustype).
"""
import html
import re
from collections import Counter
from functools import lru_cache

import altair as alt
import pandas as pd
import streamlit as st

from interface import arreter

from signalbench import resultats

# Mots sans intérêt pour le nuage (articles, prépositions, mots trop vagues)
MOTS_VIDES = {
    "de", "des", "du", "la", "le", "les", "et", "en", "sur", "au", "aux", "un", "une", "ou", "par",
    "pour", "dans", "avec", "sans", "hors", "non", "pas", "est", "qui", "que", "son", "ses", "leur",
    "leurs", "autre", "autres", "divers", "etc", "plus", "tout", "tous", "toute", "toutes",
}
SAISONS = {"Hiver": [12, 1, 2], "Printemps": [3, 4, 5], "Été": [6, 7, 8], "Automne": [9, 10, 11]}
MOIS_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

st.title("☁️ Les mots des signalements")
st.caption("De quoi se plaignent les Parisiens ? Les mots les plus fréquents dans les signalements Dans Ma Rue. "
           "Choisissez une catégorie, des objets, une saison ou un arrondissement : le nuage se recalcule.")


@st.cache_data
def donnees() -> pd.DataFrame | None:
    df = resultats.signalements_par_soustype()
    if df is None:
        return None
    df["num_mois"] = df["mois"].str[5:7].astype(int)       # « 2025-06 » -> 6
    return df


@lru_cache(maxsize=None)
def mots_du_libelle(libelle: str) -> frozenset:
    """Les mots utiles d'un libellé, sans doublon : « Dépôt de déchets » -> {dépôt, déchets}."""
    libelle = re.sub(r"\[[^\]]*\]", " ", libelle)          # retire les marqueurs internes : [réservé agents DPE-STPP]
    lettres = "a-zàâäçéèêëîïôöûùüÿœ"
    mots = re.findall(rf"[{lettres}]+(?:-[{lettres}]+)*", libelle.lower())   # garde les mots composés : garde-corps
    return frozenset(m for m in mots if len(m) > 2 and m not in MOTS_VIDES)


def nom_arr(n) -> str:
    if n == "Tout Paris":
        return n
    return "1er arrondissement" if n == 1 else f"{n}e arrondissement"


def fr(n: float) -> str:
    """1234567 -> « 1 234 567 » (espace pour les milliers, à la française)."""
    return f"{n:,.0f}".replace(",", " ")


df = donnees()
if df is None:
    st.info("Le nuage apparaîtra quand l'étape 1 du notebook aura produit data/processed/signalements_2026.parquet "
            "(ou quand data/reference/signalements_par_soustype.csv.gz sera présent).")
    arreter()

# ---------------------------------------------------------------------------
# 1. Les filtres
# ---------------------------------------------------------------------------
categories = df.groupby("type")["signalements"].sum().sort_values(ascending=False).index.tolist()
categorie = st.pills("Catégorie", ["Toutes"] + categories, default="Toutes") or "Toutes"
selection = df if categorie == "Toutes" else df[df["type"] == categorie]

sous_types = selection.groupby("soustype")["signalements"].sum().sort_values(ascending=False).index.tolist()
objets = st.multiselect("Objets et sous-catégories", sous_types, placeholder="Toutes les sous-catégories",
                        help="Classées de la plus fréquente à la moins fréquente. Laisser vide pour tout garder.")

c1, c2, c3 = st.columns([2, 1.2, 1.5], gap="large")
saison = c1.pills("Saison", ["Toute l'année"] + list(SAISONS), default="Toute l'année") or "Toute l'année"
arrondissement = c2.selectbox("Arrondissement", ["Tout Paris"] + list(range(1, 21)), format_func=nom_arr)
nb_mots = c3.slider("Nombre de mots", min_value=10, max_value=100, value=40, step=5)

if objets:
    selection = selection[selection["soustype"].isin(objets)]
if arrondissement != "Tout Paris":
    selection = selection[selection["arrondissement"] == arrondissement]
par_mois = selection.groupby("mois")["signalements"].sum()      # avant le filtre saison : pour le graphique
if saison != "Toute l'année":
    selection = selection[selection["num_mois"].isin(SAISONS[saison])]

total = int(selection["signalements"].sum())
if total == 0:
    st.warning("Aucun signalement pour cette combinaison de filtres.")
    arreter()

# ---------------------------------------------------------------------------
# 2. Le comptage des mots
# ---------------------------------------------------------------------------
compteur = Counter()
for libelle, n in selection.groupby("soustype")["signalements"].sum().items():
    for mot in mots_du_libelle(libelle):
        compteur[mot] += int(n)
top = compteur.most_common(nb_mots)

k1, k2, k3 = st.columns(3)
k1.metric("Signalements", fr(total))
k2.metric("Sous-catégories", selection["soustype"].nunique())
k3.metric("Mots différents", len(compteur))

# ---------------------------------------------------------------------------
# 3. Le nuage : bibliothèque wordcloud (mots dans tous les sens, taille selon le nombre)
#    Si elle n'est pas installée, un nuage plus simple en HTML (mots à l'horizontale) prend le relais.
# ---------------------------------------------------------------------------
if not top:
    st.info("Aucun mot à afficher.")
    arreter()
fond = st.get_option("theme.secondaryBackgroundColor") or "#201B16"
COULEURS = ["#D18B3A", "#BF782B", "#F1E2CF", "#BFAE98", "#8C6A45"]     # charte : bronze et crème


@st.cache_data(show_spinner="Dessin du nuage…")
def image_nuage(frequences: tuple, fond: str):
    """Image du nuage (tableau de pixels). Même filtres -> même image, gardée en cache."""
    from wordcloud import WordCloud

    maxi = frequences[0][1]

    def couleur(word, font_size, position, orientation, random_state=None, **kwargs):
        # les mots les plus gros en bronze vif, les plus petits en brun discret
        return COULEURS[min(int((1 - dict(frequences)[word] / maxi) * len(COULEURS)), len(COULEURS) - 1)]

    nuage = WordCloud(width=1400, height=620, background_color=fond, prefer_horizontal=0.6,
                      max_words=len(frequences), color_func=couleur, random_state=42, margin=6)
    return nuage.generate_from_frequencies(dict(frequences)).to_array()


try:
    st.image(image_nuage(tuple(top), fond), width="stretch")
    st.caption("Plus un mot est gros, plus il revient souvent. Les chiffres exacts sont dans le tableau en dessous.")
except ImportError:                                     # wordcloud absent : nuage HTML de secours
    maxi = top[0][1]
    morceaux = []
    for rang, (mot, n) in enumerate(top):
        taille = 14 + 50 * (n / maxi) ** 0.5
        couleur = COULEURS[min(rang * len(COULEURS) // len(top), len(COULEURS) - 1)]
        bulle = f"{mot} : {fr(n)} signalements ({n / total * 100:.1f} %)"
        span = (f"<span title='{html.escape(bulle, quote=True)}' style='font-size:{taille:.0f}px;color:{couleur};"
                f"font-weight:{800 if rang < 5 else 600};padding:2px 10px;line-height:1.15'>{html.escape(mot)}</span>")
        if rang % 2 == 0:
            morceaux.append(span)
        else:
            morceaux.insert(0, span)
    st.html(f"<div style='display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:4px 2px;"
            f"background:{fond};border-radius:14px;padding:28px 20px;min-height:300px'>{''.join(morceaux)}</div>")
    st.caption("Nuage simplifié (bibliothèque wordcloud absente). Survolez un mot pour voir son nombre.")

# ---------------------------------------------------------------------------
# 4. Les tableaux et la saisonnalité
# ---------------------------------------------------------------------------
gauche, droite = st.columns([1, 1.3], gap="large")
with gauche:
    st.markdown(f"**Les {len(top)} mots les plus fréquents**")
    st.dataframe(pd.DataFrame({"mot": [m for m, _ in top],
                               "signalements": [n for _, n in top],
                               "part": [n / total * 100 for _, n in top]}),
                 hide_index=True, height=420,
                 column_config={"signalements": st.column_config.NumberColumn("signalements", format="localized"),
                                "part": st.column_config.ProgressColumn("part des signalements", format="%.1f %%",
                                                                        min_value=0, max_value=100)})
with droite:
    st.markdown("**Saisonnalité de la sélection**")
    mois = par_mois.reset_index()
    mois["num"] = mois["mois"].str[5:7].astype(int)
    mois["libellé"] = [f"{MOIS_FR[m - 1]} {a[:4]}" for a, m in zip(mois["mois"], mois["num"])]
    mois["dans la saison"] = mois["num"].isin(SAISONS.get(saison, range(1, 13)))
    couleur = st.get_option("theme.primaryColor") or "#BF782B"
    graphique = alt.Chart(mois).mark_bar().encode(
        x=alt.X("libellé:N", sort=list(mois["libellé"]), title=None),
        y=alt.Y("signalements:Q", title="Signalements"),
        color=alt.condition("datum['dans la saison']", alt.value(couleur), alt.value("#4A3C2E")),
        tooltip=[alt.Tooltip("libellé:N", title="Mois"), alt.Tooltip("signalements:Q", title="Signalements", format=",")],
    ).properties(height=220)
    st.altair_chart(graphique)
    st.caption("En couleur : les mois de la saison choisie. Données du 01/01/2025 au 13/08/2026 "
               "(le mois d'août 2026 est incomplet).")

    st.markdown("**Les sous-catégories les plus fréquentes**")
    par_st = selection.groupby("soustype")["signalements"].sum().sort_values(ascending=False).head(10)
    st.dataframe(pd.DataFrame({"sous-catégorie": par_st.index, "signalements": par_st.values,
                               "part": par_st.values / total * 100}),
                 hide_index=True,
                 column_config={"signalements": st.column_config.NumberColumn("signalements", format="localized"),
                                "part": st.column_config.NumberColumn("part", format="%.1f %%")})

st.caption("Données : Dans Ma Rue, Ville de Paris (open data, licence ODbL). Le jeu ouvert ne contient pas le texte "
           "écrit par l'habitant : les mots viennent des libellés des sous-catégories choisies dans l'application. "
           "Près de 8 encombrants sur 10 sont classés « Autres objets encombrants », sans précision sur l'objet.")
