# Project Memory

## Network Operations Monitor

> This file is the handoff note for future AI coding sessions. Update it
> after each completed phase, important decision, test run, or change
> request. Do not treat planned work as completed work.

------------------------------------------------------------------------

## 1. Project identity

-   **Project:** Network Operations Monitor (NOM)
-   **Purpose:** Process a 48-hour, five-minute mobile-cell KPI dataset;
    calculate traffic; detect incidents; identify sleeping-cell
    candidates; present an operations console.
-   **Deadline context:** Initial challenge implementation targeted for
    approximately two hours.
-   **Primary stack:** Python 3.12, Pandas, ProcessPoolExecutor,
    Streamlit, Plotly, pytest.
-   **Deployment target:** Streamlit Community Cloud.
-   **Current status:** Documentation and project plan prepared.
    Application code and deployment status have not yet been verified.

## 2. Source files

Expected input files: - `data/kpi_5min.csv` - `data/cells.csv` -
`data/maintenance.csv`

Observed dataset facts from initial inspection: - KPI file: 277,759
rows. - KPI distinct cells: 480. - Cell inventory: 480 rows. - Distinct
KPI timestamps: 576. - Duplicate `(cell_id, ts)` pairs before R1:
5,482. - KPI time range: 2026-12-07 00:00 UTC to 2026-12-08 23:55 UTC. -
`cells.csv` has no latitude/longitude columns; implement a schematic
cell grid, not a geographic map.

## 3. Critical data discovery

The PRB data dictionary appears to have BRAVO and CHARLIE formats
reversed.

Observed values: - ALPHA: percentage points, with values up to
approximately 99.5. - BRAVO: percentage points, with values up to
approximately 99.5. - CHARLIE: ratio values up to approximately 0.995;
multiply by 100.

Normalize based on the observed vendor formats and document the
discrepancy in README. Do not silently follow the contradictory
dictionary.

## 4. Non-negotiable implementation decisions

1.  Read KPI data incrementally in bounded chunks.
2.  Use multiple workers and benchmark one versus four.
3.  Keep all records for a cell on the same worker/partition, or
    explicitly preserve per-cell counter state.
4.  Deduplicate `(cell_id, ts)` by greatest `ingest_seq`.
5.  Respect up to two hours of late arrival.
6.  Sort by event time before traffic calculations.
7.  First traffic reading per cell is zero.
8.  A counter decrease means restart; traffic for that interval is the
    current counter.
9.  Only `avail_sec == 0` is down; missing is not down.
10. Two or more consecutive down intervals form a cell incident.
11. Overlapping same-site incidents count as one site-level incident.
12. Planned requires full containment within the site's maintenance
    window.
13. Sleeping cells are explainable candidates, not confirmed failures.
14. Do not fabricate map coordinates or hardcode answers/candidate IDs.

## 5. Current progress

  -----------------------------------------------------------------------
  Area                    Status                  Notes
  ----------------------- ----------------------- -----------------------
  Dataset inspection      Complete (initial)      Columns, row counts,
                                                  duplicate count, vendor
                                                  PRB ranges inspected

  PRD                     Prepared                Requirements and
                                                  acceptance criteria

  Architecture            Prepared                Chunked pipeline,
                                                  worker partitioning,
                                                  watermark, deployment

  Rules                   Prepared                R1--R7 and coding
                                                  boundaries

  Phases                  Prepared                Two-hour implementation
                                                  sequence

  Design                  Prepared                Dark NOC dashboard
                                                  system

  Pipeline code           Not started / not       Update when
                          verified                implementation begins

  Detection code          Not started / not       Update when
                          verified                implementation begins

  Dashboard code          Not started / not       Update when
                          verified                implementation begins

  Tests                   Not started / not       Update when
                          verified                implementation begins

  Benchmark               Not run                 Never invent throughput

  Deployment              Not verified            Add public URL only
                                                  after successful
                                                  deployment
  -----------------------------------------------------------------------

## 6. Decisions still to confirm

-   Confirm whether the challenge page contains A6 and A7 below the
    visible A5 field. The provided screenshot only shows A1--A5.
-   Finalize the sleeping-cell heuristic and thresholds after examining
    full per-cell day-one/day-two patterns.
-   Choose chunk size based on measured memory and throughput.
-   Confirm Streamlit Community Cloud deployment limits and whether
    bundling the input CSVs is acceptable for the repository/submission.

## 7. Latest completed work

**Initial documentation set created.** No application implementation has
been verified yet.

## 8. Update log

  -----------------------------------------------------------------------
  Date                                Update
  ----------------------------------- -----------------------------------
  2026-12-14                          Created initial PRD, Architecture,
                                      Rules, Phases, Design, and Memory
                                      documents from the challenge
                                      screenshots and inspected CSV
                                      schemas/data ranges.

  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 9. Instructions for the next AI session

Before coding: 1. Read this file and all five companion documents. 2.
Inspect the actual repository tree and current Git status. 3. Confirm
the three CSV files exist at the documented paths. 4. Start with Phase
1; do not build the dashboard before the pipeline contract is tested. 5.
Update this file with actual files created, commands run, test results,
unresolved bugs, and the next exact task.

When reporting progress, distinguish clearly between **planned**,
**implemented**, and **tested**.
