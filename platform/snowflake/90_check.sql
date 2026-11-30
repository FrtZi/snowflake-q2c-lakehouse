-- Contrôle de la fondation : ce que chaque rôle voit, et ce qu'il ne doit pas voir. Lecture seule.
-- À lancer après les scripts 01 à 06 ; chaque requête dit ce qu'elle attend. Snowsight n'affiche que le dernier
-- résultat d'un « Run all » : lancer les blocs un par un.
-- Rôles secondaires coupés : Snowsight active par défaut tous les rôles de l'utilisateur en secondaire, et
-- ACCOUNTADMIN ferait tout voir à chaque rôle testé. Rétablis à la fin. Chaque rôle prend son propre entrepôt :
-- c'est aussi le contrôle qu'il peut le démarrer.

USE SECONDARY ROLES NONE;

USE ROLE Q2C_ADMIN;
USE WAREHOUSE Q2C_TRANSFORM_WH;
-- Attendu : 8 schémas (RAW_LANDING, RAW_HISTORY, SILVER, GOLD_CORE, GOLD_MARTS, SEMANTIC, GOVERNANCE, OPS) à accès
-- géré (YES), plus INFORMATION_SCHEMA et PUBLIC (NO).
SELECT schema_name, is_managed_access FROM Q2C.INFORMATION_SCHEMA.SCHEMATA ORDER BY schema_name;

-- Attendu : chacun des trois entrepôts relié au moniteur Q2C_MONTHLY.
SHOW WAREHOUSES LIKE 'Q2C_%';

USE ROLE Q2C_ANALYST;
USE WAREHOUSE Q2C_ANALYTICS_WH;
-- Attendu : GOLD_CORE, GOLD_MARTS, INFORMATION_SCHEMA, SEMANTIC : l'analyste ne voit ni le brut ni l'argent.
SELECT schema_name FROM Q2C.INFORMATION_SCHEMA.SCHEMATA ORDER BY schema_name;

USE ROLE Q2C_LOADER;
USE WAREHOUSE Q2C_LOAD_WH;
-- Attendu : INFORMATION_SCHEMA, RAW_LANDING.
SELECT schema_name FROM Q2C.INFORMATION_SCHEMA.SCHEMATA ORDER BY schema_name;

USE SECONDARY ROLES ALL;
