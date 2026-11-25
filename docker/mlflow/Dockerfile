# Image du serveur MLflow (service "mlflow" de docker-compose.yml).
#
# Même principe que le serveur du cours MLflow (Jedha, M08), en version locale :
#   - backend store  : PostgreSQL du service "db"  (à la place de NeonDB)
#   - artifact store : un volume Docker            (à la place d'un bucket S3)
FROM python:3.11-slim

# Même version de MLflow que dans pyproject.toml : le client et le serveur doivent s'accorder.
RUN pip install --no-cache-dir mlflow==3.18.0 psycopg2-binary

EXPOSE 5000

# --artifacts-destination : le SERVEUR range les fichiers envoyés par les clients.
#   Les notebooks n'ont donc besoin que de l'adresse du serveur, pas d'un accès au disque.
# --allowed-hosts : adresses acceptées par le serveur (la machine, et le nom "mlflow"
#   utilisé par les autres conteneurs).
CMD mlflow server \
    --host 0.0.0.0 \
    --port 5000 \
    --backend-store-uri "$BACKEND_STORE_URI" \
    --artifacts-destination /mlflow/artifacts \
    --allowed-hosts "localhost:*,127.0.0.1:*,mlflow:*"
