-- =====================================================================
-- IA Price : schéma PostgreSQL du banc d'essai
-- Projet de certification Architecte en IA (Jedha)
--
-- 4 tables :
--   llm_models    : les LLM comparés (fournisseur, gamme, hébergement)
--   llm_prices    : prix versionnés (un prix est valable sur une période)
--   test_messages : les messages d'habitants du jeu de test + vérité terrain
--   llm_calls     : le journal d'appels = jeu d'entraînement du modèle de coût
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Les LLM comparés
-- ---------------------------------------------------------------------
CREATE TABLE llm_models (
    model_id          TEXT PRIMARY KEY,               -- identifiant OpenRouter, ex. 'mistralai/mistral-small-4'
    provider          TEXT NOT NULL,                  -- fournisseur, ex. 'Mistral AI'
    tier              TEXT NOT NULL
                      CHECK (tier IN ('premium', 'intermediaire', 'economique')),
    open_weights      BOOLEAN NOT NULL DEFAULT FALSE, -- poids ouverts : auto-hébergement possible
    hosting_country   TEXT,                           -- pays d'hébergement des données (souveraineté)
    supports_reasoning BOOLEAN NOT NULL DEFAULT FALSE,
    added_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- 2. Prix versionnés
--    Les prix changent souvent : on garde l'historique pour pouvoir
--    recalculer le coût d'un appel passé avec le bon tarif.
-- ---------------------------------------------------------------------
CREATE TABLE llm_prices (
    price_id              SERIAL PRIMARY KEY,
    model_id              TEXT NOT NULL REFERENCES llm_models (model_id),
    input_usd_per_mtok    NUMERIC(10, 4) NOT NULL CHECK (input_usd_per_mtok >= 0),   -- prix par million de tokens d'entrée
    output_usd_per_mtok   NUMERIC(10, 4) NOT NULL CHECK (output_usd_per_mtok >= 0),  -- prix par million de tokens de sortie
    valid_from            TIMESTAMPTZ NOT NULL,
    valid_to              TIMESTAMPTZ,                -- NULL = prix actuellement en vigueur
    source                TEXT NOT NULL DEFAULT 'openrouter',
    CHECK (valid_to IS NULL OR valid_to > valid_from)
);

-- Un seul prix en vigueur par modèle
CREATE UNIQUE INDEX one_current_price_per_model
    ON llm_prices (model_id) WHERE valid_to IS NULL;

-- ---------------------------------------------------------------------
-- 3. Jeu de test : messages d'habitants + vérité terrain
-- ---------------------------------------------------------------------
CREATE TABLE test_messages (
    message_id        SERIAL PRIMARY KEY,
    id_dmr            TEXT NOT NULL,                  -- identifiant du signalement réel Dans Ma Rue
    true_type         TEXT NOT NULL,                  -- vraie catégorie (vérité terrain)
    true_soustype     TEXT NOT NULL,
    true_intervenant  TEXT,                           -- vrai service (vérité terrain du routage)
    street            TEXT,                           -- rue sans numéro (anonymisation)
    message_text      TEXT NOT NULL,                  -- message d'habitant généré
    message_words     INTEGER NOT NULL CHECK (message_words > 0),
    tone              TEXT CHECK (tone IN ('neutre', 'poli', 'enerve')),
    generator_model   TEXT NOT NULL,                  -- modèle ayant généré le message (différent des modèles comparés)
    human_reviewed    BOOLEAN NOT NULL DEFAULT FALSE, -- relu à la main ?
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- 4. Journal d'appels : une ligne par appel à un LLM
--    C'est le jeu d'entraînement du modèle de coût.
-- ---------------------------------------------------------------------
CREATE TABLE llm_calls (
    call_id             BIGSERIAL PRIMARY KEY,
    message_id          INTEGER NOT NULL REFERENCES test_messages (message_id),
    model_id            TEXT NOT NULL REFERENCES llm_models (model_id),
    price_id            INTEGER REFERENCES llm_prices (price_id),  -- tarif en vigueur au moment de l'appel
    repetition          SMALLINT NOT NULL DEFAULT 1,               -- même appel répété (variabilité)

    -- Configuration de la consigne (variables X)
    length_instruction  TEXT NOT NULL CHECK (length_instruction IN ('courte', 'moyenne', 'detaillee')),
    output_format       TEXT NOT NULL CHECK (output_format IN ('texte', 'json')),
    with_context        BOOLEAN NOT NULL,             -- document de contexte ajouté (cas RAG)
    reasoning_enabled   BOOLEAN NOT NULL,

    -- Mesures renvoyées par l'API
    input_tokens        INTEGER NOT NULL CHECK (input_tokens >= 0),
    output_tokens       INTEGER CHECK (output_tokens >= 0),   -- CIBLE y du modèle de coût
    reasoning_tokens    INTEGER NOT NULL DEFAULT 0 CHECK (reasoning_tokens >= 0),
    finish_reason       TEXT,                         -- 'length' = réponse coupée, à traiter à part
    cost_usd            NUMERIC(12, 8),               -- coût réel facturé
    latency_ms          INTEGER CHECK (latency_ms >= 0),

    -- Résultats (qualité)
    predicted_type       TEXT,
    predicted_intervenant TEXT,
    response_text        TEXT,
    judge_score          NUMERIC(3, 1) CHECK (judge_score BETWEEN 0 AND 10),

    status              TEXT NOT NULL DEFAULT 'ok' CHECK (status IN ('ok', 'error', 'timeout')),
    error_message       TEXT,
    called_at           TIMESTAMPTZ NOT NULL DEFAULT now(),

    UNIQUE (message_id, model_id, length_instruction, output_format,
            with_context, reasoning_enabled, repetition)
);

CREATE INDEX llm_calls_model_idx   ON llm_calls (model_id);
CREATE INDEX llm_calls_message_idx ON llm_calls (message_id);

-- ---------------------------------------------------------------------
-- 5. Vue d'analyse : coût et qualité par modèle
-- ---------------------------------------------------------------------
CREATE VIEW model_summary AS
SELECT
    c.model_id,
    m.tier,
    m.hosting_country,
    COUNT(*)                                                        AS nb_calls,
    ROUND(AVG(c.output_tokens + c.reasoning_tokens), 1)             AS avg_billed_output_tokens,
    ROUND(AVG(c.cost_usd), 8)                                       AS avg_cost_usd,
    ROUND(AVG((c.predicted_type = t.true_type)::INT), 3)            AS type_accuracy,
    ROUND(AVG((c.predicted_intervenant = t.true_intervenant)::INT), 3) AS routing_accuracy,
    -- Indicateur clé : coût par signalement bien classé
    ROUND(SUM(c.cost_usd)
          / NULLIF(SUM((c.predicted_type = t.true_type)::INT), 0), 8) AS cost_per_correct_usd
FROM llm_calls c
JOIN llm_models m    ON m.model_id = c.model_id
JOIN test_messages t ON t.message_id = c.message_id
WHERE c.status = 'ok'
GROUP BY c.model_id, m.tier, m.hosting_country;
