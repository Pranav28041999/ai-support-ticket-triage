"""Download the Bitext customer-support dataset and save a balanced sample.

Usage:
    python prepare_data.py                    # 20 tickets per category (default)
    python prepare_data.py --per-category 40  # bigger sample
"""

import argparse
import json
from pathlib import Path

import pandas as pd

DATASET = "bitext/Bitext-customer-support-llm-chatbot-training-dataset"
DATA_DIR = Path(__file__).parent / "data"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--per-category", type=int, default=20, help="tickets to sample per category")
    parser.add_argument("--seed", type=int, default=42, help="random seed, so the sample is reproducible")
    args = parser.parse_args()

    from datasets import load_dataset  # imported here so the other scripts don't need it

    print(f"Downloading {DATASET} ...")
    df = load_dataset(DATASET, split="train").to_pandas()
    print(f"Loaded {len(df):,} labelled customer messages.")

    df = df.rename(columns={"instruction": "text"})[["text", "category", "intent"]].dropna()
    df["category"] = df["category"].str.strip().str.upper()

    sample = (
        df.groupby("category")
        .sample(n=args.per_category, random_state=args.seed)
        .sample(frac=1, random_state=args.seed)  # shuffle so categories are mixed
        .reset_index(drop=True)
    )
    sample.insert(0, "ticket_id", [f"T{i:04d}" for i in range(1, len(sample) + 1)])

    categories = sorted(sample["category"].unique().tolist())

    DATA_DIR.mkdir(exist_ok=True)
    sample.to_csv(DATA_DIR / "sample_tickets.csv", index=False)
    (DATA_DIR / "categories.json").write_text(json.dumps(categories, indent=2))

    print(f"Saved {len(sample)} tickets across {len(categories)} categories to data/sample_tickets.csv")
    print("Categories:", ", ".join(categories))


if __name__ == "__main__":
    main()
