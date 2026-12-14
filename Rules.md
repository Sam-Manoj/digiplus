# Project Rules

## Engineering, data, and AI-agent boundaries

These rules are the implementation contract. When a requirement
conflicts with an assumption or a data-dictionary description, inspect
the actual data and the challenge's explicit rules. Record discrepancies
instead of hiding them.

------------------------------------------------------------------------

## 1. Technology boundaries

### Use

-   Python 3.12.
-   Pandas and NumPy for data processing.
-   Python standard library for CSV, datetime, multiprocessing,
    concurrency, logging, and SQLite.
-   Streamlit for the web UI.
-   Plotly for interactive charts.
-   pytest for tests.
-   ProcessPoolExecutor for CPU-parallel worker execution.

### Avoid unless explicitly justified

-   A separate React/Next.js frontend and API backend: unnecessary for
    the two-hour delivery target.
-   Paid APIs or paid hosting.
-   External telecom services or credentials.
-   Heavy machine-learning frameworks: the sleeping-cell requirement can
    initially be met with explainable time-series rules.
-   Docker or orchestration infrastructure for the initial submission.
-   Fabricated geographic coordinates.

Keep dependencies small and pin tested versions in `requirements.txt`
before final deployment.

## 2. Data integrity rules

1.  Never modify the original CSV files.
2.  Treat `ts` as the start of a five-minute interval in UTC.
3.  Treat `ingest_seq` as arrival order; higher value wins for duplicate
    `(cell_id, ts)` keys.
4.  Deduplicate only after considering the highest `ingest_seq`.
5.  A row arriving late is still valid if it is within the two-hour
    allowance.
6.  Do not interpret missing rows as zero values.
7.  Do not interpret missing rows as outages.
8.  Do not infer a cell's location from its ID.
9.  Do not silently discard malformed rows; count them and expose a
    diagnostic.
10. Do not hardcode final challenge answers or sleeping-cell IDs.

## 3. R1--R7 implementation contract

### R1 --- Duplicates

There must be one reading per cell per five-minute interval. If several
rows exist, retain the row with the greatest `ingest_seq`.

Key: `(cell_id, ts)`.

### R2 --- Late rows

A row may arrive up to two hours after its event interval. Keep the
interval eligible for deduplication until the two-hour event-time
lateness allowance has passed. Finalization must not depend on arbitrary
chunk boundaries.

### R3 --- Traffic

`dl_bytes_total` is a running counter per cell.

For each cell, in chronological event-time order: - First reading:
volume = current counter only if the challenge explicitly defines
first-reading behavior; this challenge explicitly says first reading
counts as zero, so use zero. - If current counter \>= previous counter:
volume = current - previous. - If current counter \< previous counter:
counter restarted; volume = current counter. - Total decimal GB =
sum(volume bytes) / 1,000,000,000.

Do not calculate traffic in arrival order. Do not reset the previous
counter merely because a CSV chunk ended.

### R4 --- Down

A cell is down only when `avail_sec == 0`. - `avail_sec > 0`: not
down. - Missing row: unknown/missing, not down. - `avail_sec` missing:
unknown, not down. Do not infer down from low traffic, zero RRC
connections, or missing data.

### R5 --- Incident

An incident requires at least two consecutive down intervals for the
same cell. Consecutive means adjacent five-minute event intervals with
observed down rows; a missing interval breaks the sequence.

At site level, overlapping incidents for cells belonging to the same
`site_id` count as one. Preserve cell-level evidence while reporting the
merged site-level event.

### R6 --- Planned maintenance

An incident is planned only when its entire interval falls inside an
approved maintenance window for the same site. Any partial overlap or no
matching window means unplanned.

Normalize `start_ist` and `end_ist` from India Standard Time (UTC+05:30)
to timezone-aware UTC before comparing with KPI timestamps. Be explicit
about inclusive/exclusive interval endpoints and use the same convention
consistently.

### R7 --- PRB

PRB is expressed as a percentage from 0 to 100. Empty values are
excluded from the average.

Actual data inspection shows a mismatch with the supplied dictionary: -
ALPHA: percentage points (e.g. values around 0--100). - BRAVO:
percentage points (e.g. values around 0--100). - CHARLIE: ratio
(e.g. values around 0--1), multiply by 100.

The data therefore indicates that the dictionary's BRAVO and CHARLIE
descriptions are swapped. Document this discovery in README. Do not
normalize based solely on the incorrect dictionary line.

## 4. Sleeping-cell detection boundaries

A sleeping cell is a suspicion, not a confirmed network fault.

Required characteristics: - The cell reports availability during the
interval. - Traffic is zero or abnormally low for a sustained period. -
The period occurs when the cell would normally carry traffic. -
Historical same-cell behavior and/or peer-cell behavior supports the
suspicion.

Implementation guidance: - Compare day 2 against day 1 at equivalent
local time. - Use site/cluster peers as supporting evidence. - Exclude
decommissioned cells. - Treat missing intervals separately from
zero-traffic intervals. - Avoid a single universal threshold if the data
supports a better per-cell baseline. - Explain each candidate with
evidence and the rule/threshold that caused it. - Do not hardcode the
planted candidates.

The exact heuristic and thresholds must be written in README and tested
against the dataset.

## 5. Timezone rules

-   KPI `ts` values are UTC.
-   Maintenance `start_ist` and `end_ist` values are India Standard Time
    (UTC+05:30).
-   Parse into timezone-aware timestamps.
-   Convert to a common timezone before comparing or merging.
-   Display times in the UI with an explicit timezone label.

## 6. Parallelism and streaming rules

-   KPI ingestion must be incremental and bounded-memory.
-   Use more than one worker in the actual pipeline.
-   Assign all records for a cell to the same logical worker/partition,
    or explicitly transfer the per-cell previous-counter state.
-   Do not assume four workers are faster; benchmark one and four
    workers.
-   Benchmark the same work, dataset, chunk size, and machine.
-   Report elapsed time, rows/second, worker count, and environment.
-   Keep worker functions deterministic and avoid shared mutable global
    state.
-   Avoid sending huge DataFrames repeatedly between processes;
    partition compact batches or use disk-backed staging if practical.

## 7. Error handling and observability

-   Validate required columns before processing.
-   Fail clearly if a required input file is missing.
-   Report malformed timestamps and invalid numeric values.
-   Record counts for input rows, valid rows, duplicate rows, rejected
    rows, and finalized rows.
-   Log worker failures with enough context to reproduce the issue.
-   Do not silently convert invalid values to zero.
-   Keep the UI usable when optional chart data is empty.
-   Show a clear error message rather than a Python traceback to end
    users; retain technical details in logs.

## 8. AI coding-agent instructions

The coding assistant must: 1. Read `PRD.md`, `Architecture.md`,
`Rules.md`, `Phases.md`, `Design.md`, and `Memory.md` before changing
the project. 2. Implement one phase at a time. 3. Avoid changing a rule
without updating `Rules.md` and tests. 4. Never invent dataset values,
geographic coordinates, or benchmark results. 5. Never hardcode
challenge answers. 6. Run relevant tests after each change. 7. Update
`Memory.md` after completing a phase or making an important
architectural decision. 8. Keep README instructions aligned with the
actual code. 9. Prefer small, reviewable changes. 10. Explain any
trade-off that affects correctness or marks.

## 9. Definition of done

A feature is done only when: - Its code exists. - Its behavior is tested
or manually verified. - Errors are handled. - Its README / Memory
documentation is updated when relevant. - The feature works from the
documented run command.
