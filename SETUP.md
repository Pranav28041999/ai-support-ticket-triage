# Setup and run guide (Windows)

Time needed: about 1–2 hours, most of it waiting for downloads and the evaluation.
Computer: Windows 10/11 with at least 8 GB RAM and about 10 GB free disk space.

## The easy way: double-click the numbered files

Open the project folder in File Explorer and double-click these **in order**. Wait for each one to finish before starting the next.

| File | What it does | Your part |
| --- | --- | --- |
| `1_install_tools.bat` | Installs Python 3.12, Node.js and Ollama with `winget` (5–15 minutes) | Click **Yes** on each "Do you want to allow this app to make changes?" prompt |
| `2_run_project.bat` | Starts Ollama, downloads the AI model (about 2 GB), sets up Python, downloads the dataset, tests one ticket, then runs the full evaluation (15–45 minutes) | Leave it running. If it stops, double-click it again and it carries on where it left off. Everything is logged to `run_log.txt`. |
| `3_start_n8n.bat` | Downloads and starts n8n (5–10 minutes the first time) | Keep the window open, then do the n8n steps below |
| `4_send_test_ticket.bat` | Sends 3 test tickets to your n8n workflow and saves the answers to `n8n_test_output.txt` | Nothing; run it after the workflow is active |

If Windows shows **"Windows protected your PC"**, click **More info**, then **Run anyway**. These are plain text scripts; you can right-click any of them and choose **Edit** to read exactly what they do.

### n8n steps (after `3_start_n8n.bat` says the editor is accessible)

1. Open **http://localhost:5678** in your browser.
2. Create the owner account the first time. It's stored only on your computer, so use any email and a password of your choice.
3. Import the workflow: click **Create workflow** (or **+**), open the **⋯** menu at the top right, choose **Import from File**, and select `n8n_workflow.json` from this folder.
4. Click **Save**, then switch the workflow on with the **Inactive / Active** toggle at the top. In newer versions of n8n the button is called **Publish**.
5. Double-click `4_send_test_ticket.bat`.
6. In n8n, open **Executions** in the left menu and click the latest run to see each step's input and output.
7. Take two screenshots: the workflow canvas, and one successful execution.

## Send these to Claude

- `results\ollama\metrics.json`, `results\keyword\metrics.json` and `results\ollama\confusion_matrix.png`. If you shared this folder with Claude, it can read them itself.
- `n8n_test_output.txt`
- the two n8n screenshots

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `winget was not found` | Install **App Installer** from the Microsoft Store, then run `1_install_tools.bat` again. |
| Step 2 says Python or Ollama wasn't found | Restart the computer once (this refreshes the PATH), then run `2_run_project.bat` again. |
| Ollama doesn't start | Open **Ollama** from the Start menu, then run `2_run_project.bat` again. |
| The evaluation is very slow | It continues where it stopped, so you can close it and run it again later. Or use the smaller model: open a terminal in this folder and run `.venv\Scripts\python evaluate.py --model llama3.2:1b --resume` after `ollama pull llama3.2:1b`. |
| The n8n node "Classify with LLM" fails | Make sure Ollama is running (llama icon in the taskbar). |
| `4_send_test_ticket.bat` shows 404 | The workflow isn't active. Switch it to **Active** (or **Publish**) in n8n. |
| Anything else | Send Claude `run_log.txt` or a screenshot of the error. |

## Manual commands (optional, for understanding)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull llama3.2:3b
python prepare_data.py
python triage.py "I was charged twice and want my money back!"
python evaluate.py --limit 10
python evaluate.py --resume
python evaluate.py --backend keyword
npx n8n
python send_test_ticket.py "My account got locked and I need help urgently!"
```
