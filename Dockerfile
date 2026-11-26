# Image de la démo SignalBench (service "app" de docker-compose.yml).
#
# Elle contient le code du projet et de quoi lancer la démo Streamlit et les scripts
# qui parlent à PostgreSQL. Elle contient torch en version CPU, pour que la démo PRÉDISE
# avec CamemBERT (models/ est monté en lecture seule par docker-compose.yml).
# L'ENTRAÎNEMENT de CamemBERT reste hors conteneur (environnement uv), là où la carte
# graphique du Mac est accessible. Sans models/, la démo se replie sur TF-IDF.
FROM python:3.11-slim

WORKDIR /app

# Les bibliothèques d'abord : tant que requirements.txt ne change pas,
# Docker réutilise cette couche et ne réinstalle rien.
COPY docker/app/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Le code ensuite. Le dossier data/ n'est pas copié : il est monté en volume
# par docker-compose.yml, pour voir les fichiers créés par le notebook.
COPY src/ src/
COPY app/ app/
COPY .streamlit/ .streamlit/
COPY scripts/ scripts/

# "import signalbench" fonctionne sans installer le paquet,
# et config.ROOT vaut /app (data/ est donc attendu dans /app/data).
# GIT_PYTHON_REFRESH : MLflow cherche Git pour noter le commit ; il n'y en a pas dans l'image.
ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    GIT_PYTHON_REFRESH=quiet

EXPOSE 8501

CMD ["streamlit", "run", "app/demo_chatbot.py", "--server.address=0.0.0.0", "--server.port=8501", "--browser.gatherUsageStats=false"]
