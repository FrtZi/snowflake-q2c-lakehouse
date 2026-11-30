-- Le dépôt GitHub vu depuis Snowflake : dbt et Streamlit se déploieront depuis lui (PLATFORM-04).
-- Dépôt public : aucun secret. Snowflake n'en voit que ce qui est poussé, rafraîchi par ALTER GIT REPOSITORY ... FETCH.
-- Idempotent. À lancer après 03_database.sql ; l'intégration demande ACCOUNTADMIN.

USE ROLE ACCOUNTADMIN;

CREATE API INTEGRATION IF NOT EXISTS Q2C_GITHUB
    API_PROVIDER = git_https_api
    API_ALLOWED_PREFIXES = ('https://github.com/FrtZi/')
    ENABLED = TRUE
    COMMENT = 'Altaira Telecom Q2C: read access to the public GitHub repository';
GRANT USAGE ON INTEGRATION Q2C_GITHUB TO ROLE Q2C_ADMIN;

USE ROLE Q2C_ADMIN;

CREATE GIT REPOSITORY IF NOT EXISTS Q2C.OPS.REPO
    API_INTEGRATION = Q2C_GITHUB
    ORIGIN = 'https://github.com/FrtZi/snowflake-q2c-lakehouse.git'
    COMMENT = 'Altaira Telecom Q2C: the project repository, for dbt and Streamlit deployments';
GRANT USAGE ON SCHEMA Q2C.OPS TO ROLE Q2C_TRANSFORMER;
GRANT READ ON GIT REPOSITORY Q2C.OPS.REPO TO ROLE Q2C_TRANSFORMER;

ALTER GIT REPOSITORY Q2C.OPS.REPO FETCH;
SHOW GIT BRANCHES IN Q2C.OPS.REPO;
