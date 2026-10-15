import argparse
import csv
import importlib
import json
import sys
import traceback
import time
import gc
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import pm4py
import seaborn as sns
import torch
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
    fbeta_score,
)

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from app.services.trace_builder import build_traces_from_pm4py_log
from app.services.trace_context_inferer import TraceContextInferer
from app.services.activity_classifier import ActivityClassifier
from app.services.ai.roberta_trace_context_inferer import RobertaTraceContextInferer
from app.services.ai.roberta_activity_classifier import RobertaActivityClassifier
from app.services.ai.roberta_client import RobertaClient
from app.services.ai.deberta_trace_context_inferer import DebertaTraceContextInferer
from app.services.ai.deberta_activity_classifier import DebertaActivityClassifier
from app.services.ai.electra_trace_context_inferer import ElectraTraceContextInferer
from app.services.ai.electra_activity_classifier import ElectraActivityClassifier
from app.services.ai.hf_zero_shot_client import HuggingFaceZeroShotClient
from app.specifications.activity_types import ActivityType
from app.specifications.data_categories import DataCategory
from generate_pdf_report import generate_pdf_report


DATASETS = {
    "sepsis": {
        "path_candidates": [
            "Sepsis Cases - Event Log.xes.gz",
            "Sepsis Cases - Event Log.xes/Sepsis Cases - Event Log.xes",
        ],
        "context_truth": {
            "purpose": "medical treatment",
            "legal_basis": "legal_obligation",
            "data_category": "health",
            "data_subject_type": "patient",
            "processing_operation": "medical treatment",
            "retention_period": "legal_requirement",
            "processing_domain": "healthcare",
            "has_third_party_recipients": "false",
            "international_transfer": "none",
            "transfer_safeguard": "none",
            "consent_status": "not_needed",
        },
        "activity_truth": {
            "ER Registration": "DATA_COLLECTION",
            "ER Triage": "DATA_PROCESSING",
            "ER Sepsis Triage": "DATA_PROCESSING",
            "CRP": "DATA_PROCESSING",
            "Leucocytes": "DATA_PROCESSING",
            "LacticAcid": "DATA_PROCESSING",
            "IV Antibiotics": "DATA_PROCESSING",
            "IV Liquid": "DATA_PROCESSING",
            "Admission IC": "DATA_PROCESSING",
            "Admission NC": "DATA_PROCESSING",
            "Return ER": "DATA_PROCESSING",
            "Release A": "STORAGE_MANAGEMENT",
            "Release B": "STORAGE_MANAGEMENT",
            "Release C": "STORAGE_MANAGEMENT",
            "Release D": "STORAGE_MANAGEMENT",
            "Release E": "STORAGE_MANAGEMENT",
        },
    },
    "bpi2017": {
        "path_candidates": [
            "BPI Challenge 2017.xes.gz",
        ],
        "context_truth": {
            "purpose": "contract execution",
            "legal_basis": "contract",
            "data_category": "standard",
            "data_subject_type": "customer",
            "processing_operation": "contract execution",
            "retention_period": "indefinite",
            "processing_domain": "banking",
            "has_third_party_recipients": "false",
            "international_transfer": "none",
            "transfer_safeguard": "none",
            "consent_status": "not_needed",
        },
        "activity_truth": {
            "A_Create Application": "DATA_COLLECTION",
            "A_Submitted": "DATA_COLLECTION",
            "W_Handle leads": "DATA_PROCESSING",
            "W_Complete application": "DATA_PROCESSING",
            "A_Concept": "AUTOMATED_DECISION",
            "A_Accepted": "AUTOMATED_DECISION",
            "O_Create Offer": "AUTOMATED_DECISION",
            "O_Created": "AUTOMATED_DECISION",
            "O_Sent (mail and online)": "DATA_TRANSFER",
            "O_Sent (online only)": "DATA_TRANSFER",
            "W_Call after offers": "DATA_PROCESSING",
            "A_Complete": "STORAGE_MANAGEMENT",
            "W_Validate application": "DATA_PROCESSING",
            "A_Validating": "DATA_PROCESSING",
            "O_Returned": "DATA_PROCESSING",
            "W_Call incomplete files": "DATA_PROCESSING",
            "A_Incomplete": "DATA_PROCESSING",
            "O_Accepted": "AUTOMATED_DECISION",
            "A_Pending": "STORAGE_MANAGEMENT",
            "A_Denied": "AUTOMATED_DECISION",
            "A_Cancelled": "STORAGE_MANAGEMENT",
        },
    },
}

CONTEXT_FIELDS = [
    "purpose",
    "legal_basis",
    "data_category",
    "data_subject_type",
    "processing_operation",
    "retention_period",
    "processing_domain",
    "has_third_party_recipients",
    "international_transfer",
    "transfer_safeguard",
    "consent_status",
]

CONTEXT_IMPACT_LABELS = [
    "0_COMPLIANT",
    "1_VIOLATION",
    "2_WARNING",
]

CRITICAL_CONTEXT_FIELDS = {
    "legal_basis",
    "data_category",
    "data_subject_type",
    "processing_domain",
    "has_third_party_recipients",
    "international_transfer",
}

CONTEXT_ACCEPTABLE_KEYWORDS = {
    "medical_treatment": [
        "medical",
        "health",
        "healthcare",
        "hospital",
        "clinical",
        "patient",
        "treatment",
        "sepsis",
    ],
    "contract_execution": [
        "contract",
        "loan",
        "credit",
        "application",
        "offer",
        "banking",
        "financial",
        "service_delivery",
    ],
    "legal_obligation": [
        "legal_obligation",
        "legal",
        "obligation",
        "compliance",
        "required_by_law",
        "regulation",
    ],
    "contract": [
        "contract",
        "loan",
        "credit",
        "application",
        "customer",
        "banking",
    ],
    "health": [
        "health",
        "medical",
        "clinical",
        "hospital",
        "patient",
        "special_categories",
        "special_category",
        "sepsis",
    ],
    "standard": [
        "standard",
        "personal",
        "customer",
        "applicant",
        "financial",
        "banking",
    ],
    "patient": [
        "patient",
        "data_subject",
        "individual",
        "person",
    ],
    "customer": [
        "customer",
        "client",
        "applicant",
        "borrower",
        "data_subject",
    ],
    "legal_requirement": [
        "legal_requirement",
        "required_by_law",
        "regulation",
        "compliance",
        "healthcare",
        "medical",
    ],
    "indefinite": [
        "indefinite",
        "necessary",
        "as_long_as_necessary",
        "retained",
        "business_need",
    ],
    "healthcare": [
        "healthcare",
        "health",
        "medical",
        "hospital",
        "clinical",
        "patient",
        "sepsis",
    ],
    "banking": [
        "banking",
        "bank",
        "financial",
        "finance",
        "loan",
        "credit",
        "lending",
    ],
    "false": [
        "false",
        "no",
        "none",
        "not_applicable",
        "not_needed",
    ],
    "none": [
        "none",
        "no",
        "not_applicable",
        "not_needed",
        "no_transfer",
        "no_safeguard",
    ],
    "not_needed": [
        "not_needed",
        "not_required",
        "none",
        "no",
    ],
}

MODEL_ORDER = ["phi3", "roberta", "deberta", "electra"]
MODEL_DISPLAY_NAMES = {
    "phi3": "Phi-3",
    "roberta": "RoBERTa",
    "deberta": "DeBERTa-v3-small",
    "electra": "ELECTRA-small",
}
MODEL_CACHE_SIGNATURES = {
    "phi3": {"implementation": "ollama"},
    "roberta": {"implementation": "transformers_zero_shot"},
    "deberta": {
        "implementation": "transformers_zero_shot_nli",
        "checkpoint": HuggingFaceZeroShotClient.MODELS["deberta"],
    },
    "electra": {
        "implementation": "transformers_zero_shot_nli",
        "checkpoint": HuggingFaceZeroShotClient.MODELS["electra"],
    },
}


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate Phi-3, RoBERTa, DeBERTa-v3-small and ELECTRA-small for "
            "GDPR context inference and ActivityType classification."
        )
    )
    parser.add_argument(
        "--input-dir",
        default=None,
        help=(
            "Directory containing the real XES datasets. "
            "If omitted, the script tries app/data/input and then data/input."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "experiments" / "results_LLM"),
        help="Directory where metrics, reports and figures will be written.",
    )
    parser.add_argument(
        "--max-traces",
        type=int,
        default=250,
        help="Maximum traces per dataset. Use 0 to process the complete logs.",
    )
    parser.add_argument(
        "--skip-phi3",
        action="store_true",
        help="Skip Phi-3/Ollama execution.",
    )
    parser.add_argument(
        "--timing-repetitions",
        type=int,
        default=10,
        help="Number of timed inference repetitions per dataset/task/model batch.",
    )
    parser.add_argument(
        "--hf-device",
        choices=["auto", "cuda", "cpu"],
        default="auto",
        help=(
            "Execution device for DeBERTa-v3-small and ELECTRA-small. "
            "'auto' uses CUDA in FP16 when available."
        ),
    )
    parser.add_argument(
        "--models",
        default=None,
        help=(
            "Comma-separated models to re-evaluate, for example 'deberta,electra'. "
            "Unselected models are reused from a valid cache when available."
        ),
    )
    parser.add_argument(
        "--only-missing",
        action="store_true",
        help="Evaluate only models with no valid cached result in the output directory.",
    )
    return parser.parse_args()


def resolve_dataset_path(input_dir, dataset_config):
    input_dir = Path(input_dir)

    for candidate in dataset_config["path_candidates"]:
        path = input_dir / candidate
        if path.exists():
            return path

    tried = [str(input_dir / candidate) for candidate in dataset_config["path_candidates"]]
    raise FileNotFoundError("Dataset not found. Tried: " + "; ".join(tried))


def resolve_input_dir(input_dir):
    if input_dir:
        return Path(input_dir)

    candidates = [
        ROOT / "app" / "data" / "input",
        ROOT / "data" / "input",
    ]

    for candidate in candidates:
        if candidate.exists():
            return candidate

    tried = "; ".join(str(candidate) for candidate in candidates)
    raise FileNotFoundError(f"No input data directory found. Tried: {tried}")


def load_traces(path, max_traces):
    log = pm4py.read_xes(str(path))

    if hasattr(log, "columns"):
        log = pm4py.convert_to_event_log(log)

    if max_traces and max_traces > 0:
        log = log[:max_traces]

    return build_traces_from_pm4py_log(log)


def build_activity_profiles(traces):
    activity_attrs = defaultdict(Counter)
    activity_counter = Counter()

    for trace in traces:
        for event in trace.events:
            activity_counter[event.name] += 1

            for key in getattr(event, "attributes", {}) or {}:
                activity_attrs[event.name][key] += 1

    profiles = []

    for activity_name, total in activity_counter.items():
        attrs = activity_attrs.get(activity_name, Counter())
        filtered = {
            attr: count
            for attr, count in attrs.items()
            if total and (count / total) >= 0.5
        }

        if not filtered:
            filtered = dict(attrs.most_common(5))

        profiles.append({
            "name": activity_name,
            "example_attributes": filtered,
        })

    return profiles


def normalize_value(value):
    if isinstance(value, bool):
        return str(value).lower()

    if isinstance(value, DataCategory):
        return value.value

    if isinstance(value, ActivityType):
        return value.name

    if hasattr(value, "value") and not isinstance(value, str):
        return str(value.value).lower()

    if value is None:
        return "none"

    text = str(value).strip().lower()
    text = text.replace("datacategory.", "")
    text = text.replace(" ", "_")

    aliases = {
        "legal_obligation": "legal_obligation",
        "legal obligation": "legal_obligation",
        "health_data": "health",
        "standard_personal_data": "standard",
        "healthcare": "healthcare",
        "medical_treatment": "medical_treatment",
        "contract_execution": "contract_execution",
    }

    return aliases.get(text, text)


def text_contains_keyword(text, keywords):
    comparable = f" {text.replace('_', ' ')} {text} "

    for keyword in keywords:
        normalized_keyword = normalize_value(keyword)
        expanded_keyword = normalized_keyword.replace("_", " ")

        if normalized_keyword in text or expanded_keyword in comparable:
            return True

    return False


def context_prediction_matches(expected, predicted):
    expected_norm = normalize_value(expected)
    predicted_norm = normalize_value(predicted)

    if expected_norm == predicted_norm:
        return True

    keywords = CONTEXT_ACCEPTABLE_KEYWORDS.get(expected_norm, [])
    return text_contains_keyword(predicted_norm, keywords)


def context_impact_label(field, expected, predicted):
    predicted_norm = normalize_value(predicted)

    if context_prediction_matches(expected, predicted):
        return "0_COMPLIANT"

    if predicted_norm in {"__error__", "__ERROR__", "", "unknown"}:
        return "1_VIOLATION"

    if field in CRITICAL_CONTEXT_FIELDS:
        return "1_VIOLATION"

    return "2_WARNING"


def acceptable_context_values(expected):
    expected_norm = normalize_value(expected)
    keywords = CONTEXT_ACCEPTABLE_KEYWORDS.get(expected_norm, [])
    values = [expected_norm] + [
        keyword
        for keyword in keywords
        if keyword != expected_norm
    ]

    return " | ".join(values)


def normalize_activity_prediction(info):
    if isinstance(info, dict):
        value = info.get("activity_type")
    else:
        value = info

    if isinstance(value, ActivityType):
        return value.name

    if isinstance(value, str):
        value = value.strip()
        if value in ActivityType.__members__:
            return value
        upper = value.upper()
        if upper in ActivityType.__members__:
            return upper

    return "OTHER"


def context_to_dict(context):
    return {
        field: normalize_value(getattr(context, field, None))
        for field in CONTEXT_FIELDS
    }


def run_context_model(model_name, traces, hf_device="auto"):
    if model_name == "roberta":
        return RobertaTraceContextInferer.infer_dataset_context(traces)

    if model_name == "phi3":
        return TraceContextInferer.infer_dataset_context_with_phi3(traces)

    if model_name == "deberta":
        return DebertaTraceContextInferer.infer_dataset_context(traces, device=hf_device)

    if model_name == "electra":
        return ElectraTraceContextInferer.infer_dataset_context(traces, device=hf_device)

    raise ValueError(f"Unknown context model: {model_name}")


def run_activity_model(model_name, activity_profiles, context_text, hf_device="auto"):
    if model_name == "roberta":
        return RobertaActivityClassifier.classify(activity_profiles, context_text)

    if model_name == "phi3":
        return ActivityClassifier.classify_with_phi3(activity_profiles, context_text)

    if model_name == "deberta":
        return DebertaActivityClassifier.classify(
            activity_profiles,
            context_text,
            device=hf_device,
        )

    if model_name == "electra":
        return ElectraActivityClassifier.classify(
            activity_profiles,
            context_text,
            device=hf_device,
        )

    raise ValueError(f"Unknown activity model: {model_name}")


def safe_run(callable_, error_label):
    try:
        return callable_(), None
    except Exception as exc:
        traceback.print_exc()
        return None, {
            "label": error_label,
            "error": str(exc),
            "traceback": traceback.format_exc(),
        }


def parse_model_selection(args):
    """Resolve selected models and reject misspelled model identifiers early."""
    if not args.models:
        return [model for model in MODEL_ORDER if not (args.skip_phi3 and model == "phi3")]

    selected = [item.strip().lower() for item in args.models.split(",") if item.strip()]
    unknown = sorted(set(selected) - set(MODEL_ORDER))
    if unknown:
        raise ValueError(
            "Unknown model(s): " + ", ".join(unknown) + ". Available: " + ", ".join(MODEL_ORDER)
        )
    if args.skip_phi3 and "phi3" in selected:
        raise ValueError("--skip-phi3 cannot be combined with --models phi3.")
    return [model for model in MODEL_ORDER if model in selected]


def ensure_model_dependencies(model_name):
    """Fail clearly before DeBERTa tokeniser/model loading begins."""
    if model_name != "deberta":
        return

    missing = []
    for package in ("sentencepiece", "google.protobuf"):
        try:
            importlib.import_module(package)
        except ImportError:
            missing.append(package)

    if missing:
        raise RuntimeError(
            "DeBERTa-v3-small requires "
            + ", ".join(missing)
            + ". Install the ML dependencies with: "
            "python -m pip install -r requirements-ml.txt"
        )


def synchronize_accelerator():
    """Synchronise CUDA so elapsed time includes GPU execution, not just dispatch."""
    if torch.cuda.is_available():
        torch.cuda.synchronize()


def prepare_model(model_name, hf_device):
    """Load models outside the timed inference window."""
    ensure_model_dependencies(model_name)
    if model_name == "roberta":
        RobertaClient.classifier()
    elif model_name in {"deberta", "electra"}:
        HuggingFaceZeroShotClient.classifier(model_name, device=hf_device)


def release_model(model_name):
    """Avoid retaining multiple encoder checkpoints in 4 GB of GPU memory."""
    if model_name in {"deberta", "electra"}:
        HuggingFaceZeroShotClient.unload(model_name)
        gc.collect()


def benchmark_inference(infer, repetitions):
    """Return the final prediction and mean wall-clock latency in milliseconds.

    One invocation represents a dataset-level batch: all context fields or all
    labelled activities are inferred together. Model loading is deliberately
    excluded by ``prepare_model`` so results measure inference rather than
    download or checkpoint deserialisation time.
    """
    if repetitions < 1:
        raise ValueError("timing repetitions must be at least 1")

    durations = []
    result = None
    for _ in range(repetitions):
        synchronize_accelerator()
        started = time.perf_counter()
        result = infer()
        synchronize_accelerator()
        durations.append((time.perf_counter() - started) * 1000)

    return result, sum(durations) / len(durations), durations


def compute_metrics(y_true, y_pred, labels):
    accuracy = accuracy_score(y_true, y_pred)
    macro = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average="macro", zero_division=0
    )
    weighted = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average="weighted", zero_division=0
    )
    micro = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average="micro", zero_division=0
    )
    f2_macro = fbeta_score(y_true, y_pred, beta=2.0, labels=labels, average="macro", zero_division=0)
    f2_weighted = fbeta_score(y_true, y_pred, beta=2.0, labels=labels, average="weighted", zero_division=0)
    f2_micro = fbeta_score(y_true, y_pred, beta=2.0, labels=labels, average="micro", zero_division=0)

    return {
        "accuracy": accuracy,
        "precision_macro": macro[0],
        "recall_macro": macro[1],
        "f1_macro": macro[2],
        "f2_macro": f2_macro,
        "precision_micro": micro[0],
        "recall_micro": micro[1],
        "f1_micro": micro[2],
        "f2_micro": f2_micro,
        "precision_weighted": weighted[0],
        "recall_weighted": weighted[1],
        "f1_weighted": weighted[2],
        "f2_weighted": f2_weighted,
    }


def save_confusion_matrix(y_true, y_pred, labels, title, output_path):
    matrix = confusion_matrix(y_true, y_pred, labels=labels)
    width = max(8, len(labels) * 0.8)
    height = max(6, len(labels) * 0.7)

    plt.figure(figsize=(width, height))
    sns.heatmap(
        matrix,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=labels,
        yticklabels=labels,
    )
    plt.title(title)
    plt.xlabel("Predicted")
    plt.ylabel("Ground truth")
    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close()


def save_metrics_barplot(metrics_rows, task, output_path):
    selected = [row for row in metrics_rows if row["task"] == task]
    metrics = ["accuracy", "precision_macro", "recall_macro", "f1_macro", "f2_macro"]
    metric_labels = [
        "Accuracy",
        "Precision\nmacro",
        "Recall\nmacro",
        "F1-score\nmacro",
        "F2-score\nmacro",
    ]
    x = list(range(len(metrics)))
    models = [model for model in MODEL_ORDER if any(row["model"] == model for row in selected)]
    width = min(0.18, 0.75 / max(len(models), 1))

    fig, ax = plt.subplots(figsize=(10, 5.5))

    for index, model in enumerate(models):
        row = next(item for item in selected if item["model"] == model)
        offset = (index - (len(models) - 1) / 2) * width
        bars = ax.bar(
            [value + offset for value in x],
            [row[metric] for metric in metrics],
            width=width,
            label=MODEL_DISPLAY_NAMES.get(model, model),
        )
        ax.bar_label(
            bars,
            labels=[f"{row[metric]:.2f}" for metric in metrics],
            padding=3,
            fontsize=11,
            fontweight="bold",
        )

    title = "ActivityType metrics comparison" if task == "activity_type" else "Context metrics comparison"
    ax.set_title(title, fontsize=18, fontweight="bold", pad=14)
    ax.set_xlabel("Metric", fontsize=15, fontweight="bold", labelpad=10)
    ax.set_ylabel("Score", fontsize=15, fontweight="bold", labelpad=8)
    ax.set_ylim(0, 1.12)
    ax.set_xticks(x)
    ax.set_xticklabels(metric_labels, rotation=15, ha="right", fontsize=13, fontweight="bold")
    ax.tick_params(axis="y", labelsize=13)
    for tick in ax.get_yticklabels():
        tick.set_fontweight("bold")
    ax.legend(
        fontsize=13,
        frameon=True,
        loc="lower right",
        borderaxespad=0.8,
    )
    ax.grid(axis="y", linestyle="--", linewidth=0.7, alpha=0.35)
    ax.set_axisbelow(True)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()


def save_execution_time_barplot(metrics_rows, task, output_path):
    selected = [
        row for row in metrics_rows
        if row["task"] == task and row.get("mean_execution_time_ms") is not None
    ]
    if not selected:
        return

    models = [model for model in MODEL_ORDER if any(row["model"] == model for row in selected)]
    values = [
        next(row["mean_execution_time_ms"] for row in selected if row["model"] == model)
        for model in models
    ]

    fig, ax = plt.subplots(figsize=(8, 5))
    model_colors = {
        "phi3": "#7f8c8d",
        "roberta": "#3498db",
        "deberta": "#8e44ad",
        "electra": "#16a085",
    }
    bars = ax.bar(
        [MODEL_DISPLAY_NAMES.get(model, model) for model in models],
        values,
        color=[model_colors.get(model, "#34495e") for model in models],
    )
    ax.bar_label(
        bars,
        labels=[f"{value:.1f} ms" for value in values],
        padding=3,
        fontsize=11,
        fontweight="bold",
    )
    title = "ActivityType inference time" if task == "activity_type" else "Context inference time"
    ax.set_title(title, fontsize=18, fontweight="bold", pad=14)
    ax.set_xlabel("Model", fontsize=15, fontweight="bold", labelpad=10)
    ax.set_ylabel("Mean execution time (ms)", fontsize=15, fontweight="bold", labelpad=8)
    ax.tick_params(axis="x", labelsize=12, rotation=15)
    ax.tick_params(axis="y", labelsize=13)
    ax.grid(axis="y", linestyle="--", linewidth=0.7, alpha=0.35)
    ax.set_axisbelow(True)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def load_csv_rows(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_json(path):
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def load_valid_cache(output_dir, candidate_models):
    """Load reusable complete results for models whose artefacts are intact.

    A cached result is accepted only when it includes predictions, F2 metrics,
    and timing data for both tasks. This prevents combining a newer benchmark
    with partial outputs generated by a previous script version.
    """
    output_dir = Path(output_dir)
    context_rows = load_csv_rows(output_dir / "context_predictions.csv")
    activity_rows = load_csv_rows(output_dir / "activity_predictions.csv")
    metrics_rows = load_csv_rows(output_dir / "metrics_summary.csv")
    timing_rows = load_csv_rows(output_dir / "inference_timing.csv")
    evaluation = load_json(output_dir / "evaluation_results.json")
    cached_metadata = evaluation.get("models", {})

    required_metric_fields = {
        "accuracy",
        "f1_macro",
        "f2_macro",
        "f1_weighted",
        "f2_weighted",
        "mean_execution_time_ms",
    }
    cached = {}

    for model_name in candidate_models:
        expected_signature = MODEL_CACHE_SIGNATURES[model_name]
        actual_metadata = cached_metadata.get(model_name, {})
        if any(actual_metadata.get(key) != value for key, value in expected_signature.items()):
            continue

        model_metrics = [row for row in metrics_rows if row.get("model") == model_name]
        model_context = [row for row in context_rows if row.get("model") == model_name]
        model_activity = [row for row in activity_rows if row.get("model") == model_name]
        model_timing = [row for row in timing_rows if row.get("model") == model_name]

        metric_tasks = {row.get("task") for row in model_metrics}
        timing_tasks = {row.get("task") for row in model_timing}
        metrics_complete = (
            {"context", "activity_type"}.issubset(metric_tasks)
            and all(
                required_metric_fields.issubset(row)
                and all(str(row.get(field, "")).strip() for field in required_metric_fields)
                for row in model_metrics
            )
        )

        if not (
            model_context
            and model_activity
            and metrics_complete
            and {"context", "activity_type"}.issubset(timing_tasks)
        ):
            continue

        parsed_timing = []
        try:
            for row in model_timing:
                parsed_timing.append({
                    "dataset": row["dataset"],
                    "model": model_name,
                    "task": row["task"],
                    "timing_repetitions": int(row.get("timing_repetitions", 0)),
                    "mean_execution_time_ms": float(row["mean_execution_time_ms"]),
                    "execution_times_ms": json.loads(row.get("execution_times_ms", "[]")),
                })
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            continue

        cached[model_name] = {
            "context_rows": model_context,
            "activity_rows": model_activity,
            "timing_records": parsed_timing,
            "metrics_rows": model_metrics,
        }

    return cached


def evaluate(args):
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    input_dir = resolve_input_dir(args.input_dir)

    available_models = [
        model for model in MODEL_ORDER
        if not (args.skip_phi3 and model == "phi3")
    ]
    explicitly_selected = parse_model_selection(args) if args.models else []
    cached_results = load_valid_cache(output_dir, available_models)

    if args.models:
        # Explicit selection means ``--models deberta,electra`` refreshes only
        # those models; compatible cached artefacts for the others are retained.
        models_to_run = (
            [model for model in explicitly_selected if model not in cached_results]
            if args.only_missing
            else explicitly_selected
        )
    else:
        # The default is conservative reuse. --only-missing documents this
        # behaviour explicitly for automation scripts and CI invocations.
        models_to_run = [model for model in available_models if model not in cached_results]

    cached_models_to_reuse = [
        model for model in available_models
        if model in cached_results and model not in models_to_run
    ]
    models = [
        model for model in available_models
        if model in models_to_run or model in cached_models_to_reuse
    ]

    previous_evaluation = {}
    evaluation_path = output_dir / "evaluation_results.json"
    if evaluation_path.exists():
        try:
            previous_evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            previous_evaluation = {}

    dataset_records = dict(previous_evaluation.get("datasets", {})) if not models_to_run else {}
    previous_model_metadata = previous_evaluation.get("models", {})
    errors = []
    timing_records = [
        record
        for model in cached_models_to_reuse
        for record in cached_results[model]["timing_records"]
    ]
    model_metadata = {
        model: {
            **(
                previous_model_metadata.get(model, {})
                if model in cached_models_to_reuse
                else {}
            ),
            "display_name": MODEL_DISPLAY_NAMES[model],
            "implementation": (
                "ollama" if model == "phi3"
                else "transformers_zero_shot" if model == "roberta"
                else "transformers_zero_shot_nli"
            ),
            "cache_reused": model in cached_models_to_reuse,
        }
        for model in models
    }

    context_rows = [
        row
        for model in cached_models_to_reuse
        for row in cached_results[model]["context_rows"]
    ]
    activity_rows = [
        row
        for model in cached_models_to_reuse
        for row in cached_results[model]["activity_rows"]
    ]

    for dataset_name, dataset_config in (DATASETS.items() if models_to_run else []):
        dataset_path = resolve_dataset_path(input_dir, dataset_config)
        traces = load_traces(dataset_path, args.max_traces)
        profiles = build_activity_profiles(traces)
        profile_by_name = {profile["name"]: profile for profile in profiles}

        dataset_records[dataset_name] = {
            "path": str(dataset_path),
            "trace_count": len(traces),
            "activity_count": len(profiles),
        }

        context_truth = {
            field: normalize_value(value)
            for field, value in dataset_config["context_truth"].items()
        }

        context_text = (
            f"Domain: {context_truth['processing_domain']}. "
            f"Purpose: {context_truth['purpose']}. "
            f"Data category: {context_truth['data_category']}."
        )

        labeled_activity_names = [
            name
            for name in dataset_config["activity_truth"]
            if name in profile_by_name
        ]
        labeled_profiles = [profile_by_name[name] for name in labeled_activity_names]

        missing_labels = sorted(
            set(dataset_config["activity_truth"]) - set(labeled_activity_names)
        )
        dataset_records[dataset_name]["missing_labeled_activities"] = missing_labels

        for model_name in models_to_run:
            _, preparation_error = safe_run(
                lambda model_name=model_name: prepare_model(model_name, args.hf_device),
                f"{model_name}:{dataset_name}:model_preparation",
            )

            if preparation_error:
                errors.append(preparation_error)
                context = None
                context_time_ms = None
                context_error = preparation_error
            else:
                if model_name in {"deberta", "electra"}:
                    model_metadata[model_name].update({
                        "checkpoint": HuggingFaceZeroShotClient.MODELS[model_name],
                        "device": args.hf_device,
                        "classification_head_status": "NLI_fine_tuned",
                        "interpretation_note": (
                            "Closed-vocabulary zero-shot inference using an NLI-fine-tuned "
                            "checkpoint from the selected model family."
                        ),
                    })

                context_benchmark, context_error = safe_run(
                    lambda model_name=model_name: benchmark_inference(
                        lambda: run_context_model(model_name, traces, args.hf_device),
                        args.timing_repetitions,
                    ),
                    f"{model_name}:{dataset_name}:context",
                )
                if context_error:
                    errors.append(context_error)
                    context = None
                    context_time_ms = None
                else:
                    context, context_time_ms, context_durations = context_benchmark
                    timing_records.append({
                        "dataset": dataset_name,
                        "model": model_name,
                        "task": "context",
                        "timing_repetitions": args.timing_repetitions,
                        "mean_execution_time_ms": context_time_ms,
                        "execution_times_ms": context_durations,
                    })

            if context_error:
                context_prediction = {field: "__ERROR__" for field in CONTEXT_FIELDS}
            else:
                context_prediction = context_to_dict(context)

            for field in CONTEXT_FIELDS:
                expected_value = context_truth[field]
                predicted_value = context_prediction.get(field, "none")
                impact_label = context_impact_label(
                    field,
                    expected_value,
                    predicted_value,
                )

                context_rows.append({
                    "dataset": dataset_name,
                    "model": model_name,
                    "field": field,
                    "y_true": "0_COMPLIANT",
                    "y_pred": impact_label,
                    "expected_value": expected_value,
                    "acceptable_values": acceptable_context_values(expected_value),
                    "predicted_value": predicted_value,
                    "mean_execution_time_ms": context_time_ms,
                    "timing_repetitions": args.timing_repetitions,
                })

            if preparation_error:
                activity_map = {}
                activity_time_ms = None
                activity_error = preparation_error
            else:
                activity_benchmark, activity_error = safe_run(
                    lambda model_name=model_name: benchmark_inference(
                        lambda: run_activity_model(
                            model_name,
                            labeled_profiles,
                            context_text,
                            args.hf_device,
                        ),
                        args.timing_repetitions,
                    ),
                    f"{model_name}:{dataset_name}:activity",
                )
                if activity_error:
                    errors.append(activity_error)
                    activity_map = {}
                    activity_time_ms = None
                else:
                    activity_map, activity_time_ms, activity_durations = activity_benchmark
                    timing_records.append({
                        "dataset": dataset_name,
                        "model": model_name,
                        "task": "activity_type",
                        "timing_repetitions": args.timing_repetitions,
                        "mean_execution_time_ms": activity_time_ms,
                        "execution_times_ms": activity_durations,
                    })

            if activity_error:
                activity_map = {}

            for activity_name in labeled_activity_names:
                truth = dataset_config["activity_truth"][activity_name]
                prediction = normalize_activity_prediction(
                    activity_map.get(activity_name, "OTHER")
                )

                activity_rows.append({
                    "dataset": dataset_name,
                    "model": model_name,
                    "activity": activity_name,
                    "y_true": truth,
                    "y_pred": prediction,
                    "mean_execution_time_ms": activity_time_ms,
                    "timing_repetitions": args.timing_repetitions,
                })

            release_model(model_name)

    write_csv(
        output_dir / "context_predictions.csv",
        context_rows,
        [
            "dataset",
            "model",
            "field",
            "y_true",
            "y_pred",
            "expected_value",
            "acceptable_values",
            "predicted_value",
            "mean_execution_time_ms",
            "timing_repetitions",
        ],
    )
    write_csv(
        output_dir / "activity_predictions.csv",
        activity_rows,
        [
            "dataset",
            "model",
            "activity",
            "y_true",
            "y_pred",
            "mean_execution_time_ms",
            "timing_repetitions",
        ],
    )

    write_csv(
        output_dir / "inference_timing.csv",
        [
            {
                **record,
                "execution_times_ms": json.dumps(record["execution_times_ms"]),
            }
            for record in timing_records
        ],
        [
            "dataset",
            "model",
            "task",
            "timing_repetitions",
            "mean_execution_time_ms",
            "execution_times_ms",
        ],
    )

    metric_rows = []
    reports = {}

    for task, rows in [
        ("context", context_rows),
        ("activity_type", activity_rows),
    ]:
        if task == "context":
            confusion_labels = CONTEXT_IMPACT_LABELS
        else:
            confusion_labels = sorted({row["y_true"] for row in rows} | {row["y_pred"] for row in rows})

        for model_name in models:
            model_rows = [row for row in rows if row["model"] == model_name]
            y_true = [row["y_true"] for row in model_rows]
            y_pred = [row["y_pred"] for row in model_rows]
            metric_labels = sorted(set(y_true) | set(y_pred))

            metrics = compute_metrics(y_true, y_pred, metric_labels)
            task_timings = [
                record["mean_execution_time_ms"]
                for record in timing_records
                if record["task"] == task and record["model"] == model_name
            ]
            metric_rows.append({
                "task": task,
                "model": model_name,
                **metrics,
                "mean_execution_time_ms": (
                    sum(task_timings) / len(task_timings) if task_timings else None
                ),
                "timing_repetitions": args.timing_repetitions,
                "timed_dataset_batches": len(task_timings),
            })

            reports[f"{task}_{model_name}"] = classification_report(
                y_true,
                y_pred,
                labels=metric_labels,
                zero_division=0,
                output_dict=True,
            )

            report_text = classification_report(
                y_true,
                y_pred,
                labels=metric_labels,
                zero_division=0,
            )
            (output_dir / f"{task}_{model_name}_classification_report.txt").write_text(
                report_text,
                encoding="utf-8",
            )

            save_confusion_matrix(
                y_true,
                y_pred,
                confusion_labels,
                f"{task} confusion matrix - {model_name}",
                output_dir / f"{task}_{model_name}_confusion_matrix.png",
            )

    write_csv(
        output_dir / "metrics_summary.csv",
        metric_rows,
        [
            "task",
            "model",
            "accuracy",
            "precision_macro",
            "recall_macro",
            "f1_macro",
            "f2_macro",
            "precision_micro",
            "recall_micro",
            "f1_micro",
            "f2_micro",
            "precision_weighted",
            "recall_weighted",
            "f1_weighted",
            "f2_weighted",
            "mean_execution_time_ms",
            "timing_repetitions",
            "timed_dataset_batches",
        ],
    )

    for task in ["context", "activity_type"]:
        save_metrics_barplot(
            metric_rows,
            task,
            output_dir / f"{task}_metrics_comparison.png",
        )
        save_execution_time_barplot(
            metric_rows,
            task,
            output_dir / f"{task}_execution_time_comparison.png",
        )

    payload = {
        "datasets": dataset_records,
        "input_dir": str(input_dir),
        "metrics": metric_rows,
        "timing": timing_records,
        "models": model_metadata,
        "timing_repetitions": args.timing_repetitions,
        "cache": {
            "reused_models": cached_models_to_reuse,
            "evaluated_models": models_to_run,
        },
        "classification_reports": reports,
        "errors": errors,
    }
    (output_dir / "evaluation_results.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    pdf_path = generate_pdf_report(
        results_dir=output_dir,
        output_path=output_dir / "Executive_Experiment_Report.pdf",
    )

    print(f"Evaluation completed. Results written to: {output_dir}")
    print(f"Executive PDF report written to: {pdf_path}")
    if cached_models_to_reuse:
        print("Reused cached results for: " + ", ".join(cached_models_to_reuse))
    if errors:
        print(f"Completed with {len(errors)} model execution error(s). See evaluation_results.json.")


if __name__ == "__main__":
    evaluate(parse_args())
