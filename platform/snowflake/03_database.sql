-- La base de la plateforme et un schéma par couche de l'architecture médaillon (PLATFORM-01).
-- Schémas à accès géré : seul leur propriétaire (Q2C_ADMIN) accorde des droits, jamais le créateur d'un objet.
-- Idempotent : ne crée que ce qui manque, ne remplace rien. À lancer après 02_warehouses.sql.

USE ROLE SYSADMIN;

CREATE DATABASE IF NOT EXISTS Q2C
    DATA_RETENTION_TIME_IN_DAYS = 1
    COMMENT = 'Altaira Telecom quote-to-cash lakehouse (fictitious, generated data)';
GRANT OWNERSHIP ON DATABASE Q2C TO ROLE Q2C_ADMIN COPY CURRENT GRANTS;

USE ROLE Q2C_ADMIN;
USE DATABASE Q2C;

CREATE SCHEMA IF NOT EXISTS RAW_LANDING WITH MANAGED ACCESS
    COMMENT = 'Raw landing: every extracted version, as received, append-only';
CREATE SCHEMA IF NOT EXISTS RAW_HISTORY WITH MANAGED ACCESS
    COMMENT = 'Raw history: one row per version of each record (SCD2), rebuilt from landing by dbt';
CREATE SCHEMA IF NOT EXISTS SILVER WITH MANAGED ACCESS
    COMMENT = 'Silver: one cleansed table per Odoo model, business names, decoded values';
CREATE SCHEMA IF NOT EXISTS GOLD_CORE WITH MANAGED ACCESS
    COMMENT = 'Gold horizontal: business data products (customer, offer, order, invoice, payment, event log)';
CREATE SCHEMA IF NOT EXISTS GOLD_MARTS WITH MANAGED ACCESS
    COMMENT = 'Gold vertical: KPI marts (quote-to-cash performance, collection)';
CREATE SCHEMA IF NOT EXISTS SEMANTIC WITH MANAGED ACCESS
    COMMENT = 'Semantic view: the indicators defined once, for the dashboard and the agent';
CREATE SCHEMA IF NOT EXISTS GOVERNANCE WITH MANAGED ACCESS
    COMMENT = 'Governance: glossary, dictionary, tags and policies';
CREATE SCHEMA IF NOT EXISTS OPS WITH MANAGED ACCESS
    COMMENT = 'Operations: stages, pipes, tasks and the dbt project';

SHOW SCHEMAS IN DATABASE Q2C;
