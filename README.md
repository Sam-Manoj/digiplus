# Network IQ — Network Operations Monitor (NOM)

A Python 3.12 + Streamlit operations console backed by a bounded-memory, multi-worker CSV processing pipeline for 48-hour, 5-minute mobile-cell KPI data (`2026-12-07 00:00 UTC` to `2026-12-08 23:55 UTC`), including late collector backfill (`kpi_late.csv`).

## Setup & Run (Python 3.12)

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
reciept 
```bash
DGP1.eyJ2IjoxLCJyIjoiMjMyMTgzIiwibiI6IlNhbSBNYW5vaiIsInMiOjE3OTcyMjc1MjA3NDcsImEiOnsiYTEiOiIyNzIsMjc3IiwiYTIiOiI2NCwyOTIuODYiLCJhMyI6IjE1IiwiYTQiOiI0Mi4xMCIsImE1IjoiTUgyMzUxLTEsTUg1NjIzLTEsTUg1NjMzLTEsTUg1NjMzLTIsTUg4OTAwLTIiLCJhNiI6IjY0MjkyLjg2IiwiYTciOiIxMiJ9LCJ0Ijp7ImExIjpbMTAwMjc1ODgsMTAwMjc1ODhdLCJhMiI6WzEwMDQyNjg0LDEwMDQyNjg0XSwiYTMiOlsxMDA2ODc1OCwxMDEyMzIzN10sImE0IjpbMTAxMzA0NzAsMTAxMzA0NzBdLCJhNSI6WzEwMTM4NzQyLDEwMTM4NzQyXSwiYTYiOlsxMDE1MDkzMSwxMDE1MDkzMV0sImE3IjpbMTAxNTY1NzUsMTAxNTY1NzVdfSwiY3IiOjQ5MDgwNTUsImciOjEwMTYxMjkzfQ.1xbdzlg
