-- Les rôles de la plateforme : un par fonction, chacun avec le strict nécessaire (PLATFORM-02).
-- Idempotent : ne crée que ce qui manque. À lancer en premier, avec « Run all ».
--
--   Q2C_ADMIN        possède la base et accorde les droits (schémas à accès géré)
--   Q2C_LOADER       dépose les extraits dans RAW_LANDING, rien d'autre
--   Q2C_TRANSFORMER  lit le brut et construit les couches au-dessus (dbt)
--   Q2C_ANALYST      lit l'or et la vue sémantique (tableau de bord, agent)
--
-- Lancé en ACCOUNTADMIN, qui possède donc ces rôles. La bonne pratique Snowflake les ferait créer par USERADMIN
-- et accorder par SECURITYADMIN ; sur ce compte, la première version écrite ainsi n'a rien créé, et les rôles ont
-- été créés en ACCOUNTADMIN (décision du 2026-11-30). Le script dit ce que le compte contient.

USE ROLE ACCOUNTADMIN;

CREATE ROLE IF NOT EXISTS Q2C_ADMIN COMMENT = 'Altaira Telecom Q2C: owns the platform and grants access';
CREATE ROLE IF NOT EXISTS Q2C_LOADER COMMENT = 'Altaira Telecom Q2C: loads the extracts into raw landing';
CREATE ROLE IF NOT EXISTS Q2C_TRANSFORMER COMMENT = 'Altaira Telecom Q2C: builds history, silver, gold and semantic';
CREATE ROLE IF NOT EXISTS Q2C_ANALYST COMMENT = 'Altaira Telecom Q2C: reads gold and the semantic view';

-- Hiérarchie : l'administrateur hérite des trois fonctions, et SYSADMIN de l'administrateur (bonne pratique
-- Snowflake : aucun rôle orphelin).
GRANT ROLE Q2C_LOADER TO ROLE Q2C_ADMIN;
GRANT ROLE Q2C_TRANSFORMER TO ROLE Q2C_ADMIN;
GRANT ROLE Q2C_ANALYST TO ROLE Q2C_ADMIN;
GRANT ROLE Q2C_ADMIN TO ROLE SYSADMIN;

-- L'utilisateur qui lance ce script reçoit le rôle d'administration de la plateforme.
SET me = CURRENT_USER();
GRANT ROLE Q2C_ADMIN TO USER IDENTIFIER($me);

SHOW ROLES LIKE 'Q2C_%';
