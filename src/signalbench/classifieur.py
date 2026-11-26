"""
Le chatbot dans sa version recommandée : l'architecture hybride.

Résultat du banc d'essai (voir reports/resultats.md) :
  - pour CLASSER et ROUTER, un petit modèle entraîné bat les LLM (CamemBERT : F1 0,93,
    83 % de bon service, quelques millisecondes par message) ;
  - pour RÉDIGER la réponse, un LLM reste indispensable (Mistral Small 3.2 : 5/5) ;
  - le DÉLAI vient toujours du référentiel de la mairie, jamais d'un modèle.

    message de l'habitant
        -> 1. classifieur (CamemBERT, ou TF-IDF à défaut) : catégorie + service
        -> 2. LLM rédacteur (Ollama)                      : urgence + réponse polie
        -> 3. référentiel des services                    : libellé public + délai

Le classifieur :
  - CamemBERT si les modèles entraînés à l'étape 6.4 sont dans models/ et que torch est installé ;
  - sinon TF-IDF + régression logistique, réentraîné en une seconde sur messages_train.csv
    (même précision de service que CamemBERT sur notre test : 83 %).

Test rapide, depuis la racine du dépôt :
    uv run python -m signalbench.classifieur "Le lampadaire de ma rue est éteint depuis hier"
"""
from __future__ import annotations

import argparse
import json
import time
from functools import lru_cache

import pandas as pd

from signalbench import config
from signalbench.chatbot import (URGENCES, appeler_llm, charger_referentiel, extraire_json,
                                 informations_service, message_final, valider, LONGUEURS_REPONSE)

CIBLES = {"categorie": "type", "service": "service"}        # notre nom -> colonne des CSV / dossier models/


# ---------------------------------------------------------------------------
# 1. Les deux classifieurs possibles (même interface : predire(message) -> dict)
# ---------------------------------------------------------------------------
class ClassifieurCamembert:
    """Les deux CamemBERT fine-tunés à l'étape 6.4 (models/camembert_type, models/camembert_service)."""

    nom = "CamemBERT fine-tuné"

    def __init__(self):
        import torch                                                    # importés ici seulement :
        from transformers import AutoModelForSequenceClassification, AutoTokenizer  # torch est lourd

        self.torch = torch
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.modeles = {}
        for cible, dossier in CIBLES.items():
            chemin = config.MODELS_DIR / f"camembert_{dossier}"
            tokenizer = AutoTokenizer.from_pretrained(chemin)
            modele = AutoModelForSequenceClassification.from_pretrained(chemin).to(self.device).eval()
            self.modeles[cible] = (tokenizer, modele)
        self.detail = f"models/camembert_type et camembert_service, calcul sur {self.device}"

    def predire(self, message: str) -> dict:
        t0 = time.perf_counter()
        sortie = {}
        with self.torch.no_grad():
            for cible, (tokenizer, modele) in self.modeles.items():
                entree = tokenizer(message, truncation=True, max_length=128, return_tensors="pt").to(self.device)
                probas = self.torch.softmax(modele(**entree).logits[0], dim=-1).cpu().tolist()
                sortie[cible] = _top(dict(zip((modele.config.id2label[i] for i in range(len(probas))), probas)))
        return _resultat(sortie, t0)


class ClassifieurTfidf:
    """TF-IDF + régression logistique, entraîné à la volée sur messages_train.csv (étape 6.3)."""

    nom = "TF-IDF + régression logistique"

    def __init__(self):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline

        fichier = config.DATA_BENCHMARK / "messages_train.csv"
        if not fichier.exists():
            raise FileNotFoundError("data/benchmark/messages_train.csv introuvable : lancez les étapes 6.1 et 6.2 du notebook.")
        train = pd.read_csv(fichier)
        self.modeles = {}
        for cible, colonne in CIBLES.items():
            pipe = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                                 LogisticRegression(max_iter=2000, class_weight="balanced"))
            self.modeles[cible] = pipe.fit(train["message"], train[colonne])
        self.detail = f"entraîné sur {len(train)} messages (CamemBERT indisponible ici)"

    def predire(self, message: str) -> dict:
        t0 = time.perf_counter()
        sortie = {}
        for cible, pipe in self.modeles.items():
            probas = pipe.predict_proba([message])[0]
            sortie[cible] = _top(dict(zip(pipe.classes_, probas)))
        return _resultat(sortie, t0)


def _top(probas: dict) -> dict:
    """Meilleure étiquette, sa probabilité et les 3 premières (pour l'affichage)."""
    classees = sorted(probas.items(), key=lambda kv: kv[1], reverse=True)
    return {"valeur": classees[0][0], "confiance": float(classees[0][1]),
            "top3": [(e, float(p)) for e, p in classees[:3]]}


def _resultat(sortie: dict, t0: float) -> dict:
    return {
        "categorie": sortie["categorie"]["valeur"], "confiance_categorie": sortie["categorie"]["confiance"],
        "service": sortie["service"]["valeur"], "confiance_service": sortie["service"]["confiance"],
        "top3_categorie": sortie["categorie"]["top3"], "top3_service": sortie["service"]["top3"],
        "latence_classement_ms": (time.perf_counter() - t0) * 1000,
    }


@lru_cache(maxsize=1)
def charger_classifieur():
    """CamemBERT si possible, sinon TF-IDF. Chargé une seule fois (quelques secondes)."""
    try:
        return ClassifieurCamembert()
    except Exception as erreur:                       # torch absent, modèles non entraînés...
        classifieur = ClassifieurTfidf()
        classifieur.raison_repli = f"{type(erreur).__name__} : {erreur}"[:200]
        return classifieur


# ---------------------------------------------------------------------------
# 2. Le LLM rédacteur : il connaît déjà la catégorie et le service
# ---------------------------------------------------------------------------
def consigne_redaction(categorie: str, longueur_reponse: str = "courte") -> str:
    return (
        "Tu es l'agent d'accueil numérique d'une mairie. Un habitant signale un problème dans "
        f"l'espace public. Il a déjà été classé dans la catégorie « {categorie} ».\n\n"
        f"1. Évalue l'urgence parmi : {', '.join(URGENCES)} (haute = danger pour les personnes).\n"
        f"2. Rédige la réponse à l'habitant : polie, {LONGUEURS_REPONSE[longueur_reponse]}. "
        "Elle remercie et reformule le problème. Ne mentionne NI le nom du service NI aucun délai : "
        "ces informations officielles seront ajoutées automatiquement après ta réponse.\n\n"
        "Réponds UNIQUEMENT avec un objet JSON, sans texte autour :\n"
        '{"urgence": "...", "reponse": "..."}'
    )


def traiter_hybride(message: str, redacteur: str = "mistral-small3.2",
                    longueur_reponse: str = "courte") -> dict:
    """Architecture recommandée : classifieur entraîné + LLM rédacteur + référentiel des délais."""
    classifieur = charger_classifieur()
    classement = classifieur.predire(message)

    appel = appeler_llm(redacteur, consigne_redaction(classement["categorie"], longueur_reponse),
                        message, "ollama", think=False, max_tokens=800)
    donnees = extraire_json(appel["texte"]) or {}
    urgence = valider(donnees.get("urgence"), URGENCES)

    info = informations_service(classement["service"], urgence, charger_referentiel())
    return {
        **classement,
        "classifieur": classifieur.nom,
        "urgence": urgence,
        "reponse": donnees.get("reponse"),
        **info,
        "message_habitant": message_final(donnees.get("reponse"), info["destinataire"], info["delai"]),
        "json_valide": bool(donnees),
        "redacteur": redacteur,
        "latence_redaction_ms": appel["latence_ms"],
        "tokens_entree": appel["tokens_entree"],
        "tokens_sortie": appel["tokens_sortie"],
        "texte_brut": appel["texte"],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Tester l'architecture hybride sur un message d'habitant.")
    p.add_argument("message")
    p.add_argument("--redacteur", default=config.MODELE_REDACTEUR)
    a = p.parse_args()
    res = traiter_hybride(a.message, a.redacteur)
    print(f"Classifieur : {res['classifieur']}\n")
    print("=== Réponse envoyée au riverain ===")
    print(res["message_habitant"])
    print("\n=== Détails ===")
    print(json.dumps({k: v for k, v in res.items() if k not in ("texte_brut", "message_habitant")},
                     ensure_ascii=False, indent=2, default=str))
