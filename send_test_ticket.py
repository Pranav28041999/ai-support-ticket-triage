"""Send a test ticket to the running n8n workflow and print what comes back.

Usage:
    python send_test_ticket.py "I was charged twice for order 1234 and nobody answers my emails!"
    python send_test_ticket.py --url http://localhost:5678/webhook-test/triage "..."   # n8n test mode
"""

import argparse
import json

import requests

DEFAULT_URL = "http://localhost:5678/webhook/triage"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("text", nargs="?", default="Hi, I ordered a jacket 10 days ago and it still hasn't arrived. Where is it?")
    parser.add_argument("--email", default="customer@example.com")
    parser.add_argument("--url", default=DEFAULT_URL)
    args = parser.parse_args()

    resp = requests.post(args.url, json={"text": args.text, "email": args.email}, timeout=300)
    print("HTTP", resp.status_code)
    try:
        print(json.dumps(resp.json(), indent=2))
    except ValueError:
        print(resp.text)


if __name__ == "__main__":
    main()
