# Features catalogue

[← Overview](../ARCHITECTURE.md) · What remains: [roadmap.md](roadmap.md) · Defects: [defects.md](defects.md)

**What the solution does, and what proves it.** One line per feature, with a stable identifier (`AREA-NN`). A new
feature enters here **before** it is coded, with status *Planned*, and is validated by Frantz; it becomes *Done*
once its proof exists.

- **Type:** *Functional* (what a user sees or does), *Technical* (how the solution does it), *Non-functional*
  (quality, following the **ISO/IEC 25010** characteristics).
- **Proof:** a test carrying the feature's identifier (`@pytest.mark.feature("AREA-NN")`), an automatic check, or
  "Manual" with its reason. A *Done* feature without proof is visible debt, never a silent gap.

## Source system (SOURCE): the simulated operational system

| ID | Feature | Type | Status | Proof |
|---|---|---|---|---|
| SOURCE-01 | A dedicated Odoo Community 19 with the pinned OCA modules (quote revisions, contracts, credit control) starts from the repository: `tools/odoo.py up` then `init`, one environment, reachable on 127.0.0.1 only | Technical | Done | `tests/tools/test_odoo_tool.py`; Manual: `up` and `init` on 2026-11-30, 14 modules installed, no demo data |
| SOURCE-02 | The simulator fills Altaira Telecom's Odoo day by day under a frozen clock, from quote to cash, with the backward events of each stage, deterministically from a seed | Functional | Done | `tests/source/test_plan.py`, `tests/source/test_vat.py`; Check: `tools/odoo.py verify` after each run; Manual: full run of 2026-11-30, 3,523 quotes, 21,962 invoices, 18,996 payments, 0 failures |
| SOURCE-03 | Volumes, rates, durations, catalogue, reasons and planted patterns are parameters in `data/source/`, never values in the code | Technical | Done | `tests/source/test_plan.py` |
| SOURCE-04 | The simulated data is coherent within each table and between tables: 37 checks (customers, quotes, orders, tasks, deliveries, contracts, invoices, credit notes, payments, reminders, disputes, chronology), each counting the rows it examines, run by `tools/odoo.py verify` | Non-functional | Done | `tests/source/test_coherence.py`, `tests/source/test_plan.py`; Check: `tools/odoo.py verify` after each run |

## Governance (GOV): the meaning of the data

| ID | Feature | Type | Status | Proof |
|---|---|---|---|---|
| GOV-01 | The ontology of the operational data: business concepts, their definitions, how they relate, the Odoo models that hold them; one source (`data/governance/ontology.json`), its page generated with a diagram | Functional | Done | `tests/governance/test_dictionary.py`; Check: `tools/build_dictionary.py --check` |
| GOV-02 | The data dictionary of the Odoo models in scope: per field the Odoo label, a business definition, the type, the allowed values with their meaning and frequency (or a range, or examples) and the personal data class; Odoo's metadata read from the running instance, definitions curated, the page generated; no value shown for personal or company-identifying data | Functional | Done | `tests/governance/test_dictionary.py`; Check: `tools/build_dictionary.py --check` |

## Platform (PLATFORM): the Snowflake foundation

| ID | Feature | Type | Status | Proof |
|---|---|---|---|---|
| PLATFORM-01 | One database `Q2C` with a schema per layer (raw landing, raw history, silver, gold core, gold marts, semantic, governance, operations), each with managed access, and three extra-small warehouses suspended after a minute, created by versioned scripts that only create what is missing | Technical | Done | Manual: run by Frantz on 2026-11-30, `platform/snowflake/90_check.sql` as each role: expected schemas and warehouses |
| PLATFORM-02 | Least-privilege roles: an admin role owning the platform, a loader writing raw landing only, a transformer reading raw and building the layers above, an analyst reading gold and semantic only; each with its own warehouse | Non-functional | Done | Manual: run by Frantz on 2026-11-30, `platform/snowflake/90_check.sql` as each role: expected schemas and warehouses |
| PLATFORM-03 | A monthly credit quota on the platform's warehouses: notified at 75 % and 90 %, suspended at 100 % | Non-functional | Done | Manual: run by Frantz on 2026-11-30, `platform/snowflake/90_check.sql` as each role: expected schemas and warehouses |
| PLATFORM-04 | The GitHub repository is mirrored in Snowflake (`Q2C.OPS.REPO`, public, no secret), readable by the transformer, for dbt and Streamlit deployments | Technical | Done | Manual: created by Frantz on 2026-11-30, fetched |

## Maintainability and security (MAINT, SEC)

| ID | Feature | Type | Status | Proof |
|---|---|---|---|---|
| MAINT-01 | The same guards before each commit, before each push and in CI: lint, format, file size, documentation links, features catalogue, defects register, data dictionary, tests (`tools/hooks.py`, reused from the workspace's projects) | Non-functional | Done | Check: `tools/hooks.py ci` in `.github/workflows/ci.yml` |
| SEC-01 | Secrets detected at each commit and over the whole history in CI (gitleaks, pinned by digest); dependencies pinned in `uv.lock` and proposed for update weekly by Dependabot | Non-functional | Done | Check: gitleaks in `tools/hooks.py`; `.github/dependabot.yml` |
