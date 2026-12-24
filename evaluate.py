"""Run the triage model over the labelled sample and measure how well it does.

Usage:
    python evaluate.py --limit 10                  # quick test on 10 tickets
    python evaluate.py                             # full sample with the LLM
    python evaluate.py --backend keyword           # rule-based baseline, for comparison
    python evaluate.py --resume                    # continue a run that was interrupted

Outputs (in results/<backend>/):
    predictions.csv, metrics.json, classification_report.txt, confusion_matrix.png
"""

import argparse
import json
import statistics
import time
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from triage import OLLAMA_MODEL, load_categories, triage

ROOT = Path(__file__).parent


def run_predictions(tickets: pd.DataFrame, backend: str, model: str, out_path: Path, resume: bool) -> pd.DataFrame:
    done = pd.read_csv(out_path) if (resume and out_path.exists()) else pd.DataFrame()
    done_ids = set(done["ticket_id"]) if not done.empty else set()
    todo = tickets[~tickets["ticket_id"].isin(done_ids)]
    if done_ids:
        print(f"Resuming: {len(done_ids)} already done, {len(todo)} to go.")
    elif out_path.exists():
        out_path.unlink()

    categories = load_categories()
    kwargs = {"model": model} if backend == "ollama" else {}

    for n, row in enumerate(todo.itertuples(index=False), start=1):
        start = time.perf_counter()
        try:
            result = triage(row.text, backend=backend, categories=categories, **kwargs)
            error = ""
        except Exception as exc:  # keep going if one ticket fails
            result = {"category": "ERROR", "urgency": "", "summary": "", "draft_reply": ""}
            error = f"{type(exc).__name__}: {exc}"[:300]
        seconds = time.perf_counter() - start

        record = {
            "ticket_id": row.ticket_id,
            "text": row.text,
            "true_category": row.category,
            "predicted_category": result["category"],
            "urgency": result["urgency"],
            "summary": result["summary"],
            "draft_reply": result["draft_reply"],
            "seconds": round(seconds, 3),
            "error": error,
        }
        # Append one row at a time, so an interrupted run loses nothing.
        pd.DataFrame([record]).to_csv(out_path, mode="a", header=not out_path.exists(), index=False)

        mark = "OK " if record["predicted_category"] == row.category else "-- "
        print(f"[{len(done_ids) + n}/{len(tickets)}] {mark}{row.category:<13} -> {record['predicted_category']:<13} {seconds:5.1f}s")
        if error and n <= 3:
            print("    error:", error)

    return pd.read_csv(out_path)


def save_confusion_matrix(y_true, y_pred, labels, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cm = confusion_matrix(y_true, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(9, 8))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    for i in range(len(labels)):
        for j in range(len(labels)):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=9)
    ax.set_xlabel("Predicted category")
    ax.set_ylabel("True category")
    ax.set_title("Ticket category: confusion matrix")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--backend", choices=["ollama", "keyword"], default="ollama")
    parser.add_argument("--model", default=OLLAMA_MODEL, help="Ollama model name")
    parser.add_argument("--limit", type=int, default=None, help="only use the first N tickets")
    parser.add_argument("--resume", action="store_true", help="continue an interrupted run")
    parser.add_argument("--manual-minutes", type=float, default=1.5,
                        help="assumed minutes a person needs to triage one ticket by hand")
    args = parser.parse_args()

    data_path = ROOT / "data" / "sample_tickets.csv"
    if not data_path.exists():
        raise SystemExit("data/sample_tickets.csv not found. Run:  python prepare_data.py")
    tickets = pd.read_csv(data_path)
    if args.limit:
        tickets = tickets.head(args.limit)

    out_dir = ROOT / "results" / args.backend
    out_dir.mkdir(parents=True, exist_ok=True)
    preds = run_predictions(tickets, args.backend, args.model, out_dir / "predictions.csv", args.resume)
    preds = preds[preds["ticket_id"].isin(tickets["ticket_id"])]

    labels = sorted(tickets["category"].unique().tolist())
    y_true, y_pred = preds["true_category"], preds["predicted_category"]
    seconds = preds["seconds"].tolist()
    n = len(preds)

    metrics = {
        "backend": args.backend,
        "model": args.model if args.backend == "ollama" else "keyword rules",
        "tickets": n,
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "macro_f1": round(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0), 4),
        "errors": int((preds["predicted_category"] == "ERROR").sum()),
        "unknown_category": int((preds["predicted_category"] == "UNKNOWN").sum()),
        "seconds_per_ticket_mean": round(statistics.mean(seconds), 2),
        "seconds_per_ticket_median": round(statistics.median(seconds), 2),
        "seconds_per_ticket_p95": round(sorted(seconds)[max(0, int(0.95 * n) - 1)], 2),
        "assumed_manual_minutes_per_ticket": args.manual_minutes,
        "manual_hours_for_sample": round(n * args.manual_minutes / 60, 2),
        "automated_hours_for_sample": round(sum(seconds) / 3600, 2),
        "urgency_counts": preds["urgency"].value_counts().to_dict(),
    }

    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    report = classification_report(y_true, y_pred, labels=labels, zero_division=0, digits=3)
    (out_dir / "classification_report.txt").write_text(report)
    save_confusion_matrix(y_true, y_pred, labels, out_dir / "confusion_matrix.png")

    print("\n" + report)
    print("=" * 60)
    for key in ["model", "tickets", "accuracy", "macro_f1", "errors", "unknown_category",
                "seconds_per_ticket_mean", "manual_hours_for_sample", "automated_hours_for_sample"]:
        print(f"{key:<28} {metrics[key]}")
    print(f"\nSaved results to {out_dir.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
