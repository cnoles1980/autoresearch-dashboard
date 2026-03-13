from __future__ import annotations

import csv
import json
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

DASHBOARD_ROOT = Path(__file__).resolve().parent
DEFAULT_ROOT = Path(__file__).resolve().parent


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Serve the local autoresearch dashboard.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=DEFAULT_ROOT,
        help="Path to the repo that contains autoresearch_lane/ and runs/autoresearch-proxy/.",
    )
    parser.add_argument("--host", type=str, default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    return parser


def relpath(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return path.name


def load_json(path: Path) -> dict | list | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_tsv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        return list(reader)


def enrich_status(status: dict, repo_root: Path, runs_root: Path) -> dict:
    enriched = dict(status)
    if status.get("active_log_path"):
        enriched["active_log_path"] = relpath(Path(status["active_log_path"]), repo_root)
    if enriched.get("incumbent") and enriched["incumbent"].get("summary_path"):
        enriched["incumbent"] = dict(enriched["incumbent"])
        enriched["incumbent"]["summary_path"] = relpath(Path(enriched["incumbent"]["summary_path"]), repo_root)
    batch_runs = []
    for run in status.get("batch_runs", []):
        enriched_run = dict(run)
        if enriched_run.get("log_path"):
            enriched_run["log_path"] = relpath(Path(enriched_run["log_path"]), repo_root)
        summary_path = runs_root / enriched_run["run_name"] / "summary.json"
        summary = load_json(summary_path)
        if isinstance(summary, dict):
            enriched_run["summary"] = {
                "best_val_loss": summary.get("best_val_loss"),
                "anchor_val_loss": (summary.get("anchor_losses") or {}).get("val"),
                "selection_gap": summary.get("selection_gap"),
                "degenerate_repetition": (summary.get("last_benchmark_summary") or {}).get("degenerate_repetition"),
                "empty_or_near_empty": (summary.get("last_benchmark_summary") or {}).get("empty_or_near_empty"),
                "role_leaks": (summary.get("last_benchmark_summary") or {}).get("role_leaks"),
                "stop_violations": (summary.get("last_benchmark_summary") or {}).get("stop_violations"),
            }
        batch_runs.append(enriched_run)
    enriched["batch_runs"] = batch_runs
    return enriched


def build_payload(repo_root: Path) -> dict:
    lane_root = repo_root / "autoresearch_lane"
    runs_root = repo_root / "runs" / "autoresearch-proxy"
    status = load_json(lane_root / "status.json")
    incumbent = load_json(lane_root / "incumbent.json")
    history = load_tsv(lane_root / "loop_history.tsv")
    results = load_tsv(lane_root / "results.tsv")

    if status is None:
        status = {
            "mode": "unknown",
            "batch_name": "none",
            "state": "idle",
            "completed_runs": 0,
            "total_runs": 0,
            "accepted_runs": 0,
            "rejected_runs": 0,
            "failed_runs": 0,
            "batch_runs": [],
        }

    status = enrich_status(status, repo_root, runs_root)
    if isinstance(incumbent, dict) and incumbent.get("summary_path"):
        incumbent = dict(incumbent)
        incumbent["summary_path"] = relpath(Path(incumbent["summary_path"]), repo_root)

    return {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "repo_root_name": repo_root.name,
        "status": status,
        "incumbent": incumbent,
        "loop_history": history,
        "results": results,
    }


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, repo_root: Path, **kwargs):
        self.repo_root = repo_root
        super().__init__(*args, directory=str(DASHBOARD_ROOT), **kwargs)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/data":
            payload = build_payload(self.repo_root)
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/":
            self.path = "/index.html"
        return super().do_GET()


def main() -> None:
    args = build_arg_parser().parse_args()
    handler = lambda *handler_args, **handler_kwargs: DashboardHandler(
        *handler_args,
        repo_root=args.repo_root,
        **handler_kwargs,
    )
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Autoresearch dashboard running at http://{args.host}:{args.port}")
    print(f"Reading data from: {args.repo_root}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
