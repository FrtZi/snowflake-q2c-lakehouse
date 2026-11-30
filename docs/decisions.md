# Decisions: why these choices

[← Overview](../ARCHITECTURE.md)

Each structuring choice, with the options set aside and why. Dated entries keep the history; the newest come first.

## 2026-11-30 — The Snowflake foundation

- **One environment, one database `Q2C`**, as for Odoo: a demo needs no second copy. *Set aside:* development and
  production databases (twice the objects and grants, for one person).
- **A schema per layer, with managed access**: only the platform's admin role grants rights, never the role that
  created an object (dbt's, for instance). *Set aside:* one schema for everything (no boundary between layers).
- **Four functional roles** (admin, loader, transformer, analyst), each with its own extra-small warehouse,
  suspended after a minute; the admin role under SYSADMIN. *Set aside:* database roles as access roles under the
  functional roles (Snowflake's pattern for large platforms; one more level for four roles).
- **A monthly resource monitor of 10 credits** on the three warehouses; serverless services (Snowpipe, tasks,
  Cortex) will get a Snowflake budget at their own step, since a resource monitor does not see them.
- **Plain SQL scripts, idempotent, run in order**: they create what is missing and replace nothing; they run as is
  in Snowsight, in VS Code or with the Snowflake CLI. *Set aside:* Terraform (state to keep, for a few objects);
  Snowflake CLI templating (scripts that no longer run in a worksheet).
- **The roles were created by ACCOUNTADMIN**, which owns them (Frantz). Snowflake's practice is USERADMIN to
  create roles and SECURITYADMIN to grant them; the first version of `01_roles.sql`, written that way, created
  nothing on this account, and the cause was not pinned down. The script now says what the account holds.
  *To reconsider* if the platform outgrows a demo: hand the roles' ownership over to USERADMIN.
- **The GitHub repository is mirrored in Snowflake** (`Q2C.OPS.REPO`), for dbt and Streamlit to deploy from it.
- **Checking a role means switching off secondary roles**: Snowsight activates all of a user's roles by default, so
  ACCOUNTADMIN would make every role look all-seeing (`90_check.sql`).

## 2026-11-30 — Licence: Apache-2.0

- **Apache License 2.0** for the whole repository, code and documents (Frantz). Its section 6 states that the
  licence grants no right to use the licensor's names and trademarks: the fictional company carries the name of
  Altaïra. *Set aside:* MIT (shorter, but silent on trademarks and patents); a separate CC BY 4.0 for the
  documents (two licences to explain for no gain here).
- The OCA modules (AGPL) are downloaded at setup, never distributed with the repository: they do not constrain
  its licence.

## 2026-11-30 — Ontology and data dictionary of the operational data

- **Three sources, each fact once**: the concepts and their relations (`ontology.json`), the fields in scope with
  their business definition and personal data class (`dictionary.json`), and what Odoo itself knows about each
  field (`odoo_metadata.json`: label, type, linked model, allowed values with their labels, examples), read from
  the running instance. The pages are generated from them and checked up to date in CI, which needs no Odoo.
  *Set aside:* writing the dictionary by hand (Odoo's labels and allowed values would be copied, and would drift);
  a data catalogue tool (another service to run, for a demo whose platform will be Snowflake's own catalogue).
- **The fields in scope are the ones the platform will extract**: 29 models, the business ones and the small
  tables that give them meaning (stages, tags, fiscal positions, activity types).
- **No value is ever shown for personal or company-identifying data**, even generated: the habit matters more
  than the case.

## 2026-11-30 — Quality guards, reused

- **The guards of the workspace's other projects, copied**: the hooks runner, the file size, link, catalogue and
  defects checks, the CI workflow and Dependabot, with this repository's own list of checks. *Set aside:* writing
  them again; the pre-commit framework (another tool, for the same commands).
- **No type checker yet**: the simulator's Odoo side imports Odoo, which only exists inside its container; a type
  checker would mostly report missing imports. To reconsider with the ingestion code, which will run locally.

## 2026-11-30 — Coherence of the simulated data, checked in the source

- **37 SQL checks on Odoo's database**, run by `tools/odoo.py verify` after each simulation (Frantz: avoid
  incoherent data). Within each table (a record complete and right by itself) and between tables (links exist,
  amounts agree, the five stages follow each other in time). Grouped by business domain: sales, delivery, finance.
  *Set aside:* checking only later, in dbt on Snowflake (an incoherence would travel through ingestion before
  being caught, and its cause would be harder to find); Great Expectations or Soda (another tool to run against
  a demo database, for checks that are plain SQL).
- **A check states what it examines and what makes a row faulty**; it reports how many rows it examined and fails
  if none (DEF-007).
- **Checks hold at any stopping date**: a case still in progress is never faulty. Where an error is planted and
  its correction planned (a wrong VAT invoice), the check allows a grace period from the parameters.

## 2026-11-30 — The simulated Odoo: how it is built and filled

- **One environment, local, in Docker**: Odoo Community 19 and PostgreSQL 18, the images and digests of Altaïra's
  own Odoo stack. *Set aside:* several environments (a demo needs one); a custom image (the official one already
  ships freezegun).
- **OCA modules pinned by commit, downloaded as archives** by `tools/oca.py` (four repositories, seven modules).
  *Set aside:* git submodules (whole repositories of hundreds of modules for seven); copying the code into the
  repository (it is not ours to maintain).
- **The simulator is split in two**: a plan in plain Python (who quotes what, which errors, when), tested without
  Odoo; and an adapter applying each event through Odoo's ORM, so Odoo's own logic computes amounts, taxes,
  states and history. *Set aside:* writing rows straight into PostgreSQL (fast, but nothing would be real Odoo
  data: no tracking, no computed fields, no accounting).
- **Frozen clock = freezegun plus the cursor's clock**: Odoo stamps records with the transaction's time, not
  Python's (DEF-001). *Set aside:* rewriting the dates in SQL afterwards (fragile, and the chatter would disagree).
- **Where each rework reason is recorded, as a user would**: a tag on the quote revision or the order, a tag on
  the delivery task put on hold, the reference of the credit note, a "Dispute" activity on the invoice. *Set
  aside:* a custom Odoo module with a reason field (the source would no longer be standard Odoo).
- **Contracts start at activation**: the order's contract is created when the service is live, and invoiced
  first on the planned billing day. One-time charges are invoiced from the order. *Set aside:* contracts at order
  confirmation (they would bill before the service exists).
- **Odoo's scheduled actions are off**: they would run on the real clock. The simulator calls them at the
  simulated day: contract invoicing every day, credit control once a month.

## 2026-11-30 — Ingestion and orchestration

- **Snowpipe, triggered by the extractor's call to its REST endpoint**, from an internal stage. *Set aside:*
  auto-ingest from cloud storage (needs a bucket and AWS setup, which we avoid); auto-ingest on an internal stage
  (preview, AWS only); `COPY` from a task (simplest, but does not show Snowpipe).
- **One extract per simulated day**, rows changed by `write_date`, in Parquet: the daily grain of the raw history.
- **Snowflake Tasks** for everything inside Snowflake, plus a local daily job for simulate, extract, upload.
  *Set aside:* Airflow, Dagster, Prefect (a service to host for a demo); GitHub Actions on a schedule (CI, not a
  runtime).
- **The account is on AWS Frankfurt.** No AWS-side configuration is used.

## 2026-11-30 — The data platform's layers

- **Raw in two parts**: an append-only landing (every version as received, never updated) and a history in SCD2
  derived from it by dbt, with `valid_from` taken from Odoo's `write_date`. *Set aside:* dbt snapshots (their
  table is state: lost, the history is gone).
- **One silver, one linear path**: raw → silver → gold horizontal (business data products, the event log
  included) → gold vertical (KPI marts) → semantic view. *Set aside:* a separate silver for the event log (two
  paths from one source can diverge).
- **Odoo stays local.** *Set aside for now:* Odoo in Snowpark Container Services or on Snowflake Postgres (credits
  while it runs, and the ingestion step would vanish from the demo); kept as a later trial.

## 2026-11-30 — Source data: a simulated Odoo, telecom quote-to-cash

- **Odoo Community 19 with OCA modules as the operational system**, filled by a simulator: a real ERP data model,
  workflow and change history. *Set aside:* Snowflake's TPC-H and TPC-DS (no quotes, invoices or credit notes);
  OCEL 2.0 "Order Management" (no quotes or invoices, no licence stated); BPI Challenge 2019 (real company data,
  purchase-to-pay); files generated without an ERP (we would design the source model ourselves).
- **Scope: full quote-to-cash at a B2B telecom operator**, invoicing and collection included. The use case is in
  [spec/use-case.md](spec/use-case.md).

## 2026-11-27 — The repository and the stack

- **Public from the start**, under the golden rules. *Set aside:* private first (one more step for nothing).
- **dbt Core run inside Snowflake** (dbt Projects on Snowflake). *Set aside:* dbt Core from CI, dbt Cloud.
- **Streamlit in Snowflake** for the dashboard. *Set aside:* an outside BI tool.
- **Cortex** for the agent: a Cortex Agent over a semantic view. *Set aside:* an outside language model.
