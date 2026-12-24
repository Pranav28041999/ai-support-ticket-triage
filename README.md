# AI Support Ticket Triage (n8n + local LLM)

An automation that reads incoming customer-support messages and, in a few seconds, works out **what the customer wants**, **how urgent it is**, writes a **one-line summary** and drafts a **reply** for the support agent. Urgent or unclear tickets are flagged for a human.

It runs completely **locally and for free**: an **n8n** workflow calls an open-source LLM (**Llama 3.2 3B** via **Ollama**), and a Python evaluation measures it on **220 labelled real-world support messages** against a keyword-rules baseline.

**Results at a glance:** 78.6% category accuracy across 11 categories with every ticket classified (the keyword baseline left 26% unclassified). About 5 seconds per ticket on a laptop CPU: roughly 18 minutes for 220 tickets that would take about 5.5 hours to triage by hand.

![n8n execution: all four steps succeeded](docs/n8n_execution.jpg)

## How it works

```mermaid
flowchart LR
    A[Customer message<br/>POST /webhook/triage] --> B[n8n: Incoming ticket]
    B --> C[n8n: Classify with LLM<br/>Ollama · Llama 3.2 3B]
    C --> D[n8n: Parse and route<br/>validate category and urgency,<br/>flag tickets for a human]
    D --> E[JSON result:<br/>category · urgency · summary · draft reply]
```

| Step | What happens |
| --- | --- |
| 1. Webhook | n8n receives a ticket (`text`, `email`) over HTTP. |
| 2. LLM | A prompt asks the model for JSON: `category` (11 classes), `urgency` (low / medium / high), `summary`, `draft_reply`. Temperature 0 for consistent answers; the model must not invent order numbers, prices or policies. |
| 3. Validation | A Code node checks the output. Unknown categories become `UNKNOWN`, invalid urgency becomes `medium`, and high-urgency or unclear tickets get `needs_human: true`. |
| 4. Response | The result is returned to the caller. In production this step would write to a helpdesk, Slack or Google Sheets. |

## Results

Evaluated on a balanced sample of **220 tickets** (20 per category) from the [Bitext customer-support dataset](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset), run locally on a Windows laptop (CPU only).

| Approach | Accuracy | Macro F1 | Tickets left unclassified | Time per ticket |
| --- | --- | --- | --- | --- |
| Keyword rules (baseline) | 69.1% | 0.78 | 57 of 220 (26%) | instant |
| **Llama 3.2 3B via Ollama** | **78.6%** | **0.79** | **0** | 4.9 s |

- **Time saved:** triaging 220 tickets by hand would take about 5.5 hours (assuming 1.5 minutes per ticket). The workflow did it in about 18 minutes, unattended.
- **Strongest categories:** Payment (F1 0.95), Subscription (0.97), Refund (0.87), Account and Invoice (0.86).
- **Main confusions:** *Shipping* (changing an address) vs. *Delivery* (delivery times), 8 cases. Some *Account* and *Feedback* messages were classed as *Contact* (wanting a human). These are genuinely close categories, and better category descriptions in the prompt are the next thing to try.
- **Urgency:** 8 tickets were flagged high urgency, all of them claims against the company or angry messages, which matches the intended rules.

<img src="docs/confusion_matrix_llm.png" alt="Confusion matrix for the LLM" width="560">

Full reports: [`results/ollama/`](results/ollama) and [`results/keyword/`](results/keyword).

### Example outputs from the live n8n workflow

| Customer message | Category | Urgency | Needs human |
| --- | --- | --- | --- |
| "My account got locked and I can't log in. I need help urgently!" | ACCOUNT | high | yes |
| "I ordered a jacket 10 days ago and it still hasn't arrived. Where is it?" | ORDER | medium | no |
| "How do I unsubscribe from your newsletter?" | SUBSCRIPTION | low | no |

Draft reply for the locked account: *"I'm so sorry to hear that your account is locked. Can you please provide me with your email address associated with the account, so I can assist you in unlocking it?…"*

![The n8n workflow](docs/n8n_workflow.jpg)

## Project files

| File | Purpose |
| --- | --- |
| `prepare_data.py` | Downloads the dataset and saves a balanced sample to `data/` |
| `triage.py` | Triages one message with the LLM or keyword rules (also usable from the command line) |
| `evaluate.py` | Runs the whole sample and saves predictions, metrics and a confusion matrix to `results/` |
| `n8n_workflow.json` | The n8n workflow, ready to import |
| `send_test_ticket.py` | Sends a test ticket to the running n8n workflow |
| `1_install_tools.bat` … `4_send_test_ticket.bat` | Double-click setup and run scripts for Windows |
| `SETUP.md` | Step-by-step setup and run guide |

## Quick start

```bash
pip install -r requirements.txt
ollama pull llama3.2:3b
python prepare_data.py
python evaluate.py --limit 10      # quick check
python evaluate.py --resume        # full run
python evaluate.py --backend keyword
```

Then start n8n (Node.js 22 or 24), import `n8n_workflow.json`, activate it, and run `python send_test_ticket.py`. Full Windows instructions are in [SETUP.md](SETUP.md).

## What I learned

- **Validate LLM output.** Even with JSON mode, a model can return an unexpected category or urgency, so the Code node enforces allowed values and routes anything unclear to a human.
- **Measure against a baseline.** The keyword rules look precise when they fire, but they silently skip a quarter of tickets. The LLM's real gain is coverage.
- **Debugging local AI stacks:** n8n (Node.js) resolved `localhost` to IPv6 while Ollama listened on IPv4, which gave "connection refused". Using `127.0.0.1` fixed it. n8n also needed Node.js 22 rather than the newest Node release.

## Tech stack

n8n · Ollama · Llama 3.2 · Python · pandas · scikit-learn · Matplotlib · Hugging Face Datasets · Node.js

## Limitations and next steps

- The dataset uses short, clean messages; real tickets are longer and messier.
- Urgency has no ground-truth labels, so it is checked by hand, not scored.
- Next: improve the prompt for the confused category pairs, connect a real inbox (Gmail trigger in n8n), log results to Google Sheets, route high-urgency tickets to Slack, and compare larger models.

---

**Author:** Pranav Kumar Amarnath · MSc Artificial Intelligence, BSBI Berlin · [LinkedIn](https://www.linkedin.com/in/pranav-kumar2804)
