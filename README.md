# Autoresearch Dashboard

A small local dashboard for monitoring an `autoresearch` loop from your own machine.

This project is intentionally simple:

- no framework build step
- no database
- no cloud dependency
- one Python server
- one static HTML dashboard

It reads from a local repo that contains:

- `autoresearch_lane/status.json`
- `autoresearch_lane/loop_history.tsv`
- `autoresearch_lane/results.tsv`
- `runs/autoresearch-proxy/...`

In other words, it is designed to point at a user's own autoresearch project, not a hosted dashboard owned by someone else.

## License

MIT. See `LICENSE`.

## Requirements

- Python 3.12+

The server uses only the Python standard library.

## Run It

Point the dashboard at your own local autoresearch repo:

```powershell
powershell -ExecutionPolicy Bypass -File .\start_dashboard.ps1 -RepoRoot C:\path\to\your\autoresearch\repo
```

Then open:

```text
http://127.0.0.1:8765
```

## Background Mode

```powershell
powershell -ExecutionPolicy Bypass -File .\start_dashboard.ps1 -RepoRoot C:\path\to\your\autoresearch\repo -Background
```

## What It Shows

- current loop status
- incumbent recipe
- trial proxy vs incumbent proxy over time
- accepted and rejected mutations
- recent trials
- top historical results
- all-time experiment count

## Notes

- This is prototype-grade monitoring software.
- It is meant for local research workflows first.
- If you publish it on the public internet, you should review the exposed fields and add proper auth or access controls.
