#!/usr/bin/env python3
"""
AI Bid/RFP Document Summarizer & Evaluator
--------------------------------------------
Ingests bid/technical proposal PDFs, extracts text, sends each to Claude with
a QCBS-aligned evaluation prompt, and produces a structured Markdown
comparison report across all bidders.

Usage:
    export ANTHROPIC_API_KEY=sk-ant-...
    python evaluator.py --bids-dir sample_bids --out sample_output/evaluation_report.md

    # No API key yet? Run in demo mode with representative mocked model output:
    python evaluator.py --bids-dir sample_bids --out sample_output/evaluation_report.md --demo

Author: Damilola Oguntoyinbo
Data note: sample_bids/ contains 100% synthetic bid documents for demonstration.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import pdfplumber

EVAL_CRITERIA = [
    ("specific_experience", "Specific Experience Relevant to the Assignment", 20),
    ("methodology", "Proposed Methodology and Work Plan", 30),
    ("key_personnel", "Key Personnel Qualifications", 30),
    ("knowledge_transfer", "Approach to Knowledge Transfer", 10),
    ("national_participation", "Participation by Nationals / Local Content", 10),
]
MIN_QUALIFYING_SCORE = 75

SYSTEM_PROMPT = """You are a procurement evaluation assistant supporting a World Bank-financed
project's bid evaluation panel. You evaluate technical proposals against Quality- and
Cost-Based Selection (QCBS) criteria, exactly as issued in the RFP. Be strict, consistent,
and evidence-based: only credit what the proposal text actually demonstrates. Always respond
with valid JSON only, matching the requested schema, with no extra commentary."""


def build_user_prompt(vendor_hint: str, proposal_text: str) -> str:
    criteria_desc = "\n".join(f'- {key} (max {maxpts} pts): {label}' for key, label, maxpts in EVAL_CRITERIA)
    schema_keys = ", ".join(f'"{key}": <int 0-{maxpts}>' for key, _, maxpts in EVAL_CRITERIA)
    return f"""Evaluate the following technical proposal against these QCBS criteria:
{criteria_desc}

Minimum qualifying total technical score: {MIN_QUALIFYING_SCORE}/100

For each criterion, award a score strictly within its max points, based only on evidence in
the text below. Also extract the financial proposal amount if stated.

Respond with JSON only, in this exact shape:
{{
  "vendor_name": "<name as stated in the document, else \\"{vendor_hint}\\">",
  "scores": {{ {schema_keys} }},
  "justifications": {{ "<criterion_key>": "<1-2 sentence justification>", ... }},
  "financial_proposal_ngn": <number, or null if not found>,
  "key_risks_or_gaps": ["<short bullet>", ...]
}}

PROPOSAL TEXT:
\"\"\"
{proposal_text}
\"\"\"
"""


def extract_text(pdf_path: Path) -> str:
    text_parts = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            text_parts.append(t)
    return "\n".join(text_parts)


def call_claude(system_prompt: str, user_prompt: str) -> dict:
    """Real Claude API call. Requires ANTHROPIC_API_KEY in the environment."""
    import anthropic
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
    resp = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1024,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    raw = resp.content[0].text
    return json.loads(raw)


# ---------------------------------------------------------------------------
# Demo-mode mock responses (used when --demo is passed / no API key present).
# These mirror the same sample procurement scored in the QCBS Excel workbook
# project, so results are consistent with the technical-score narrative
# already used elsewhere in this portfolio.
# ---------------------------------------------------------------------------
MOCK_RESPONSES = {
    "Sahel_Solar_Systems_Ltd_Bid.pdf": {
        "vendor_name": "Sahel Solar Systems Ltd",
        "scores": {"specific_experience": 17, "methodology": 26, "key_personnel": 27,
                   "knowledge_transfer": 8, "national_participation": 9},
        "justifications": {
            "specific_experience": "11 prior installations incl. 2 World Bank contracts demonstrates strong, directly relevant experience.",
            "methodology": "Clear phased work plan with defined timeline and a 6-month maintenance warranty; lacks independent solar yield modeling.",
            "key_personnel": "COREN-registered engineer with 9 years' relevant experience plus certified technicians is a solid team.",
            "knowledge_transfer": "3-day training workshop is useful but shorter/less structured than best-practice proposals.",
            "national_participation": "85% local labor sourcing and local fabrication is strong local content.",
        },
        "financial_proposal_ngn": 58500000,
        "key_risks_or_gaps": ["No mention of spare-parts stocking plan", "Warranty shorter than top competitor"],
    },
    "AquaTech_Engineering_Nigeria_Bid.pdf": {
        "vendor_name": "AquaTech Engineering Nigeria",
        "scores": {"specific_experience": 15, "methodology": 22, "key_personnel": 24,
                   "knowledge_transfer": 7, "national_participation": 8},
        "justifications": {
            "specific_experience": "Limited public-sector/World Bank track record; mostly private-sector contracts.",
            "methodology": "Standard turnkey delivery is workable but lacks site-specific survey detail seen in stronger bids.",
            "key_personnel": "Adequate team size but only one named engineer with moderate experience.",
            "knowledge_transfer": "No structured training proposed, only an operating manual — weakest among bidders on this criterion.",
            "national_participation": "60% local labor sourcing, moderate local content.",
        },
        "financial_proposal_ngn": 52000000,
        "key_risks_or_gaps": ["Only 1-year warranty", "No structured knowledge transfer plan", "Thin public-sector track record"],
    },
    "Delta_Water_Power_Ltd_Bid.pdf": {
        "vendor_name": "Delta Water & Power Ltd",
        "scores": {"specific_experience": 18, "methodology": 27, "key_personnel": 28,
                   "knowledge_transfer": 9, "national_participation": 9},
        "justifications": {
            "specific_experience": "18 completed contracts incl. 4 World Bank-financed, two at comparable multi-state scale — strongest experience in the pool.",
            "methodology": "Independent hydrogeological survey, solar yield modeling, and a 3-year warranty with a local spares depot is the most rigorous approach submitted.",
            "key_personnel": "Senior COREN engineer (14 yrs), certified solar specialist, and a dedicated M&E officer is the strongest team submitted.",
            "knowledge_transfer": "5-day training-of-trainers plus multilingual materials is the most comprehensive knowledge transfer plan.",
            "national_participation": "90% local labor and a new local spare-parts depot with local hires is the strongest local-content commitment.",
        },
        "financial_proposal_ngn": 68000000,
        "key_risks_or_gaps": ["Highest-priced bid of the three", "Longer team mobilization implied by scope of survey work"],
    },
}


def evaluate_bid(pdf_path: Path, demo: bool) -> dict:
    text = extract_text(pdf_path)
    vendor_hint = pdf_path.stem.replace("_", " ")
    if demo or not os.environ.get("ANTHROPIC_API_KEY"):
        if pdf_path.name in MOCK_RESPONSES:
            result = dict(MOCK_RESPONSES[pdf_path.name])
        else:
            raise SystemExit(f"No mock response available for {pdf_path.name}. Add one or supply an API key.")
    else:
        prompt = build_user_prompt(vendor_hint, text)
        result = call_claude(SYSTEM_PROMPT, prompt)

    total = sum(result["scores"].values())
    result["technical_score_total"] = total
    result["compliance_status"] = "PASS" if total >= MIN_QUALIFYING_SCORE else "FAIL"
    result["source_file"] = pdf_path.name
    result["extracted_char_count"] = len(text)
    return result


def render_report(results: list) -> str:
    lines = ["# Bid Evaluation Summary — AI-Assisted QCBS Technical Review", ""]
    lines.append("Generated by `evaluator.py`. Scores are model-assisted and should be reviewed by the "
                  "evaluation panel before finalization — this tool accelerates first-pass evaluation, "
                  "it does not replace human sign-off.")
    lines.append("")
    lines.append("| Vendor | Technical Score | Compliance | Financial Proposal (NGN) |")
    lines.append("|---|---|---|---|")
    passing = [r for r in results if r["compliance_status"] == "PASS"]
    lowest_fin = min((r["financial_proposal_ngn"] for r in passing if r["financial_proposal_ngn"]), default=None)
    for r in sorted(results, key=lambda x: -x["technical_score_total"]):
        fin = r["financial_proposal_ngn"]
        fin_str = f"{fin:,}" if fin else "N/A"
        lines.append(f"| {r['vendor_name']} | {r['technical_score_total']}/100 | {r['compliance_status']} | {fin_str} |")
    lines.append("")

    if lowest_fin:
        lines.append("## QCBS Combined Ranking (Technical 80% / Financial 20%)")
        lines.append("")
        lines.append("| Vendor | Technical (80%) | Financial (20%) | Combined Score | Rank |")
        lines.append("|---|---|---|---|---|")
        combined_list = []
        for r in passing:
            fin_score = lowest_fin / r["financial_proposal_ngn"] * 100
            weighted_tech = r["technical_score_total"] * 0.8
            weighted_fin = fin_score * 0.2
            combined = weighted_tech + weighted_fin
            combined_list.append((r["vendor_name"], weighted_tech, weighted_fin, combined))
        combined_list.sort(key=lambda x: -x[3])
        for rank, (name, wt, wf, comb) in enumerate(combined_list, start=1):
            lines.append(f"| {name} | {wt:.1f} | {wf:.1f} | {comb:.2f} | {rank} |")
        lines.append("")
        if combined_list:
            lines.append(f"**Recommended for award: {combined_list[0][0]}** "
                          f"(combined score {combined_list[0][3]:.2f}/100)")
        lines.append("")

    lines.append("## Detailed Evaluation by Vendor")
    for r in sorted(results, key=lambda x: -x["technical_score_total"]):
        lines.append(f"\n### {r['vendor_name']} — {r['technical_score_total']}/100 ({r['compliance_status']})")
        lines.append(f"*Source: `{r['source_file']}`*\n")
        for key, label, maxpts in EVAL_CRITERIA:
            score = r["scores"].get(key, "N/A")
            just = r["justifications"].get(key, "")
            lines.append(f"- **{label} ({score}/{maxpts}):** {just}")
        if r.get("key_risks_or_gaps"):
            lines.append("\n**Risks / gaps flagged by the model:**")
            for risk in r["key_risks_or_gaps"]:
                lines.append(f"- {risk}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="AI Bid/RFP Document Summarizer & Evaluator")
    ap.add_argument("--bids-dir", required=True, help="Folder of bid PDF files")
    ap.add_argument("--out", required=True, help="Output Markdown report path")
    ap.add_argument("--demo", action="store_true", help="Use mocked model responses instead of a live API call")
    args = ap.parse_args()

    bids_dir = Path(args.bids_dir)
    pdfs = sorted(bids_dir.glob("*.pdf"))
    if not pdfs:
        sys.exit(f"No PDF files found in {bids_dir}")

    results = []
    for pdf_path in pdfs:
        print(f"Evaluating {pdf_path.name} ...")
        results.append(evaluate_bid(pdf_path, demo=args.demo))

    report_md = render_report(results)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report_md)
    print(f"\nReport written to {out_path}")

    json_path = out_path.with_suffix(".json")
    json_path.write_text(json.dumps(results, indent=2))
    print(f"Structured results written to {json_path}")


if __name__ == "__main__":
    main()
