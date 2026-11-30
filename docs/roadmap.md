# Roadmap

[← Overview](../ARCHITECTURE.md) · Done so far: [features.md](features.md) · Why: [decisions.md](decisions.md)

What is left, in order. Each step enters the catalogue (status *Planned*) and is validated before it is built.

## Release 1, the end-to-end demo

Done: the licence (Apache-2.0), the Snowflake foundation (PLATFORM), the simulated source (SOURCE), the quality guards (MAINT-01, SEC-01), the ontology and the data dictionary
(GOV-01, GOV-02).

1. **Ingestion**: a daily extract per simulated day (rows changed, by `write_date`) to Parquet, uploaded to an
   internal stage and loaded by Snowpipe, called by the extractor. The extractor runs inside the
   simulation's day loop, so the raw history sees each day's versions: one more full run once it exists.
2. **Medallion layers with dbt** (dbt Projects on Snowflake): raw landing (append-only) → raw history (SCD2) →
   silver → gold horizontal (business data products, the event log) → gold vertical (KPI marts).
3. **Governance**: glossary, dictionary, tags, masking and row access policies.
4. **Semantic view** of the indicators.
5. **Streamlit dashboard**: funnel, cycle time, First Time Right, collection.
6. **Cortex agent** over the semantic view.
7. **Orchestration**: Snowflake Tasks plus the local daily job.

## Later (could)

- Odoo running inside Snowflake (Snowpark Container Services), to compare with the local setup.
