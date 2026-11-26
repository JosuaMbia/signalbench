"""Éléments communs à toutes les pages de la démo : bandeau, barre latérale, pied de page, arrêt d'une page."""
import base64
from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path

import requests
import streamlit as st

from signalbench import config
from signalbench.chatbot import LONGUEURS_REPONSE

NOM_PROJET = "SignalBench"
ACCROCHE = "Le bon service et le bon délai pour chaque signalement d'habitant"
LEGENDE = "SignalBench : Projet Demo Day, Jedha AI Fullstack, données Dans Ma Rue (Ville de Paris)"
GITHUB = "https://github.com/Melk-cmd/signalbench"
MLFLOW = "http://127.0.0.1:5050"
DOSSIER_AVATARS = Path(__file__).parent / "static" / "avatars"
LOGO = Path(__file__).parent / "static" / "logo.png"              # logo rond, fond transparent
LOGO_ICONE = Path(__file__).parent / "static" / "logo_icone.png"  # même logo en 128 px (onglet du navigateur)
LOGO_BANDEAU = Path(__file__).parent / "static" / "logo_bandeau.png"  # même logo en 180 px (léger, à côté du titre)
# Les concepteurs, dans l'ordre d'affichage. Sans photo dans app/static/avatars/, on affiche l'initiale.
CONCEPTEURS = [("Matthieu", "matthieu.jpg"), ("Mounir", None), ("Josua", "josua.jpg"), ("Kamel", "kamel.jpg")]

ARCHI = "Architecture recommandée"
LLM_SEUL = "Un seul LLM"

# Fond dégradé (halos bleus et violets). Désactivé : le thème actuel est un noir uni avec accent bronze.
# Mettre True pour le réactiver (les couleurs du dégradé sont dans CSS_DEGRADE).
FOND_DEGRADE = False
CSS_DEGRADE = """
<style>
.stApp {
  background:
    radial-gradient(ellipse 55% 45% at 10% 0%, rgba(56, 189, 248, 0.35), transparent 70%),
    radial-gradient(ellipse 45% 40% at 95% 25%, rgba(34, 211, 238, 0.25), transparent 70%),
    radial-gradient(ellipse 70% 55% at 50% 112%, rgba(129, 90, 255, 0.40), transparent 70%),
    linear-gradient(180deg, #16246A 0%, #1E2F7F 50%, #17226A 100%);
  background-attachment: fixed;
}
[data-testid="stHeader"], [data-testid="stBottom"], [data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] { background: transparent !important; }
</style>
"""


class ArretPage(Exception):
    """Arrête la page en cours, mais laisse s'afficher le pied de page (contrairement à st.stop)."""


def arreter():
    raise ArretPage()


def nom_modele(m: str) -> str:
    """« mistral-small3.2 » -> « Mistral Small 3.2 »."""
    return config.MODELES_COMPARES.get(m, m).split(" (")[0].split(" · ")[0]


def style_global():
    if FOND_DEGRADE:
        st.markdown(CSS_DEGRADE, unsafe_allow_html=True)


@lru_cache(maxsize=None)
def _image_base64(chemin: Path) -> str:
    return base64.b64encode(chemin.read_bytes()).decode() if chemin.exists() else ""


def bandeau():
    """Le nom du projet, centré en haut de chaque page (le logo est en haut de la barre latérale)."""
    couleur = st.get_option("theme.primaryColor") or "#BF782B"
    st.markdown(
        f"<div style='display:flex;flex-direction:column;align-items:center;text-align:center;"
        f"gap:2px;margin:-0.5rem 0 1.2rem'>"
        f"<span style='font-size:2.6rem;font-weight:800;letter-spacing:-0.5px;color:{couleur}'>{NOM_PROJET}</span>"
        f"<span style='font-size:1rem;opacity:0.75'>{ACCROCHE}</span></div>",
        unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Barre latérale : réglages communs à toutes les pages, état des services, liens
# ---------------------------------------------------------------------------
@st.cache_data(ttl=20, show_spinner=False)
def etat_ollama() -> tuple[bool, list[str]]:
    try:
        r = requests.get(f"{config.OLLAMA_URL}/api/tags", timeout=1.5)
        r.raise_for_status()
        return True, [m["name"].removesuffix(":latest") for m in r.json().get("models", [])]
    except requests.RequestException:
        return False, []


def etat_classifieur() -> tuple[bool, str]:
    pret = (config.MODELS_DIR / "camembert_type" / "config.json").exists() and \
           (config.MODELS_DIR / "camembert_service" / "config.json").exists() and find_spec("torch") is not None
    return pret, "CamemBERT fine-tuné" if pret else "TF-IDF (CamemBERT absent)"


def barre_laterale(pages: list):
    """Logo, menu des pages, puis réglages partagés par toutes les pages (lus avec reglage("mode")...)."""
    modeles = list(config.MODELES_COMPARES)
    with st.sidebar:
        if LOGO.exists():
            _, milieu, _ = st.columns([1, 6, 1])
            milieu.image(str(LOGO))
        for page in pages:
            st.page_link(page)

        st.divider()
        st.markdown("### ⚙️ Réglages de la démo")
        st.segmented_control("Fonctionnement du chatbot", [ARCHI, LLM_SEUL], default=ARCHI, key="reglage_mode",
                             help="Architecture recommandée : CamemBERT classe, le référentiel donne le délai, "
                                  "le LLM rédige. Un seul LLM : ce que compare le banc d'essai.")
        defaut = modeles.index(config.MODELE_REDACTEUR) if config.MODELE_REDACTEUR in modeles else 0
        st.selectbox("LLM utilisé", modeles, index=defaut, format_func=nom_modele, key="reglage_modele",
                     help="Rédacteur dans l'architecture recommandée, ou LLM unique. Aussi utilisé par le Duel.")
        st.segmented_control("Longueur de la réponse", list(LONGUEURS_REPONSE),
                             default=list(LONGUEURS_REPONSE)[0], key="reglage_longueur")
        st.segmented_control("Avatar de l'habitant", ["👩", "👨"], default="👩", key="reglage_avatar")

        st.divider()
        st.markdown("### 🔌 État des services")
        ollama_ok, installes = etat_ollama()
        if ollama_ok:
            presents = [m for m in modeles if m in installes]
            st.markdown(f"✅ **Ollama** connecté · {len(presents)}/{len(modeles)} LLM installés")
            if reglage("modele") not in installes:
                st.caption(f"⚠️ {nom_modele(reglage('modele'))} n'est pas installé : `ollama pull {reglage('modele')}`")
        else:
            st.markdown("❌ **Ollama** ne répond pas")
            st.caption("Lancez l'application Ollama, ou `ollama serve` dans un terminal.")
        pret, nom_clf = etat_classifieur()
        st.markdown(f"{'✅' if pret else '⚠️'} **Classifieur** : {nom_clf}")

        st.divider()
        st.markdown("### 🔗 Liens")
        st.link_button("Code du projet sur GitHub", GITHUB, icon="🐙")
        st.link_button("Suivi des expériences (MLflow)", MLFLOW, icon="📈")
        st.caption(LEGENDE)


def reglage(nom: str):
    """Valeur d'un réglage de la barre latérale (mode, modele, longueur, avatar), avec sa valeur par défaut."""
    defauts = {"mode": ARCHI, "modele": config.MODELE_REDACTEUR,
               "longueur": list(LONGUEURS_REPONSE)[0], "avatar": "👩"}
    return st.session_state.get(f"reglage_{nom}") or defauts[nom]


# ---------------------------------------------------------------------------
# Pied de page : les concepteurs et le dépôt GitHub
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _avatar_html(nom: str, fichier: str | None, couleur: str) -> str:
    style = "width:64px;height:64px;border-radius:50%;object-fit:cover;"
    chemin = DOSSIER_AVATARS / fichier if fichier else None
    if chemin and chemin.exists():
        donnees = base64.b64encode(chemin.read_bytes()).decode()
        image = f"<img src='data:image/jpeg;base64,{donnees}' alt='{nom}' style='{style}border:2px solid {couleur}'>"
    else:
        image = (f"<div style='{style}display:flex;align-items:center;justify-content:center;background:{couleur};"
                 f"color:#121212;font-size:1.6rem;font-weight:800'>{nom[0]}</div>")
    return (f"<div style='display:flex;flex-direction:column;align-items:center;gap:6px;min-width:80px'>"
            f"{image}<span style='font-size:0.9rem'>{nom}</span></div>")


def pied_de_page():
    couleur = st.get_option("theme.primaryColor") or "#BF782B"
    avatars = "".join(_avatar_html(nom, fichier, couleur) for nom, fichier in CONCEPTEURS)
    st.divider()
    st.markdown(
        f"<div style='display:flex;flex-direction:column;align-items:center;gap:12px;text-align:center'>"
        f"<span style='font-size:0.85rem;letter-spacing:1px;text-transform:uppercase;opacity:0.7'>Conçu par</span>"
        f"<div style='display:flex;gap:28px;flex-wrap:wrap;justify-content:center'>{avatars}</div>"
        f"<a href='{GITHUB}' target='_blank' style='color:{couleur};text-decoration:none'>🐙 {GITHUB.removeprefix('https://')}</a>"
        f"<span style='font-size:0.8rem;opacity:0.65'>{LEGENDE}</span></div>",
        unsafe_allow_html=True)
