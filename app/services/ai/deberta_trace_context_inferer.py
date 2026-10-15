from app.services.ai.hf_nli_trace_context_inferer import HuggingFaceNliTraceContextInferer


class DebertaTraceContextInferer(HuggingFaceNliTraceContextInferer):
    """DeBERTa-v3-small MNLI implementation of ProcessingContext inference."""

    MODEL_KEY = "deberta"
