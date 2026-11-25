-- Exécuté une seule fois, au tout premier démarrage de PostgreSQL (volume vide).
-- La base "signalbench" est créée par l'image elle-même (variable POSTGRES_DB).
-- On ajoute une deuxième base, réservée au serveur MLflow : ses tables internes
-- ne se mélangent pas avec les tables du projet.
CREATE DATABASE mlflow;
