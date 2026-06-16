# Caveat

Caveat reads an insurance policy and flags the clauses an ordinary person would most regret not noticing — hidden exclusions, sub-limits, waiting periods, and claim deadlines — in plain English, with the exact policy text quoted for every finding.

## Why

Insurance policies are long, dense, and written for lawyers. Most people never read the fine print, then discover too late that a treatment isn't covered or a claim deadline was missed. Caveat surfaces the traps before they cost you.

## What it does

- **Upload a policy PDF** and get a ranked list of the clauses that matter most, sorted by severity.
- **Every finding is grounded** — it quotes the exact text from the policy, so nothing is invented or guessed.
- **Plain-English explanations** of what each clause means and why it matters.
- **Ask questions** about the policy in natural language ("Am I covered for dental?") and get answers based only on the document.

## How it works

1. The PDF text is extracted with pdfplumber.
2. The text is analyzed by Google's Gemini model, prompted to return structured findings and quote supporting text for each.
3. Results are displayed as a severity-ranked, expandable report in a Streamlit web app.

## Tech stack

- Python
- Streamlit — web interface
- pdfplumber — PDF text extraction
- Google Gemini API — clause analysis and Q&A

## Running locally

1. Install dependencies: `pip install -r requirements.txt`
2. Add your Gemini API key to `.streamlit/secrets.toml` as `GEMINI_KEY = "your-key-here"`
3. Run: `streamlit run app.py`

## Note

Caveat is an informational tool, not legal or financial advice. Always consult the full policy document and a qualified professional for decisions about coverage.