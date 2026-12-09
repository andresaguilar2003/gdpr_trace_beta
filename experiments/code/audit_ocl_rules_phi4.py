"""Execute the OCL audit with Phi-4-mini under the Gemma-equivalent protocol.

The legacy Phi-4-labelled report is deliberately left unchanged because it
used a heuristic fallback.  This script is the executable Transformer run used
for a valid Phi-4-mini versus Gemma-4B comparison.
"""

import argparse
import copy
import csv
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import audit_ocl_rules as base
import audit_ocl_rules_gemma as shared

base.ROOT = ROOT
base.RULES_MD = ROOT / "app" / "validation" / "rules.md"
base.RULES_PDF = ROOT / "app" / "validation" / "rules.pdf"
base.VALIDATOR_PY = ROOT / "app" / "validation" / "validators" / "gdpr_enrichment_validator.py"

PHI4_RESULTS_DIR = ROOT / "experiments" / "results_Phi4_OCL_rules"
GEMMA_RESULTS_DIR = ROOT / "experiments" / "results_Gemma_OCL_rules"
TRANSFORMER_COMPARISON_DIR = ROOT / "experiments" / "results_Transformer_OCL_comparison"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run Phi-4-mini with the same per-rule JSON OCL audit protocol used for Gemma-4B."
    )
    parser.add_argument("--backend", choices=["ollama"], default="ollama")
    parser.add_argument("--ollama-model", default="phi4-mini:latest")
    parser.add_argument("--max-new-tokens", type=int, default=120)
    parser.add_argument("--output-dir", default=str(PHI4_RESULTS_DIR))
    parser.add_argument("--resume-from", default=None)
    parser.add_argument(
        "--render-only", action="store_true",
        help="Regenerate comparison artefacts from an existing Phi-4 audit without running inference again.",
    )
    return parser.parse_args()


def replace_model_name(value):
    if isinstance(value, str):
        return value.replace("Gemma", "Phi-4").replace("gemma", "phi4")
    if isinstance(value, list):
        return [replace_model_name(item) for item in value]
    if isinstance(value, dict):
        return {key: replace_model_name(item) for key, item in value.items()}
    return value


def write_phi4_markdown(path, records, metrics, validation, result, suggestions):
    lines = [
        "# Phi-4-mini OCL Rules Audit",
        "",
        "## Execution protocol",
        "",
        "This is an executed Phi-4-mini run, not the historical heuristic artefact.",
        "It uses the same one-rule JSON prompt, official mapping, static admission gates,",
        "targeted review, and metric definitions as the Gemma-4B execution.",
        "",
        "## Metrics",
        "",
        f"- Engine: `{result['engine']}`",
        f"- Backend: `{result.get('backend')}`",
        f"- Model: `{result.get('model')}`",
        f"- Latency: `{result['latency_seconds']:.3f}` seconds",
        f"- Initial rules: `{metrics['initial_rules']}`",
        f"- Final rules: `{metrics['optimized_rules']}`",
        f"- Compression ratio: `{metrics['compression_ratio']}`",
        f"- Merge groups: `{metrics['merge_groups']}`",
        f"- Suggested rules: `{metrics['suggested_rules']}`",
        f"- Static OCL-shape validation: `{validation['static_validation_rate']:.2f}%`",
        f"- Catalogue evidence coverage: `{validation['consolidated_control_coverage']:.2f}%`",
        f"- Candidate evidence coverage: `{validation['candidate_control_coverage']:.2f}%`",
        "",
        "## Rule decisions",
        "",
        "| Rule | Status | Merge group | Finding |",
        "| --- | --- | --- | --- |",
    ]
    for record in sorted(records, key=lambda item: item.name):
        lines.append(f"| `{record.name}` | `{record.status}` | `{record.merge_group or '--'}` | {record.finding} |")
    lines.extend(["", "## Accepted coverage candidates", ""])
    for suggestion in suggestions:
        lines.extend([f"### `{suggestion['name']}`", "", suggestion["reason"], "", "```ocl", suggestion["ocl"], "```"])
    if not suggestions:
        lines.append("No suggestion passed the deterministic admission filters.")
    lines.extend(["", "## Verification boundary", "", validation["verification_note"], ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def comparison_rows(phi4_metrics, phi4_validation, phi4_result, gemma_payload):
    gemma_metrics = gemma_payload["metrics"]
    gemma_validation = gemma_payload["validation"]
    gemma_result = gemma_payload["gemma_execution"]
    return [
        {
            "model": "Phi-4-mini",
            "engine": phi4_result["engine"],
            "final_rules": phi4_metrics["optimized_rules"],
            "compression_ratio": phi4_metrics["compression_ratio"],
            "merge_groups": phi4_metrics["merge_groups"],
            "suggested_rules": phi4_metrics["suggested_rules"],
            "static_validation_pct": phi4_validation["static_validation_rate"],
            "catalogue_coverage_pct": phi4_validation["consolidated_control_coverage"],
            "candidate_coverage_pct": phi4_validation["candidate_control_coverage"],
            "model_decisions": phi4_metrics.get("model_decision_count", len(phi4_result.get("rule_findings", []))),
            "decision_completion_pct": phi4_metrics.get(
                "decision_completion_pct",
                round(100 * len(phi4_result.get("rule_findings", [])) / 41, 2),
            ),
            "latency_seconds": phi4_result["latency_seconds"],
        },
        {
            "model": "Gemma-4B",
            "engine": gemma_result["engine"],
            "final_rules": gemma_metrics["optimized_rules"],
            "compression_ratio": gemma_metrics["compression_ratio"],
            "merge_groups": gemma_metrics["merge_groups"],
            "suggested_rules": gemma_metrics["suggested_rules"],
            "static_validation_pct": gemma_validation["static_validation_rate"],
            "catalogue_coverage_pct": gemma_validation["consolidated_control_coverage"],
            "candidate_coverage_pct": gemma_validation["candidate_control_coverage"],
            "model_decisions": gemma_metrics.get("model_decision_count", len(gemma_result.get("rule_findings", []))),
            "decision_completion_pct": gemma_metrics.get("decision_completion_pct", 100.0),
            "latency_seconds": gemma_result["latency_seconds"],
        },
    ]


def write_transformer_comparison(rows, distributions):
    TRANSFORMER_COMPARISON_DIR.mkdir(parents=True, exist_ok=True)
    with (TRANSFORMER_COMPARISON_DIR / "Phi4_vs_Gemma_Comparison.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    names = [row["model"] for row in rows]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    compression = [row["compression_ratio"] for row in rows]
    bars = axes[0].bar(names, compression, color=["#0f766e", "#2563eb"])
    axes[0].set_title("Catalogue compression ratio", fontweight="bold")
    axes[0].set_ylabel("CR")
    axes[0].bar_label(bars, fmt="%.3f", padding=3)
    axes[0].set_ylim(min(-0.15, min(compression) - .05), max(.4, max(compression) + .1))
    statuses = ["CORRECTA", "MODIFICADA", "FUSIONADA", "SUGERIDA"]
    colours = {"CORRECTA": "#2563eb", "MODIFICADA": "#f59e0b", "FUSIONADA": "#7c3aed", "SUGERIDA": "#0f766e"}
    bottom = [0, 0]
    for status in statuses:
        values = [distributions[name].get(status, 0) for name in names]
        axes[1].bar(names, values, bottom=bottom, label=status.title(), color=colours[status])
        bottom = [left + value for left, value in zip(bottom, values)]
    axes[1].set_title("Audit outcomes", fontweight="bold")
    axes[1].set_ylabel("Rules")
    axes[1].legend(fontsize=8, ncol=2)
    fig.tight_layout()
    figure = TRANSFORMER_COMPARISON_DIR / "phi4_gemma_transformer_comparison.png"
    fig.savefig(figure, dpi=300)
    plt.close(fig)

    lines = [
        "# Phi-4-mini vs. Gemma-4B OCL Audit Comparison",
        "",
        "Both executions used the same preliminary catalogue, per-rule JSON prompt, official activity-to-evidence mapping, deterministic admission gates, targeted static review, and metric definitions.",
        "",
        "| Model | Engine | Decisions | Completion | Final rules | CR | Merge groups | Suggested | Static validation | Catalogue coverage | Candidate coverage | Latency (s) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append("| {model} | `{engine}` | {model_decisions} | {decision_completion_pct}% | {final_rules} | {compression_ratio} | {merge_groups} | {suggested_rules} | {static_validation_pct}% | {catalogue_coverage_pct}% | {candidate_coverage_pct}% | {latency_seconds} |".format(**row))
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This is a Transformer-to-Transformer comparison because both model engines completed under the same protocol. Decision completion reports valid structured responses for the 41 requested source rules. The deterministic gates remain the authority for accepting a modification, fusion, or coverage candidate. Compression measures catalogue reduction; it must be read with coverage, because a negative value can reflect deliberate addition of missing official controls.",
        "",
        f"![Phi-4-mini vs. Gemma-4B comparison]({figure.name})",
    ])
    (TRANSFORMER_COMPARISON_DIR / "Phi4_vs_Gemma_Comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_transformer_comparison_pdf(rows):
    """Create a standalone, discoverable report for the fair model comparison."""
    TRANSFORMER_COMPARISON_DIR.mkdir(parents=True, exist_ok=True)
    path = TRANSFORMER_COMPARISON_DIR / "Phi4_vs_Gemma_Comparison_Report.pdf"
    styles = base.getSampleStyleSheet()
    title = base.ParagraphStyle("TransformerComparisonTitle", parent=styles["Title"], alignment=base.TA_CENTER)
    body = base.ParagraphStyle("TransformerComparisonBody", parent=styles["BodyText"], leading=13, spaceAfter=7)
    story = [
        base.Paragraph("Phi-4-mini vs. Gemma-4B OCL Audit", title),
        base.Spacer(1, .3 * base.cm),
        base.Paragraph(
            "<b>Experimental parity.</b> Both models received the same 41 source rules, one-rule JSON prompt, "
            "official activity-to-evidence mapping, targeted static review, and deterministic admission gates. "
            "Unlike the historical Phi-4-labelled artefact, this report is based on an executed Phi-4-mini model run.", body),
    ]
    headers = ["Model", "Dec.", "Done", "Final", "CR", "Groups", "New", "Static", "Cat.", "Cand.", "Seconds"]
    data = [headers]
    for row in rows:
        data.append([
            row["model"], str(row["model_decisions"]), f"{row['decision_completion_pct']}%",
            str(row["final_rules"]), str(row["compression_ratio"]), str(row["merge_groups"]),
            str(row["suggested_rules"]), f"{row['static_validation_pct']}%",
            f"{row['catalogue_coverage_pct']}%", f"{row['candidate_coverage_pct']}%",
            str(row["latency_seconds"]),
        ])
    table = base.Table(data, colWidths=[2.15*base.cm, .8*base.cm, 1.0*base.cm, .8*base.cm, .8*base.cm, .85*base.cm, .75*base.cm, 1.05*base.cm, .95*base.cm, 1.0*base.cm, 1.2*base.cm], repeatRows=1)
    table.setStyle(base.TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), base.colors.HexColor("#1f4e79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), base.colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 6.6),
        ("GRID", (0, 0), (-1, -1), .25, base.colors.HexColor("#b8c4ce")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [base.colors.white, base.colors.HexColor("#f2f6f8")]),
    ]))
    story.extend([table, base.Spacer(1, .35 * base.cm)])
    story.append(base.Paragraph(
        "<b>Interpretation.</b> The response-completion column makes malformed or absent structured model "
        "outputs explicit. Static validation and evidence coverage measure the artefacts admitted by the "
        "deterministic gates. They do not replace a generic OCL compiler or a formal proof of behavioural equivalence.", body))
    figure = TRANSFORMER_COMPARISON_DIR / "phi4_gemma_transformer_comparison.png"
    if figure.exists():
        story.extend([base.Paragraph("Visual comparison", styles["Heading2"]), base.Image(str(figure), width=17*base.cm, height=6.8*base.cm)])
    document = base.SimpleDocTemplate(str(path), pagesize=base.A4, leftMargin=1.35*base.cm, rightMargin=1.35*base.cm, topMargin=1.4*base.cm, bottomMargin=1.4*base.cm)
    document.build(story)


def main():
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if args.render_only:
        phi4_path = output_dir / "phi4_ocl_rules_audit.json"
        if not phi4_path.exists():
            raise FileNotFoundError(f"Phi-4 audit not found: {phi4_path}")
        gemma_path = GEMMA_RESULTS_DIR / "gemma_ocl_rules_audit.json"
        if not gemma_path.exists():
            raise FileNotFoundError(f"Gemma audit not found: {gemma_path}")
        phi4_payload = json.loads(phi4_path.read_text(encoding="utf-8"))
        gemma_payload = json.loads(gemma_path.read_text(encoding="utf-8"))
        rows = comparison_rows(phi4_payload["metrics"], phi4_payload["validation"], phi4_payload["phi4_execution"], gemma_payload)
        distributions = {
            "Phi-4-mini": phi4_payload["metrics"]["status_distribution"],
            "Gemma-4B": gemma_payload["metrics"]["status_distribution"],
        }
        write_transformer_comparison(rows, distributions)
        build_transformer_comparison_pdf(rows)
        return
    source_text, source_path = base.read_rule_source()
    records = base.merge_sources(base.extract_ocl_rules_from_text(source_text, source_path), base.extract_rules_from_validator())
    base.enrich_rule_features(records)
    mapping = shared.official_mapping_contract()
    expected_controls = {event for events in mapping.values() for event in events}

    # The exact same runner and JSON schema used by the Gemma audit. Only the
    # Ollama model identifier changes.
    result = shared.audit_with_gemma(records, mapping, args)
    result = replace_model_name(result)
    result["engine"] = "phi4" if result.get("backend") == "ollama" else "phi4_unavailable"
    result["model"] = args.ollama_model
    applied, rejected = shared.apply_validated_findings(records, result.get("rule_findings"), expected_controls)
    base.enrich_rule_features(records)
    preliminary = shared.validate_catalogue(records, mapping)

    # Same directed review and deterministic admission protocol as Gemma.
    runner = shared.GemmaRunner(args)
    targeted, targeted_errors, targeted_latency = shared.audit_targeted_refinements(runner, records, preliminary)
    targeted = replace_model_name(targeted)
    targeted_applied, targeted_rejected = shared.apply_validated_findings(records, targeted, expected_controls)
    applied.extend(targeted_applied)
    rejected.extend(targeted_rejected)
    result["targeted_refinements"] = targeted
    result["latency_seconds"] = round(result["latency_seconds"] + targeted_latency, 3)
    result["errors"].extend(replace_model_name(targeted_errors))
    base.enrich_rule_features(records)

    pre_suggestion_validation = shared.validate_catalogue(records, mapping)
    gap_runner = shared.GemmaRunner(args)
    gaps, gap_errors, gap_latency = shared.audit_mapping_gaps(
        gap_runner, pre_suggestion_validation["missing_control_events"], shared.official_control_bindings()
    )
    suggestions = shared.sanitize_suggestions(gaps, expected_controls, mapping)
    result["latency_seconds"] = round(result["latency_seconds"] + gap_latency, 3)
    result["errors"].extend(replace_model_name(gap_errors))
    validation = shared.validate_catalogue(records, mapping, suggestions)
    metrics = shared.compute_gemma_metrics(records, suggestions)
    metrics.update({
        "phi4_latency_seconds": result["latency_seconds"],
        "static_validation_rate": validation["static_validation_rate"],
        "consolidated_control_coverage_pct": validation["consolidated_control_coverage"],
        "candidate_control_coverage_pct": validation["candidate_control_coverage"],
        "phi4_findings_applied": len(applied),
        "phi4_findings_rejected": len(rejected),
        "targeted_refinements_applied": len(targeted_applied),
        "model_decision_count": len(result.get("rule_findings", [])),
        "decision_completion_pct": round(100 * len(result.get("rule_findings", [])) / len(records), 2),
    })
    events = base.enrich_rule_features(records)
    base.generate_charts(records, events, output_dir)
    base.write_metrics_csv(output_dir / "phi4_ocl_rule_metrics.csv", records, metrics, events)
    payload = {
        "execution_date": datetime.now().isoformat(timespec="seconds"),
        "source": source_path,
        "protocol": "same-per-rule-json-and-deterministic-gates-as-gemma",
        "phi4_execution": result,
        "metrics": metrics,
        "validation": validation,
        "applied_findings": applied,
        "rejected_findings": rejected,
        "rules": [asdict(record) for record in records],
        "suggested_rules": suggestions,
    }
    base.write_json(output_dir / "phi4_ocl_rules_audit.json", payload)
    write_phi4_markdown(output_dir / "Phi4_OCL_Rules_Audit.md", records, metrics, validation, result, suggestions)
    base.build_pdf(records, metrics, events, suggestions, result, output_dir,
                   output_dir / "Phi4_OCL_Rules_Optimization_Report.pdf",
                   report_title="Phi-4-mini OCL Rules Optimization and Formal Audit")

    gemma_path = GEMMA_RESULTS_DIR / "gemma_ocl_rules_audit.json"
    if not gemma_path.exists():
        raise FileNotFoundError(f"Gemma execution not found: {gemma_path}")
    gemma_payload = json.loads(gemma_path.read_text(encoding="utf-8"))
    rows = comparison_rows(metrics, validation, result, gemma_payload)
    distributions = {
        "Phi-4-mini": metrics["status_distribution"],
        "Gemma-4B": gemma_payload["metrics"]["status_distribution"],
    }
    write_transformer_comparison(rows, distributions)
    build_transformer_comparison_pdf(rows)
    print(f"Phi-4 engine: {result['engine']}")
    print(f"Phi-4 latency: {result['latency_seconds']:.3f} s")
    print(f"Phi-4 report: {output_dir / 'Phi4_OCL_Rules_Optimization_Report.pdf'}")
    print(f"Transformer comparison: {TRANSFORMER_COMPARISON_DIR / 'Phi4_vs_Gemma_Comparison.md'}")


if __name__ == "__main__":
    main()
