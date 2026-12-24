"""Triage one customer-support ticket with a local LLM (via Ollama) or a keyword baseline.

Usage:
    python triage.py "My package still hasn't arrived and I was charged twice!"
    python triage.py --backend keyword "How do I reset my password?"

Environment variables (optional):
    OLLAMA_URL    default http://127.0.0.1:11434
    OLLAMA_MODEL  default llama3.2:3b
"""

import argparse
import json
import os
import re
from pathlib import Path

import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
URGENCY_LEVELS = ("low", "medium", "high")

# Used when data/categories.json does not exist yet (these are the Bitext dataset categories).
DEFAULT_CATEGORIES = [
    "ACCOUNT", "CANCEL", "CONTACT", "DELIVERY", "FEEDBACK", "INVOICE",
    "ORDER", "PAYMENT", "REFUND", "SHIPPING", "SUBSCRIPTION",
]

SYSTEM_PROMPT = """You are a customer-support triage assistant for an online shop.
For each customer message, return ONLY a JSON object with these keys:
  "category":    exactly one of: {categories}
  "urgency":     "low", "medium" or "high"
  "summary":     one short sentence describing the request
  "draft_reply": a polite 2-4 sentence reply the support agent can send

Category guide:
  ACCOUNT = creating, editing, deleting or recovering an account, passwords
  CANCEL = cancellation fees
  CONTACT = wanting to reach customer service or a human agent
  DELIVERY = delivery options and delivery periods
  FEEDBACK = complaints or reviews about the service
  INVOICE = getting or checking an invoice
  ORDER = placing, changing, cancelling or tracking an order
  PAYMENT = payment methods and payment problems
  REFUND = refund policy, getting a refund, tracking a refund
  SHIPPING = changing or setting up the shipping address
  SUBSCRIPTION = newsletter subscription

Urgency guide:
  high   = money taken wrongly, account locked or hacked, very angry customer, legal threats
  medium = a problem with an order, delivery, payment or refund
  low    = general questions, information requests, feedback

Rules for draft_reply: do not invent order numbers, prices, dates or policies.
If details are missing, ask the customer for them."""

# Very simple rule-based baseline, to show how much the LLM adds.
KEYWORDS = {
    "ACCOUNT": ["account", "password", "sign up", "signup", "register", "profile", "log in", "login", "user"],
    "CANCEL": ["cancellation fee", "cancellation charge", "early termination", "penalty"],
    "CONTACT": ["customer service", "human", "agent", "talk to", "speak to", "phone number", "contact"],
    "DELIVERY": ["delivery option", "delivery period", "how long", "when will", "delivery"],
    "FEEDBACK": ["complaint", "review", "feedback", "unhappy", "disappointed", "claim"],
    "INVOICE": ["invoice", "bill"],
    "ORDER": ["order", "purchase", "buy", "item", "track"],
    "PAYMENT": ["payment", "pay", "card", "paypal", "charged"],
    "REFUND": ["refund", "money back", "reimburse"],
    "SHIPPING": ["shipping address", "address"],
    "SUBSCRIPTION": ["newsletter", "subscribe", "subscription", "unsubscribe"],
}


def load_categories() -> list[str]:
    path = Path(__file__).parent / "data" / "categories.json"
    if path.exists():
        return json.loads(path.read_text())
    return DEFAULT_CATEGORIES


def normalise(raw: dict, categories: list[str]) -> dict:
    """Make the model output safe to use: valid category, valid urgency, string fields."""
    category = str(raw.get("category", "")).strip().upper()
    urgency = str(raw.get("urgency", "")).strip().lower()
    return {
        "category": category if category in categories else "UNKNOWN",
        "urgency": urgency if urgency in URGENCY_LEVELS else "medium",
        "summary": str(raw.get("summary", "")).strip(),
        "draft_reply": str(raw.get("draft_reply", "")).strip(),
    }


def triage_ollama(text: str, categories: list[str], model: str = OLLAMA_MODEL,
                  url: str = OLLAMA_URL, timeout: int = 180) -> dict:
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.format(categories=", ".join(categories))},
            {"role": "user", "content": text},
        ],
    }
    resp = requests.post(f"{url.rstrip('/')}/api/chat", json=payload, timeout=timeout)
    resp.raise_for_status()
    content = resp.json()["message"]["content"]
    return normalise(json.loads(content), categories)


def triage_keyword(text: str, categories: list[str]) -> dict:
    lowered = text.lower()
    best, best_hits = "UNKNOWN", 0
    for category, words in KEYWORDS.items():
        if category not in categories:
            continue
        hits = sum(1 for w in words if re.search(r"\b" + re.escape(w) + r"\b", lowered))
        if hits > best_hits:
            best, best_hits = category, hits
    urgent = any(w in lowered for w in ["charged twice", "hacked", "locked", "lawyer", "fraud", "furious"])
    return {"category": best, "urgency": "high" if urgent else "medium", "summary": "", "draft_reply": ""}


def triage(text: str, backend: str = "ollama", categories: list[str] | None = None, **kwargs) -> dict:
    categories = categories or load_categories()
    if backend == "keyword":
        return triage_keyword(text, categories)
    return triage_ollama(text, categories, **kwargs)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("text", help="the customer message to triage")
    parser.add_argument("--backend", choices=["ollama", "keyword"], default="ollama")
    parser.add_argument("--model", default=OLLAMA_MODEL)
    args = parser.parse_args()

    kwargs = {"model": args.model} if args.backend == "ollama" else {}
    print(json.dumps(triage(args.text, backend=args.backend, **kwargs), indent=2))


if __name__ == "__main__":
    main()
