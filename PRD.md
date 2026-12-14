# Product Requirements Document (PRD)

## Network Operations Analytics & Incident Detection

**Project name:** Network Operations Monitor (NOM)\
**Version:** 1.0\
**Status:** Initial specification\
**Primary deliverable:** A publicly accessible web console backed by a
reproducible, multi-worker CSV processing pipeline.

------------------------------------------------------------------------

## 1. Problem statement

A mobile network contains 480 cells. Each cell is expected to emit one
KPI row every five minutes. The supplied dataset contains 48 hours of
readings in arrival order. Rows may arrive late (up to two hours after
their event interval) or more than once.

Build an application that processes the supplied data, identifies
network incidents, calculates downlink traffic, detects cells that
appear available but carry no traffic when traffic would normally be
expected, and presents the results in an operator-friendly console.

Telecom domain knowledge is not required. The implementation must follow
the challenge rules and the actual data.

## 2. Goals

1.  Process `kpi_5min.csv` incrementally, row by row / in bounded
    chunks, without loading the entire KPI file into memory as one
    DataFrame.
2.  Use more than one worker and measure throughput with one worker and
    four workers.
3.  Apply the seven specified rules (R1--R7) deterministically.
4.  Produce seven answer values from the processed dataset.
5.  Provide a web console with incident details, a time-aware view of
    all cells, and sleeping-cell candidates supported by evidence.
6.  Document assumptions, data-quality discoveries, execution
    instructions, and benchmark results in `README.md`.

## 3. Target users

-   **Network operations engineer:** needs to see what broke, when,
    where, and whether maintenance explains it.
-   **Operations analyst:** needs reliable traffic and utilization
    summaries.
-   **Technical evaluator:** needs to inspect the pipeline, reproduce
    the seven answers, compare worker performance, and request a live
    code change.

## 4. In scope

### Data processing

-   Read the KPI CSV incrementally using a configurable chunk size.
-   Preserve source arrival order using `ingest_seq`.
-   Deduplicate by cell and event interval using R1.
-   Accommodate late rows up to the two-hour allowance in R2.
-   Normalize PRB values based on observed vendor formats.
-   Calculate traffic from running counters.
-   Join KPI data to the cell and maintenance reference files.

### Detection

-   Identify down intervals using `avail_sec`.
-   Form cell-level incidents from consecutive down intervals.
-   Merge overlapping incidents at the same site for site-level
    counting/presentation.
-   Classify an incident as planned only when the complete incident
    interval is inside an approved maintenance window for that site.
-   Identify sleeping-cell candidates using availability, traffic
    history, time-of-day patterns, and peer activity. Display evidence
    and confidence/reasoning rather than claiming a candidate is
    definitively faulty.

### Console

-   Summary KPI cards.
-   Incident list with planned/unplanned status and filters.
-   Cell status grid over time (a schematic grid, not a geographic map).
-   Sleeping-cell candidate list with evidence.
-   Traffic and PRB charts.
-   Pipeline run details and worker benchmark.

## 5. Out of scope

-   Connecting to live mobile network equipment.
-   Sending commands to antennas or changing network configuration.
-   Real geographic mapping: the supplied `cells.csv` has no
    latitude/longitude columns. Do not fabricate coordinates.
-   Predictive machine learning as a requirement. Begin with explainable
    rules and statistical baselines.
-   User accounts, authentication, billing, or external telecom APIs.
-   Claiming that a sleeping-cell candidate is a confirmed outage
    without corroborating evidence.

## 6. Input datasets

  -----------------------------------------------------------------------
  File                    Purpose                 Observed columns
  ----------------------- ----------------------- -----------------------
  `kpi_5min.csv`          KPI observations        `ingest_seq`, `ts`,
                                                  `cell_id`,
                                                  `dl_bytes_total`,
                                                  `prb_util`, `rrc_conn`,
                                                  `drop_calls`,
                                                  `call_attempts`,
                                                  `avail_sec`

  `cells.csv`             Cell inventory and      `cell_id`, `site_id`,
                          metadata                `cluster`, `vendor`,
                                                  `band_mhz`, `status`,
                                                  `decommissioned_at`

  `maintenance.csv`       Approved maintenance    `ticket`, `site_id`,
                          windows                 `activity`,
                                                  `start_ist`, `end_ist`
  -----------------------------------------------------------------------

Dataset inspection baseline: 277,759 KPI rows, 480 distinct KPI cell
IDs, 480 inventory rows, 576 distinct five-minute timestamps, and 5,482
duplicate `(cell_id, ts)` pairs before applying R1. The KPI timestamps
span 2026-12-07 00:00 UTC through 2026-12-08 23:55 UTC.

## 7. Functional requirements

  -----------------------------------------------------------------------
  ID                      Requirement             Acceptance check
  ----------------------- ----------------------- -----------------------
  FR-01                   Incremental CSV         KPI file is read in
                          ingestion               bounded chunks; code
                                                  does not call an
                                                  unbounded full-file
                                                  `read_csv` for the KPI
                                                  dataset.

  FR-02                   Parallel workers        At least two workers
                                                  are used; worker count
                                                  is configurable.

  FR-03                   Deterministic           For each
                          deduplication           `(cell_id, ts)`, retain
                                                  the row with the
                                                  greatest `ingest_seq`.

  FR-04                   Late data handling      A reading is not
                                                  considered final until
                                                  the event-time
                                                  watermark has passed
                                                  its allowed lateness.

  FR-05                   Traffic                 Traffic follows R3,
                                                  including first-reading
                                                  and counter-reset
                                                  cases.

  FR-06                   Down intervals          Only `avail_sec == 0`
                                                  is down. Missing rows
                                                  are not down.

  FR-07                   Incidents               At least two
                                                  consecutive down
                                                  intervals form a cell
                                                  incident; overlapping
                                                  incidents at the same
                                                  site count as one site
                                                  incident.

  FR-08                   Maintenance             Planned only if the
                                                  complete incident is
                                                  within the site's
                                                  maintenance window.

  FR-09                   PRB                     Values are normalized
                                                  to percentage points
                                                  and empty values are
                                                  excluded from the mean.

  FR-10                   Sleeping candidates     Candidate output
                                                  includes evidence,
                                                  method, and
                                                  limitations.

  FR-11                   Console                 All required views are
                                                  accessible from the
                                                  deployed web
                                                  application.

  FR-12                   Benchmark               Same dataset and
                                                  environment are used
                                                  for one-worker and
                                                  four-worker
                                                  measurements.

  FR-13                   Reproducibility         README documents setup,
                                                  run, deployment,
                                                  answers, findings, and
                                                  benchmark method.
  -----------------------------------------------------------------------

## 8. Seven required outputs

The application must calculate these from its own pipeline output, not
hardcode them:

-   **A1:** Number of readings remaining after R1.
-   **A2:** Total traffic in decimal GB across all cells and 48 hours,
    using R3.
-   **A3:** Number of unplanned site-level incidents after R4, R5, and
    R6.
-   **A4:** Mean normalized PRB percentage across clean readings,
    excluding empty values.
-   **A5:** Sleeping-cell candidate IDs, comma-separated.
-   **A6--A7:** Preserve the exact labels and definitions from the
    challenge page when they are available; do not invent definitions.
    Add them to this PRD and the answer interface after confirming the
    complete page.

> Note: The supplied screenshot shows only A1--A5 in the visible portion
> of the Answers section. Confirm whether additional answer fields exist
> below the captured area before submission.

## 9. Non-functional requirements

-   **Correctness:** calculations are deterministic and testable.
-   **Memory efficiency:** bounded input chunks; avoid retaining raw
    duplicate rows unnecessarily.
-   **Performance:** expose chunk size and worker count; record elapsed
    time and rows/second.
-   **Explainability:** incident and sleeping-cell results must show
    supporting evidence.
-   **Resilience:** malformed rows and missing values are counted and
    reported; do not silently convert them into outages.
-   **Portability:** Python 3.12 environment, local run, and free hosted
    deployment.
-   **Usability:** readable dark dashboard, clear status labels,
    filters, and responsive layout.

## 10. Success criteria

The project is complete when: 1. A clean environment can install
dependencies and run the app from README instructions. 2. The pipeline
processes the supplied KPI file incrementally and uses multiple workers.
3. All seven challenge answers are computed by code and recorded in
README (once all answer prompts are confirmed). 4. The PRB
data-dictionary discrepancy is documented. 5. The console exposes
incidents, cell status over time, sleeping candidates with evidence, and
pipeline performance. 6. A public repository and working deployment URL
are submitted.
