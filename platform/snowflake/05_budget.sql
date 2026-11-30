-- Le plafond de crédits du mois sur les entrepôts de la plateforme (PLATFORM-03).
-- Prévient à 75 % et 90 %, suspend les entrepôts à 100 % (les requêtes en cours finissent), et coupe tout à 110 %.
-- Ne couvre pas les services sans entrepôt (Snowpipe, tâches serverless, Cortex) : ils auront leur budget plus tard.
-- Idempotent pour la création ; la quote-part se change par ALTER RESOURCE MONITOR. À lancer en dernier, en
-- ACCOUNTADMIN (seul rôle qui crée un moniteur de ressources).

USE ROLE ACCOUNTADMIN;

CREATE RESOURCE MONITOR IF NOT EXISTS Q2C_MONTHLY
    WITH CREDIT_QUOTA = 10
    FREQUENCY = MONTHLY
    START_TIMESTAMP = IMMEDIATELY
    TRIGGERS
        ON 75 PERCENT DO NOTIFY
        ON 90 PERCENT DO NOTIFY
        ON 100 PERCENT DO SUSPEND
        ON 110 PERCENT DO SUSPEND_IMMEDIATE;

ALTER WAREHOUSE Q2C_LOAD_WH SET RESOURCE_MONITOR = Q2C_MONTHLY;
ALTER WAREHOUSE Q2C_TRANSFORM_WH SET RESOURCE_MONITOR = Q2C_MONTHLY;
ALTER WAREHOUSE Q2C_ANALYTICS_WH SET RESOURCE_MONITOR = Q2C_MONTHLY;

SHOW RESOURCE MONITORS LIKE 'Q2C_%';
