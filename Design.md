# Design System

## Network Operations Monitor

**Visual direction:** Dark, technical, high-contrast Network Operations
Center (NOC).\
**Primary user:** Network operations engineer reviewing incidents and
cell health.\
**Design principle:** Dense operational information should remain
readable, explainable, and calm.

------------------------------------------------------------------------

## 1. Theme and colors

Use a dark interface with restrained cyan accents. Status colors must be
consistent across cards, tables, charts, and the cell grid.

  Token              Hex         Usage
  ------------------ ----------- -------------------------------------------
  Background         `#0E151D`   Main page background
  Surface            `#151F2A`   Cards and panels
  Surface elevated   `#1B2936`   Hover and selected surfaces
  Border             `#293847`   Dividers and card borders
  Text primary       `#EAF2F8`   Headings and key values
  Text secondary     `#9FB1C3`   Explanatory labels
  Accent cyan        `#35C6E8`   Links, selected controls, data highlights
  Healthy green      `#35C98A`   Available / healthy
  Down red           `#F06B70`   Confirmed down interval
  Warning amber      `#F4B860`   Suspicious / needs investigation
  Planned blue       `#6CA9F5`   Planned maintenance
  Missing grey       `#778493`   Missing observation / unknown

Do not use red for missing data. Missing is not the same as down.

## 2. Typography

-   Primary font: `Inter`, with system sans-serif fallback.
-   Monospaced font: `JetBrains Mono` or system monospace for IDs,
    timestamps, counters, and code-like values.
-   Page title: 24--30 px, semibold.
-   Section title: 17--20 px, semibold.
-   KPI value: 26--34 px, bold.
-   Body: 14--16 px.
-   Supporting label: 12--13 px.
-   Table content: 13--14 px.

Use tabular numerals for metrics and timestamps so values align
visually.

## 3. Layout

### Navigation

Use a compact sidebar or top navigation with: - Overview - Incidents -
Cell activity - Sleeping cells - Pipeline performance

Display the application name and current data-window range.

### Overview page

1.  Header with dataset time range and last processing status.
2.  KPI row: traffic, clean readings, incidents, sleeping candidates.
3.  Traffic-over-time chart.
4.  Incident summary and latest incidents.
5.  Cell status distribution.

### Incidents page

-   Filter by planned/unplanned, cluster, site, and date/time.
-   Table columns: site, cell(s), start, end, duration, classification,
    evidence.
-   Selecting an incident reveals the contributing cell-level intervals
    and matching maintenance ticket, if any.

### Cell activity page

-   Render all 480 cells as a schematic grid grouped by cluster or site.
-   Add a time slider or interval selector.
-   Use consistent status colors.
-   Provide a legend.
-   Clearly label this as a schematic cell view, not a geographic map,
    because coordinates are not supplied.

### Sleeping cells page

-   Candidate table with cell ID, site, cluster, availability,
    zero-traffic duration, historical comparison, peer comparison, and
    reason.
-   Candidate detail view with a time-series chart.
-   Use wording such as "Suspicious" or "Candidate"; never "Confirmed
    failure" based only on the heuristic.

### Pipeline performance page

-   Rows read, clean rows, duplicates, invalid rows.
-   Worker count and chunk size.
-   Elapsed time and rows per second.
-   One-worker versus four-worker benchmark.
-   Display benchmark environment and run timestamp.

## 4. Component behavior

### KPI cards

-   Large value.
-   Short label.
-   Optional context such as comparison period.
-   Avoid unexplained trend arrows.

### Tables

-   Sticky headers where useful.
-   Sortable columns.
-   Compact but readable row height.
-   Distinguish missing values with an em dash and explanatory
    tooltip/text.

### Charts

-   Plotly charts with labeled axes and hover details.
-   Traffic chart in GB or MB with units in the axis label.
-   Time axes must show timezone.
-   Heatmap/cell grid must preserve the meaning of missing data.

### Status labels

-   Healthy: green.
-   Down: red.
-   Suspicious: amber.
-   Planned: blue.
-   Missing: grey.

Always include text labels or tooltips so color is not the only way to
understand status.

## 5. Responsive behavior

-   Desktop: sidebar plus multi-column KPI cards and charts.
-   Tablet: two-column cards and stacked charts.
-   Mobile: single-column layout, horizontally scrollable data tables,
    compact navigation.
-   Do not shrink operational table text to unreadable sizes.

## 6. Accessibility

-   Maintain strong text/background contrast.
-   Do not rely on color alone.
-   Use meaningful chart titles and axis labels.
-   Give controls explicit labels.
-   Ensure keyboard navigation for filters and selectors.
-   Keep status terminology consistent.

## 7. Streamlit implementation notes

-   Set `layout="wide"` in `st.set_page_config`.
-   Use Streamlit columns, tabs, containers, metrics, dataframes, and
    Plotly charts.
-   Keep custom CSS minimal and use it only for theme polish.
-   Cache expensive deterministic analysis with `st.cache_data` where
    safe.
-   Do not cache mutable worker state or hide processing failures behind
    stale cached results.
