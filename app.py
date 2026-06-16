import streamlit as st
import pdfplumber
import json
from google import genai

client = genai.Client(api_key=st.secrets["GEMINI_KEY"])

st.title("Caveat")
st.write("Upload an insurance policy. We'll flag the clauses you'd regret missing.")


def analyze_policy(policy_text):
    """Calls Gemini once to analyze the policy. Returns list of findings."""
    prompt = f"""You are an insurance policy analyst. The reader is a regular person, not a lawyer.
Find the clauses an ordinary buyer would most regret not noticing.

Analyze ONLY what is written in the policy text below. Never invent or assume clauses
that are not explicitly present. For each finding you MUST quote the exact text from the
policy. If you cannot quote supporting text, do not include the finding.

Do NOT list the same clause more than once. Each finding must be distinct. Return at most
12 findings total, prioritising the most important ones.

Return ONLY valid JSON, no preamble, no markdown fences, in exactly this shape:
{{
  "findings": [
    {{
      "category": "EXCLUSION | SUB_LIMIT | WAITING_PERIOD | DEADLINE | AUTO_RENEWAL | OTHER_TRAP",
      "plain_english": "one sentence a 15-year-old understands",
      "exact_quote": "the literal text from the policy",
      "why_it_matters": "one sentence on the real-world consequence",
      "severity": "high | medium | low"
    }}
  ]
}}

POLICY TEXT:
\"\"\"
{policy_text}
\"\"\""""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={"max_output_tokens": 16000, "temperature": 0.2}
    )

    raw = response.text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    data = json.loads(raw)
    findings = data["findings"]

    # remove duplicates
    seen = set()
    unique = []
    for f in findings:
        key = (f.get("exact_quote", ""), f.get("plain_english", ""))
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique


uploaded = st.file_uploader("Choose a policy PDF", type="pdf")

if uploaded:
    # read the PDF text (cheap, no API call)
    with st.spinner("Reading the policy..."):
        with pdfplumber.open(uploaded) as pdf:
            policy_text = ""
            for page in pdf.pages:
                policy_text += page.extract_text() or ""

    # store text so the Q&A section can use it
    st.session_state["policy_text"] = policy_text

    # only analyze if we haven't already analyzed THIS file
    if st.session_state.get("analyzed_file") != uploaded.name:
        with st.spinner("Analyzing for hidden clauses..."):
            try:
                findings = analyze_policy(policy_text)
                st.session_state["findings"] = findings
                st.session_state["analyzed_file"] = uploaded.name
            except json.JSONDecodeError:
                st.error("Couldn't read the analysis result. Please try again.")
                st.stop()
            except Exception:
                st.error("The analysis model is busy right now (high demand). Please wait a moment and try again.")
                st.stop()

    # re-analyze button
    if st.button("🔄 Re-analyze"):
        with st.spinner("Re-analyzing..."):
            try:
                findings = analyze_policy(st.session_state["policy_text"])
                st.session_state["findings"] = findings
            except Exception:
                st.error("The model is busy right now. Please wait a moment and try again.")
                st.stop()

    findings = st.session_state.get("findings", [])

    # sort high severity first
    order = {"high": 0, "medium": 1, "low": 2}
    findings = sorted(findings, key=lambda f: order.get(f["severity"], 3))

    high = sum(1 for f in findings if f["severity"] == "high")
    medium = sum(1 for f in findings if f["severity"] == "medium")
    low = sum(1 for f in findings if f["severity"] == "low")

    st.subheader(f"Found {len(findings)} clauses worth knowing")

    col1, col2, col3 = st.columns(3)
    col1.metric("🔴 High", high)
    col2.metric("🟠 Medium", medium)
    col3.metric("🟡 Low", low)

    colors = {"high": "🔴", "medium": "🟠", "low": "🟡"}

    for f in findings:
        with st.expander(f"{colors.get(f['severity'], '⚪')} {f['plain_english']}"):
            st.write(f"**Category:** {f['category']}")
            st.write(f"**Why it matters:** {f['why_it_matters']}")
            st.write(f"**Exact policy text:**")
            st.info(f['exact_quote'])

    # --- Q&A section ---
    st.divider()
    st.subheader("Ask about this policy")
    st.write("Confused by something? Ask a question and get a plain-English answer.")

    question = st.text_input("Your question", placeholder="e.g. Am I covered for dental treatment?")

    if question:
        qa_prompt = f"""You are helping a regular person understand their insurance policy.
Answer their question using ONLY the policy text provided below.

Rules:
- If the policy clearly addresses the question, answer in plain English a 15-year-old
  could understand, and quote the relevant part of the policy.
- If the policy does NOT address the question, say clearly: "The policy doesn't seem to
  cover this specific point." Do NOT guess or make up an answer.
- Keep it short: 2-4 sentences.

POLICY TEXT:
\"\"\"
{st.session_state['policy_text']}
\"\"\"

QUESTION: {question}"""

        with st.spinner("Reading the policy for your answer..."):
            try:
                qa_response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=qa_prompt,
                    config={"max_output_tokens": 1000, "temperature": 0.2}
                )
                st.info(qa_response.text)
            except Exception:
                st.error("The model is busy right now. Please wait a moment and try again.")