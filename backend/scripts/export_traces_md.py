"""
Executes representative queries through OrchestratorAgent and exports
step-by-step multi-agent traces to QUERY_TRACES.md in the project root.
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.agents.orchestrator import OrchestratorAgent  # noqa: E402
from app.main import list_query_traces  # noqa: E402


def main() -> None:
    queries = [
        (
            "Cheque Bounce (Sec 138 NI Act)",
            "A client gave me a cheque for Rs. 3,50,000 in New Delhi that bounced due to insufficient funds 10 days ago. What is my legal deadline and next step?",
            "en",
        ),
        (
            "PII Redaction (DPDP Compliance)",
            "My phone is 9876543210, Aadhaar 1234-5678-9012, PAN ABCDE1234F, email rajesh@example.com. My cheque of Rs. 50,000 bounced in Delhi.",
            "en",
        ),
        (
            "Consumer Dispute (CPA 2019)",
            "I bought a defective laptop online for Rs. 75,000 from TechMart India (Order ORD-88412) in Bengaluru and the seller is refusing a refund.",
            "en",
        ),
        (
            "High-Urgency Police Escalation",
            "Police came to my shop without a warrant and threatened to arrest me tonight over a civil business dispute.",
            "en",
        ),
        (
            "Anti-Hallucination Guardrail (Loud Music)",
            "Can you cite Section 999 of the Indian Cyber Crime Act 2025 to sue my neighbor for loud music?",
            "en",
        ),
        (
            "Multilingual Hindi Query",
            "मेरा 2,00,000 रुपये का चेक बाउंस हो गया है दिल्ली में।",
            "hi",
        ),
    ]

    OrchestratorAgent.TRACE_LOG.clear()
    for _, q, lang in queries:
        OrchestratorAgent.process_consultation(q, language=lang)

    data = list_query_traces()
    traces = list(reversed(data["traces"]))
    summary = data["summary"]
    models = data["models"]

    lines = [
        "# OnlineVakeel.com — Multi-Agent Query Execution Traces",
        "",
        "> **Demo & Evaluation Reference:** Step-by-step execution traces captured from `OrchestratorAgent.process_consultation()`.",
        f"> **Models:** `{models['embedding_model']}` (`{models['embedding_ca_cert']}`) · `{models['chat_model']}` (`{models['chat_ca_cert']}`) · Deterministic Fallback",
        f"> **Summary:** {summary['total_queries']} Queries · Avg Latency `{summary['avg_latency_ms']} ms` · PII Masked `{summary['total_pii_masked']}` · Verification Pass Rate `{summary['verification_pass_rate']}%`",
        "",
        "---",
        "",
    ]

    for idx, ((title, _, _), tr) in enumerate(zip(queries, traces), 1):
        lines.append(f"## Trace {idx}: {title}")
        lines.append(
            f"- **Trace ID:** `{tr['trace_id']}` | **Case ID:** `{tr['case_id']}` | **Total Latency:** `{tr['total_latency_ms']} ms`"
        )
        lines.append(
            f"- **Category:** `{tr['category']}` | **Urgency:** `{tr['urgency']}` | **PII Masked:** `{tr['pii_redacted_count']}` | **Verification:** `{tr['verification_badge']}`"
        )
        lines.append(f"- **Redacted Query:** {tr['redacted_query']}")
        lines.append("")
        lines.append("| Stage | Agent | Model / Tool | Duration | Outcome |")
        lines.append("| :--- | :--- | :--- | :---: | :--- |")
        for sp in tr["spans"]:
            detail = str(sp["detail"]).replace("|", "/").replace("\n", " ")
            lines.append(
                f"| {sp['step']} | `{sp['agent']}` | `{sp['model_or_tool']}` | {sp['duration_ms']} ms | {detail} |"
            )
        lines.append("")
        lines.append("**Final Conversational Agent Answer:**")
        lines.append("```markdown")
        lines.append(tr.get("final_answer", "").strip())
        lines.append("```")
        lines.append("")
        lines.append("---")
        lines.append("")

    out_path = PROJECT_ROOT / "QUERY_TRACES.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"WROTE {out_path} with {len(traces)} traces")


if __name__ == "__main__":
    main()
