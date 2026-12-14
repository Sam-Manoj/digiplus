# Architecture

## Network Operations Monitor

**Architecture style:** Single Python application with a modular
processing engine and Streamlit presentation layer.\
**Deployment target:** Streamlit Community Cloud.\
**Runtime target:** Python 3.12.

------------------------------------------------------------------------

## 1. High-level architecture

``` text
                  ┌──────────────────────────────┐
                  │       Streamlit UI           │
                  │ Overview / Incidents / Cells │
                  │ Sleeping / Performance       │
                  └──────────────┬───────────────┘
                                 │ reads processed results
                  ┌──────────────▼───────────────┐
                  │       Analysis service      │
                  │ Aggregations + view models  │
                  └──────────────┬───────────────┘
                                 │
       ┌─────────────────────────▼─────────────────────────┐
       │                 Processing pipeline               │
       │                                                   │
       │ CSV reader → bounded chunks → worker partitioning │
       │                         → validation              │
       │                         → deduplication           │
       │                         → event-time ordering     │
       │                         → KPI calculations        │
       └───────────────┬───────────────────────┬───────────┘
                       │                       │
              ┌────────▼────────┐     ┌────────▼─────────┐
              │ Worker 1..N     │     │ Reference inputs │
              │ Cell partitions │     │ cells.csv        │
              │ by cell_id      │     │ maintenance.csv  │
              └────────┬────────┘     └────────┬─────────┘
                       └────────────┬──────────┘
                                    │
                         ┌──────────▼──────────┐
                         │ Result store/cache  │
                         │ Aggregates + detail │
                         └─────────────────────┘
```

The CSV replay is the simulated feed. It is not a connection to a live
telecom collector.

## 2. Processing design

### 2.1 Incremental reader

Use `pandas.read_csv(..., chunksize=CHUNK_SIZE)` or Python's CSV reader
to bound input memory. The KPI file must not be loaded as one complete
DataFrame.

Each input row carries: - `ingest_seq`: source arrival sequence. - `ts`:
event interval start in UTC. - `cell_id`: cell identity.

Validate required columns and parse timestamps as timezone-aware UTC
values.

### 2.2 Worker partitioning

Use `concurrent.futures.ProcessPoolExecutor` with a configurable worker
count. Partition by a stable hash of `cell_id`, so all rows for a cell
are routed to the same worker. This is important because traffic deltas
depend on the previous reading for that cell.

Do not independently calculate traffic on arbitrary file chunks: the
previous reading may be in another chunk. If chunk processing is
parallelized, carry per-cell boundary state between chunks or partition
by cell ownership before computing time-series deltas.

Benchmark one worker and four workers using the same input, chunk size,
and machine. Report actual results; parallel execution may not be faster
for every workload.

### 2.3 Late rows and watermark

R2 allows a row to arrive up to two hours after its event interval. For
a streaming/replay implementation: - Track the greatest event time
observed. - Define the event-time watermark as
`max_event_time - 2 hours`. - Do not finalize intervals newer than the
watermark. - Keep deduplication state for intervals that are still
eligible to receive a late duplicate. - At end-of-file, flush remaining
buffered intervals because the provided replay is complete.

For the finite CSV challenge, an alternative deterministic
implementation is to ingest incrementally into a bounded temporary
SQLite staging table, then finalize after replay. This preserves the
row-by-row ingestion requirement without keeping the full raw file in
RAM.

### 2.4 Deduplication

Deduplicate on `(cell_id, ts)`. Retain the row with the highest
`ingest_seq`. Ensure this is deterministic even if chunks are processed
in parallel.

### 2.5 Time-series calculations

After deduplication, sort each cell's readings by `ts`: - First reading
volume is zero. - If current counter is greater than or equal to
previous counter, volume is the difference. - If current counter is
lower, treat it as a counter restart and volume equals the current
counter. - Sum byte volume over all cells and convert to decimal GB by
dividing by 1,000,000,000.

Missing intervals are not synthesized as down intervals. Preserve a
distinction between missing, available, and down.

## 3. Detection services

### Traffic service

Implements R3 and produces per-cell/per-interval traffic volumes and
total network traffic.

### Availability and incident service

Implements R4 and R5: 1. A reading is down only if `avail_sec == 0`. 2.
Missing reading is unknown/missing, not down. 3. At least two
consecutive observed down intervals for a cell form an incident. 4.
Build cell-level incident intervals. 5. Merge overlapping incident
intervals for cells at the same `site_id` into one site-level incident.

### Maintenance classifier

Implements R6. Convert maintenance IST times and KPI UTC times to
comparable timezone-aware instants. Classify as planned only if the
complete incident interval is contained in a maintenance window for the
same site. Partial overlap is unplanned.

### PRB service

Implements R7 and vendor-specific normalization based on the actual
values in the supplied data. The raw data inspection indicates: - ALPHA
values are percentage points (observed maximum 99.5). - BRAVO values are
percentage points (observed maximum 99.5). - CHARLIE values are ratios
(observed maximum 0.995), so multiply by 100. Keep missing/empty values
out of the mean. Validate ranges and report unexpected values rather
than silently clipping them.

### Sleeping-cell service

Use an explainable heuristic, not a binary rule based only on zero
traffic: - Candidate must be available (`avail_sec > 0`) during the
suspected intervals. - Candidate must show zero or near-zero traffic
over a sustained period. - Compare the same cell's activity at similar
times on the other day. - Compare with active peer cells at the same
site/cluster and similar time. - Exclude decommissioned cells and
account for missing readings. - Return evidence such as duration,
availability, traffic, peer activity, and historical baseline. The
challenge mentions planted sleeping cells on day 2; tune and validate
the heuristic against the full two-day pattern, without hardcoding cell
IDs.

## 4. Data model

### KPI reading

`ingest_seq`, `ts_utc`, `cell_id`, `dl_bytes_total`, `prb_util`,
`rrc_conn`, `drop_calls`, `call_attempts`, `avail_sec`, `vendor`,
`site_id`, `cluster`.

### Cell inventory

`cell_id`, `site_id`, `cluster`, `vendor`, `band_mhz`, `status`,
`decommissioned_at`.

### Maintenance window

`ticket`, `site_id`, `activity`, `start_ist`, `end_ist`, plus normalized
UTC start/end for comparisons.

### Derived records

-   Clean reading after R1.
-   Traffic volume per cell and interval.
-   Cell incident.
-   Merged site incident.
-   Sleeping-cell candidate with evidence.
-   Pipeline benchmark run.

## 5. Suggested repository structure

``` text
network-operations-monitor/
├── app.py
├── requirements.txt
├── README.md
├── PRD.md
├── Architecture.md
├── Rules.md
├── Phases.md
├── Design.md
├── Memory.md
├── data/
│   ├── kpi_5min.csv
│   ├── cells.csv
│   └── maintenance.csv
├── src/
│   ├── config.py
│   ├── pipeline/
│   │   ├── reader.py
│   │   ├── partition.py
│   │   ├── worker.py
│   │   └── orchestrator.py
│   ├── detection/
│   │   ├── traffic.py
│   │   ├── incidents.py
│   │   ├── maintenance.py
│   │   ├── prb.py
│   │   └── sleeping.py
│   ├── services/
│   │   ├── analysis.py
│   │   └── results.py
│   └── ui/
│       ├── overview.py
│       ├── incidents.py
│       ├── cell_grid.py
│       ├── sleeping.py
│       └── performance.py
└── tests/
    ├── test_deduplication.py
    ├── test_traffic.py
    ├── test_incidents.py
    ├── test_maintenance.py
    └── test_prb.py
```

## 6. Technology stack

  ------------------------------------------------------------------------------------------
  Layer                   Choice                                     Reason
  ----------------------- ------------------------------------------ -----------------------
  Language                Python 3.12                                Broad library support
                                                                     and fast development

  CSV processing          Pandas chunked reader / Python `csv`       Bounded-memory
                                                                     ingestion

  Parallelism             `concurrent.futures.ProcessPoolExecutor`   Multiple CPU workers

  Staging (optional)      SQLite                                     Disk-backed staging and
                                                                     deterministic
                                                                     finalization

  Analysis                Pandas + NumPy                             Grouping, time-series
                                                                     and numerical
                                                                     operations

  UI                      Streamlit                                  Single Python app and
                                                                     rapid dashboard
                                                                     delivery

  Charts                  Plotly                                     Interactive time-series
                                                                     and heatmap/grid views

  Tests                   pytest                                     Deterministic rule
                                                                     tests

  Version control         Git + GitHub                               Public repository and
                                                                     review

  Hosting                 Streamlit Community Cloud                  Free GitHub-connected
                                                                     deployment
  ------------------------------------------------------------------------------------------

## 7. Deployment flow

1.  Push the repository to GitHub.
2.  Keep `requirements.txt` at repository root.
3.  Configure Streamlit Community Cloud to run `app.py`.
4.  Ensure the three input CSV files are included if repository size and
    challenge rules permit.
5.  Run a small smoke test after deployment.
6.  Record the public URL and exact commit in README.

Do not depend on ephemeral local output files for the deployed app.
Recompute or cache derived results safely from the bundled input files.
