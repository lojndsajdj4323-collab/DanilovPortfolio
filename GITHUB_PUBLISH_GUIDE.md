# GitHub publish guide

The repository is prepared locally but is not published.

```bash
cd /path/to/AI_Automation_Portfolio
python3 scripts/security_scan.py
python3 scripts/validate_n8n_workflows.py
python3 -m unittest discover -v
python3 01_ai_sales_agent/tests/run_metrics.py
python3 02_corporate_rag_assistant/tests/run_metrics.py
```

Before publishing:

1. Review `SECURITY_REPORT.md` and `KNOWN_LIMITATIONS.md`.
2. Replace example values only in a local `.env` file. Never commit it.
3. Install dependencies from `requirements.txt` in a clean virtual environment.
4. Run the test commands and inspect `TEST_REPORT.md`.
5. Create the repository manually and add the remote.
6. Push only after a final human review of source snapshots, assets and license status.

No license is included because the owner has not selected one yet.
